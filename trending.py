"""Publish a reviewed github-trending-daily report inside the site layout."""
from datetime import date, timedelta
from html import escape
from pathlib import Path
import json
import re
import sys

SNAPSHOT = Path(__file__).parent / "content/trending.json"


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
    body = body.replace('class="hero"', 'class="report-hero"').replace('class="prose"', 'class="report-prose"')
    body = body.replace('id="main"', 'id="mainline"').replace('href="#main"', 'href="#mainline"')
    body = body.replace('<nav>', '<nav aria-label="日报章节">').replace('−-', '−')
    for target, legacy in (("video", "topics"), ("obs", "insights")):
        section = f'<section id="{target}">'
        body = body.replace(section, section + f'<span id="{legacy}"></span>')
    for color, key in {"#6d675e": "mute", "#77705f": "mute", "#56504a": "soft",
                       "#9c1b1f": "red", "#1f6f6b": "teal", "#17150f": "ink"}.items():
        body = body.replace("color:" + color, "color:var(--" + key + ")")

    recent = []
    day = date.fromisoformat(metrics["date"])
    for repo, project in projects.items():
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
            raise ValueError(repo)
        anchor = "p-" + repo.replace("/", "-").replace(".", "").replace("_", "-")
        if f'id="{anchor}"' not in body:
            raise ValueError(anchor)
        created = metrics["repos"][repo]["meta"].get("created")
        if created and day - timedelta(days=89) <= date.fromisoformat(created) <= day:
            recent.append((created, repo, anchor, project["tagline"]))
        if project.get("reference_only"):
            start = body.index(f'id="{anchor}"')
            end = body.index('</div></div>', body.index('<div class="er">', start))
            card = body[start:end]
            card = re.sub(r'<a class="nm".*?</a>', f'<span class="nm">{escape(repo)}</span>', card)
            card = card.split('<div class="er">')[0] + '<div class="er">'
            card += f'<p class="what">{escape(project["what"])}</p><p class="why">{escape(project["why"])}</p>'
            body = body[:start] + card + body[end:]

    items = ''.join(f'<li>{created} · <a href="#{anchor}">{escape(name)}</a> · {escape(tag)}</li>'
                    for created, name, anchor, tag in sorted(recent, reverse=True))
    recent_block = f'<details class="recent"><summary>近 90 天新建的上榜仓库 · {len(recent)} 个</summary><ul>{items}</ul></details>'
    body = body.replace('</h1>', '</h1>' + recent_block, 1)
    headline = re.sub('<[^>]+>', '', body.split('<h1>')[1].split('</h1>')[0])
    body = body.replace('</tr>', '</tr>\n').replace('<div class="ent"', '\n<div class="ent"')
    body = '\n'.join(line.rstrip() for line in body.splitlines() if line.strip())
    SNAPSHOT.with_suffix(".html").write_text(body + "\n")
    SNAPSHOT.write_text(json.dumps(dict(date=metrics["date"], headline=headline),
                                   ensure_ascii=False, indent=2) + "\n")


def report():
    body = SNAPSHOT.with_suffix(".html").read_text()
    return f'<main id="main" class="paper">{body}</main>'


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 trending.py ISSUE_DIRECTORY")
    import_issue(Path(sys.argv[1]))
