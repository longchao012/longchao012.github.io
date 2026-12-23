from fastapi.testclient import TestClient
import app


def test_flow(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "DB", tmp_path / "test.db")
    client = TestClient(app.app)
    assert client.get("/").status_code == 200
    assert client.get("/health").json()["ok"]
    assert client.post("/tickets", json={"title":" ", "detail":"x"}).status_code == 422
    ticket = {"title":"导出报错", "detail":"O'Brien"}
    assert client.post("/tickets", json=ticket).status_code == 201
    assert client.get("/tickets", params={"q":"O'Brien"}).json()[0]["id"] == 1
    assert client.get("/tickets/2").status_code == 404
    assert client.patch("/tickets/1", json={"status":"已解决","result":""}).status_code == 422
    data = {"status":"已解决","result":"补齐字段"}
    assert client.patch("/tickets/1", json=data).status_code == 200
    assert client.get("/tickets/1").json()["result"] == data["result"]
    assert client.get("/stats").json() == {"已解决":1}
