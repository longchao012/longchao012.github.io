"""Import a checked github-trending-daily issue and render its public snapshot."""
from collections import Counter
from datetime import date, timedelta
from html import escape
from pathlib import Path
import json
import re
import sys

SNAPSHOT = Path(__file__).parent / "content/trending.json"
PERIODS = {"daily": "日榜", "weekly": "周榜", "monthly": "月榜"}


def import_issue(folder):
    metrics = json.loads((folder / "metrics.json").read_text())
    content = json.loads((folder / "content.json").read_text())
    tokens = metrics["tokens"]
    tables = metrics["tables"]
    report = (folder / "report.html").read_text()
    projects = content["projects"]
    if set(projects) != set(metrics["repos"]) or report.count('class="ent"') != len(projects):
        raise ValueError("Incomplete report")
    boards = {}
    for key in PERIODS:
        rows = tables["board_" + key]
        if not rows or sum(row["gain"] for row in rows) != int(tokens[key + ".sum"].replace(",", "")):
            raise ValueError(key)
        boards[key] = [{field: row[field] for field in ("repo", "gain", "total", "lang", "prev")}
                       for row in rows]
    for name, project in projects.items():
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", name) or "待填" in str(project):
            raise ValueError(name)
        project["created"] = metrics["repos"][name]["meta"].get("created")

    topics = {}
    for key in ("video", "relay"):
        topics[key] = [{field: row[field] for field in ("group", "repo", "stars", "delta")}
                       for row in tables["topic_" + key]]
    data = dict(date=metrics["date"], previous=tokens["meta.prev_date"] if metrics["has_prev"] else "",
                projects=projects, boards=boards, topics=topics, headline=content["headline"],
                observations=content["observations"], business=content["business"])
    def resolve(value):
        return re.sub(r"{{(.*?)}}", lambda match: tokens[match.group(1)], value)

    data["headline"] = resolve(data["headline"])
    for item in data["observations"] + data["business"] + list(projects.values()):
        for field, value in item.items():
            if isinstance(value, str):
                item[field] = resolve(value)
    output = json.dumps(data, ensure_ascii=False, indent=2)
    SNAPSHOT.write_text(output + "\n")


def summary(data):
    links = []
    for key, label in PERIODS.items():
        board = data["boards"][key]
        gain = sum(row["gain"] for row in board)
        links.append(f'<a href="/trending/#{key}"><span>{label} · {len(board)} 项</span>'
                     f'<strong>+{gain:,}</strong></a>')
    return f"""<section class="digest shell" aria-label="GitHub 涨星日报">
      <div><a href="/trending/"><h2>GitHub 涨星日报 ↗</h2></a>
        <p>{escape(data['date'])} · {len(data['projects'])} 个项目 · 各榜新增 Star</p></div>
      <div class="digest-totals">{''.join(links)}</div>
      <a class="digest-open" href="/trending/">查看完整日报 →</a>
      <a class="digest-story" href="/trending/">{escape(data["headline"])}</a>
    </section>"""


def project_row(rank, row, project):
    name = escape(row["repo"])
    link = f'<a class="text-link" href="https://github.com/{name}">GitHub 仓库 ↗</a>'
    if project.get("reference_only"):
        link = ""
    previous = row["prev"]
    change = f' · 较上期 {row["gain"] - previous:+,}' if previous is not None else ""
    return f"""<details class="repo-row">
      <summary><span>{rank:02}</span><span><b>{name}</b><small>{escape(project['tagline'])}</small></span>
      <span class="repo-type">{escape(project['form'])}</span><strong>+{row['gain']:,}</strong></summary>
      <div><p>{escape(project['what'])}</p><p>{escape(project['why'])}</p>
      <small>{escape(project['form'])} · {escape(row['lang'] or '语言未标注')} · 建仓 {escape(project['created'] or '未知')} · 总计 {row['total']:,} Star{change}</small>
      {link}</div></details>"""


def report(data):
    projects = data["projects"]
    counts = Counter(p["form"] for p in projects.values())
    forms = " · ".join(f"{escape(k)} {v}" for k, v in counts.most_common())
    issue_date = date.fromisoformat(data["date"])
    cutoff = issue_date - timedelta(days=89)
    recent = sorted((p["created"], name) for name, p in projects.items()
                    if p["created"] and cutoff <= date.fromisoformat(p["created"]) <= issue_date)
    latest = []
    for created, name in reversed(recent):
        item = projects[name]
        latest.append(f'<li><small>{escape(created)}</small> <b>{escape(name)}</b> · {escape(item["tagline"])}</li>')
    nav = "".join(f'<a href="#{key}">{label}</a>' for key, label in PERIODS.items())
    sections = []
    for key, label in PERIODS.items():
        rows = data["boards"][key]
        body = "".join(project_row(i, row, projects[row["repo"]]) for i, row in enumerate(rows, 1))
        sections.append(f'<section id="{key}"><h2>{label} <small>{len(rows)} 个项目 · 新增 {sum(r["gain"] for r in rows):,} Star</small></h2>{body}</section>')
    topics = []
    for key, title in (("video", "视频生成、剧本与剪辑"), ("relay", "模型网关与服务审计")):
        rows = data["topics"][key]
        entries = []
        for row in rows:
            group = {"A": "生成", "B": "剧本", "C": "剪辑"}.get(row["group"], row["group"])
            stars = f'{row["stars"]:,}' if row["stars"] is not None else "—"
            delta = f' ({row["delta"]:+,})' if row["delta"] is not None else ""
            entries.append(f'<li>{escape(group)} · {escape(row["repo"])} <b>{stars}{delta}</b></li>')
        topics.append(f'<details><summary>{title} · {len(rows)} 个仓库</summary><ul>{"".join(entries)}</ul></details>')
    notes = "".join(f'<li><b>{escape(item["title"])}</b>　{escape(item["body"])}</li>' for item in data["observations"])
    uses = "".join(f'<li><b>{escape(item["title"])}</b>　{escape(item["body"])}</li>' for item in data["business"])
    baseline = "首次采样，暂无环比。" if not data["previous"] else f'与 {escape(data["previous"])} 对比。'
    return f"""<main id="main" class="shell bulletin">
      <a class="text-link" href="/">← 返回首页</a>
      <h1>GitHub 涨星日报</h1><p>{escape(data['date'])} · 去重后 {len(projects)} 个项目 · {forms}</p>
      <h2>{escape(data['headline'])}</h2>
      <p>按 GitHub Trending 各时间段新增 Star 排序。日、周、月榜有重叠，点击项目查看用途、建仓日期和总 Star。{baseline}</p>
      <details class="recent"><summary>近 90 天新建的上榜仓库 · {len(latest)} 个</summary><ul>{''.join(latest)}</ul></details>
      <nav>{nav}<a href="#topics">专题</a><a href="#insights">观察</a></nav>
      {''.join(sections)}
      <section id="topics"><h2>专题观察</h2><p>按仓库总 Star 记录，括号内为相邻两次采样的差值。{baseline}</p>
      {''.join(topics)}<p>第三方中转可能记录提示词，未经授权的转发可能违反上游条款。接入前需核查权限、数据留存和审计机制。</p></section>
      <section id="insights"><h2>本期观察</h2><ul>{notes}</ul><h2>项目应用</h2><ul>{uses}</ul></section>
      <a class="text-link" href="https://github.com/trending">数据来源 · GitHub Trending ↗</a>
    </main>"""


if __name__ == "__main__":
    import_issue(Path(sys.argv[1]))
