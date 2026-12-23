from contextlib import closing
from pathlib import Path
import sqlite3
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parent
DB = ROOT / "tickets.db"
app = FastAPI()


class Ticket(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=100)
    detail: str = Field(min_length=1, max_length=2000)


class Update(BaseModel):
    status: Literal["待处理", "处理中", "已解决"]
    result: str = Field(max_length=2000)


def query(sql, args=()):
    with closing(sqlite3.connect(DB)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("""CREATE TABLE IF NOT EXISTS tickets (
            id INTEGER PRIMARY KEY, title TEXT NOT NULL, detail TEXT NOT NULL,
            status TEXT DEFAULT '待处理', result TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP)""")
        return [dict(row) for row in db.execute(sql, args)]


def one(rows):
    if not rows:
        raise HTTPException(404, "工单不存在")
    return rows[0]


@app.get("/")
def home():
    return FileResponse(ROOT / "static/index.html")


@app.get("/health")
def health():
    query("SELECT 1")
    return {"ok": True}


@app.post("/tickets", status_code=201)
def create(item: Ticket):
    return one(query("INSERT INTO tickets(title,detail) VALUES (?,?) RETURNING *",
                     (item.title, item.detail)))


@app.get("/tickets")
def search(q: str = ""):
    return query("""SELECT * FROM tickets WHERE instr(title, ?) OR instr(detail, ?)
                    ORDER BY id DESC""", (q, q))


@app.get("/stats")
def stats():
    return {r["status"]: r["n"] for r in query(
        "SELECT status, count(*) AS n FROM tickets GROUP BY status")}


@app.get("/tickets/{number}")
def detail(number: int):
    return one(query("SELECT * FROM tickets WHERE id=?", (number,)))


@app.patch("/tickets/{number}")
def update(number: int, item: Update):
    if item.status == "已解决" and not item.result.strip():
        raise HTTPException(422, "请先写明处理结果")
    return one(query("UPDATE tickets SET status=?, result=? WHERE id=? RETURNING *",
                     (item.status, item.result.strip(), number)))
