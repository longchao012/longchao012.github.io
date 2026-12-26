"""Publish a weekly digest from reviewed github-trending-daily snapshots."""
from datetime import date, timedelta
from html import escape
from pathlib import Path
import json
import re
import sys

SNAPSHOT = Path(__file__).parent / "content/trending.json"


def orbital_plate():
    """Draw the masthead in the same coordinate space at every screen size."""
    meridians = "".join(f'<ellipse rx="{r}" ry="76"/>' for r in range(4, 75, 5))
    return f"""<svg class="orbital-plate" viewBox="0 0 474 224" aria-hidden="true" fill="none">
      <g transform="translate(246 112)">
        <g stroke="currentColor" stroke-width=".8" transform="rotate(-18)">
          <ellipse rx="189" ry="54"/>
          <ellipse rx="229" ry="33" stroke-dasharray="1 3"/>
          <path d="M-248 0H227" stroke-opacity=".35"/>
          <circle cx="189" r="4" fill="currentColor"/>
          <circle cx="-225" cy="6" r="15" stroke="none" fill="var(--accent)"/>
        </g>
        <circle r="76" fill="white" stroke="currentColor"/>
        <g stroke="currentColor" stroke-width="1.35" transform="rotate(31)">{meridians}</g>
        <g transform="rotate(-18)">
          <path d="M-189 0a189 54 0 0 0 378 0" stroke="white" stroke-width="5"/>
          <path d="M-189 0a189 54 0 0 0 378 0" stroke="currentColor" stroke-width=".95"/>
          <path d="M-220 0a220 39 0 0 0 440 0" stroke="var(--accent)" stroke-width="1.7"/>
          <circle cx="132" cy="31" r="5" fill="var(--accent)"/>
        </g>
        <path d="M-160 -54v12m-6 -6h12M175 33v12m-6 -6h12" stroke="currentColor"/>
      </g>
    </svg>"""


def import_issue(folder):
    metrics = json.loads((folder / "metrics.json").read_text())
    projects = json.loads((folder / "content.json").read_text())["projects"]
    html = (folder / "report.html").read_text()
    if any(marker in html for marker in ("{{", "待填", "（缺标题）")):
        raise ValueError("Unfinished report copy")
    if metrics["date"] not in html.split("</title>")[0]:
        raise ValueError("Report date mismatch")
    body = html.split("<body>")[1].split("</body>")[0]
    if re.search(r'<(?:script|iframe|object|embed|form|link|style)\b|\son\w+=|javascript:', body, re.I):
        raise ValueError("Expected a static report")
    if body.count('class="ent"') != len(projects) or set(projects) != set(metrics["repos"]):
        raise ValueError("Incomplete report")
    current = json.loads((folder / "data.json").read_text())
    for period in ("daily", "weekly", "monthly"):
        board = body.split(f'id="{period}"')[1].split("</section>")[0]
        rows = current[period]
        rendered = re.findall(r"<tr>(.*?)</tr>", board.split("<tbody>")[1], re.S)
        if not rows or len(rows) != len(rendered):
            raise ValueError(f"Incomplete {period} board")
        total = sum(row["gain"] for row in rows)
        if f"+{total:,}" not in board or f"{total:,}" != metrics["tokens"][period + ".sum"]:
            raise ValueError(f"Incorrect {period} total")
        for row, markup in zip(rows, rendered):
            if row["repo"] not in markup or f'>{row["gain"]:+,}</td>' not in markup or f'>{row["total"]:,}</td>' not in markup:
                raise ValueError(f"Stale {period} row for {row['repo']}")
    for entry in projects.values():
        if not all(entry.get(field, "").strip() for field in ("what", "why", "form", "tagline")):
            raise ValueError("Missing project analysis")
    brief = json.loads((folder / "brief.json").read_text())
    picks = brief["picks"]
    if len(picks) != 3 or len({pick[1] for pick in picks}) != 3:
        raise ValueError("Choose three distinct projects")
    periods = {"weekly": "周榜", "daily": "日榜", "monthly": "月榜"}
    tabs = {"today": "本周精选", **periods, "recent": "新建项目", "video": "视频专题", "relay": "模型服务"}
    links = "".join(f'<a href="#{key}">{label}</a>' for key, label in tabs.items())
    parts = [f"""<header class="rain-banner">
      <canvas aria-hidden="true"></canvas>
      <div class="trend-width shell">
        <div class="digest-title"><time datetime="{metrics['date']}">{metrics['date']}</time>
        <h1>GitHub <span>涨星周报</span></h1></div>
        {orbital_plate()}
      </div>
    </header>
    <nav class="trend-nav" aria-label="周报章节"><div class="trend-width shell">{links}</div></nav>
    <div class="trend-width shell">
    <section id="today"><h2>{escape(brief["headline"])}</h2>
      <p>{escape(brief["lede"])}</p><div class="picks">"""]
    for period, repo, title, description in picks:
        if period != "weekly":
            raise ValueError("Weekly highlights must come from the weekly board")
        if projects[repo].get("reference_only"):
            raise ValueError("Sensitive project in highlights")
        row = next(row for row in current[period] if row["repo"] == repo)
        parts.append(f"""<article>
          <div class="pick-gain"><span>{periods[period]} +{row["gain"]:,} ★</span></div>
          <h3>{escape(title)}</h3>
          <p>{escape(description)}</p>
          <div class="signature">{repo_link(repo, projects[repo])}</div>
        </article>""")
    parts.append('</div></section>')
    windows = {"weekly": "近 7 天", "daily": "近 24 小时", "monthly": "近 30 天"}
    for period, label in periods.items():
        rows = [(r["repo"], projects[r["repo"]]["tagline"], f'+{r["gain"]:,} ★') for r in current[period]]
        parts.append(panel(period, label, f"{windows[period]} · 按新增 Star 排序 · 每周一更新", rows, projects))

    day = date.fromisoformat(metrics["date"])
    recent = []
    for repo, project in projects.items():
        created = metrics["repos"][repo]["meta"].get("created")
        if created and day - timedelta(days=89) <= date.fromisoformat(created) <= day:
            recent.append((repo, project["tagline"], created))
    recent.sort(key=lambda row: row[2], reverse=True)
    parts.append(panel("recent", "新建项目", "近 90 天创建的上榜仓库，按创建日期排序", recent, projects))
    for key in ("video", "relay"):
        topic = sorted(metrics["tables"]["topic_" + key],
                       key=lambda r: (r["delta"] is None, -(r["delta"] or 0)))
        rows = [(r["repo"], r["desc"], f'{r["delta"]:+,} ★' if r["delta"] is not None else "—")
                for r in topic]
        note = "两次采样间的 Star 净变化 · " + metrics["tokens"].get("meta.interval", "首次采样")
        if key == "relay":
            note += "。第三方转发可能记录提示词或违反上游条款，仅作观察。"
        parts.append(panel(key, tabs[key], note, rows, projects, link=key == "video"))
    parts.append('<footer><a href="https://github.com/trending">数据来源 · GitHub Trending ↗</a></footer></div>')
    body = "\n".join(parts)
    headline = brief["headline"]
    if re.search(r"精简版|第\s*\d+\s*期|\{\{|待填", body):
        raise ValueError("Review brief text")
    SNAPSHOT.with_suffix(".html").write_text(body + "\n")
    SNAPSHOT.write_text(json.dumps(dict(date=metrics["date"], headline=headline),
                                   ensure_ascii=False, indent=2) + "\n")


def panel(key, title, note, rows, projects, link=True):
    items = []
    for repo, description, value in rows:
        name = repo_link(repo, projects.get(repo, {})) if link else f"<b>{escape(repo)}</b>"
        items.append(f'<li><div>{name}<p>{escape(description)}</p></div><span>{escape(value)}</span></li>')
    listing = "<ol>" + "\n".join(items) + "</ol>" if items else "<p>本次没有符合条件的项目。</p>"
    return f'<section id="{key}"><h2>{title}</h2><p>{escape(note)}</p>{listing}</section>'


def repo_link(repo, entry):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError(repo)
    if entry.get("reference_only"):
        return f"<b>{escape(repo)}</b>"
    return f'<a href="https://github.com/{repo}">{escape(repo)} ↗</a>'


def report():
    body = SNAPSHOT.with_suffix(".html").read_text()
    return f'<main id="main" class="digest-page">{body}</main>'


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 trending.py ISSUE_DIRECTORY")
    import_issue(Path(sys.argv[1]))
