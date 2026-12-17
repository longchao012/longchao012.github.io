"""Publish a reviewed github-trending-daily report inside the site layout."""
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
    brief = json.loads((folder / "brief.json").read_text())
    picks = brief["picks"]
    if len(picks) != 3 or len({pick[1] for pick in picks}) != 3:
        raise ValueError("Choose three distinct projects")
    parts = [
        '<div class="brief">',
        f'<header><b>GitHub 涨星日报</b><time>{escape(metrics["date"])}</time></header>',
        f'<h1>{escape(brief["headline"])}</h1>',
        f'<p class="lead">{escape(brief["lede"])}</p>',
        '<section aria-label="今日精选">',
    ]
    periods = {"daily": "日榜", "weekly": "周榜", "monthly": "月榜"}
    for period, repo, title, description in picks:
        if projects[repo].get("reference_only"):
            raise ValueError("Sensitive project in highlights")
        row = next(row for row in current[period] if row["repo"] == repo)
        parts.append(f"""<article>
          <div class="byline">{repo_link(repo, projects[repo])}
            <span>{periods[period]} +{row["gain"]:,} ★</span></div>
          <h2>{escape(title)}</h2><p>{escape(description)}</p>
        </article>""")
    parts.append('</section><section class="boards"><h2>完整榜单</h2>')
    for period, label in periods.items():
        parts.append(f'<details id="{period}"><summary>{label}</summary><ol>')
        for row in current[period]:
            repo = row["repo"]
            entry = projects[repo]
            parts.append(f"""<li><div class="byline">{repo_link(repo, entry)}
              <span>+{row["gain"]:,} ★</span></div><p>{escape(entry["tagline"])}</p></li>""")
        parts.append('</ol></details>')
    parts.append('''</section><footer>按各榜新增 Star 排序 · <a href="https://github.com/trending">GitHub Trending ↗</a></footer></div>''')
    body = "\n".join(parts)
    headline = brief["headline"]
    if re.search(r"精简版|第\s*\d+\s*期|\{\{|待填", body):
        raise ValueError("Review brief text")
    SNAPSHOT.with_suffix(".html").write_text(body + "\n")
    SNAPSHOT.write_text(json.dumps(dict(date=metrics["date"], headline=headline),
                                   ensure_ascii=False, indent=2) + "\n")


def repo_link(repo, entry):
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError(repo)
    if entry.get("reference_only"):
        return f"<b>{escape(repo)}</b>"
    return f'<a href="https://github.com/{repo}">{escape(repo)} ↗</a>'


def report():
    body = SNAPSHOT.with_suffix(".html").read_text()
    return f'<main id="main" class="paper">{body}</main>'


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 trending.py ISSUE_DIRECTORY")
    import_issue(Path(sys.argv[1]))
