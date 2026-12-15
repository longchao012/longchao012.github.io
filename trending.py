"""Publish a reviewed github-trending-daily report inside the site layout."""
from datetime import date, timedelta
from html import escape
from pathlib import Path
import json
import re
import sys

SNAPSHOT = Path(__file__).parent / "content/trending.json"


def import_issue(folder, source=None):
    metrics = json.loads((folder / "metrics.json").read_text())
    projects = json.loads((folder / "content.json").read_text())["projects"]
    html = (source or folder / "report.html").read_text()
    if metrics["date"] not in html.split("</title>")[0]:
        raise ValueError("Report date mismatch")
    body = html.split("<body>")[1].split("</body>")[0]
    if re.search(r'<(?:script|iframe|object|embed|form|link|style)\b|\son\w+=|javascript:', body, re.I):
        raise ValueError("Expected a static report")
    if body.count('class="ent"') != len(projects) or set(projects) != set(metrics["repos"]):
        raise ValueError("Incomplete report")
    for period in ("daily", "weekly", "monthly"):
        board = body.split(f'id="{period}"')[1].split("</section>")[0]
        if "+" + metrics["tokens"][period + ".sum"] not in board:
            raise ValueError(period)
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
    import_issue(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
