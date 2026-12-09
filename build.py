"""Build the static Pages directory from article Markdown and site assets."""
from html import escape
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"
ORIGIN = "https://jczai.com"
PROFILE = "https://github.com/longchao012"
REPO = PROFILE + "/longchao012.github.io"
ARTICLE = "/notes/agent-platform/"
TITLE = "手脑分离与边界治理"
SUBTITLE = "企业级 Agent 平台的总体架构设计"
SUMMARY = "从控制面与执行面拆分出发，梳理临时算力、凭据、长任务和团队工作区的设计取舍。"


def page(title, description, url, content):
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="theme-color" content="#0b141c">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description, quote=True)}">
  <meta property="og:title" content="{escape(title, quote=True)}">
  <meta property="og:description" content="{escape(description, quote=True)}">
  <meta property="og:type" content="{'website' if url == '/' else 'article'}">
  <meta property="og:url" content="{ORIGIN}{url}">
  <link rel="canonical" href="{ORIGIN}{url}">
  <link rel="icon" href="/assets/icon.png">
  <link rel="stylesheet" href="/assets/site.css">
</head>
<body>
  <a class="skip" href="#main">跳到正文</a>
  <header class="header"><div class="shell header-inner">
    <a class="brand" href="/" aria-label="Longchao 技术笔记首页"><span class="monogram" aria-hidden="true">L<span>.</span></span>Longchao<span class="brand-note">技术笔记</span></a>
    <nav aria-label="主导航">
      <a href="/#notes">文章</a>
      <a href="/#about">关于</a>
      <a class="nav-repo" href="{REPO}">GitHub</a>
    </nav>
  </div></header>
  {content.strip()}
  <footer class="footer"><div class="shell footer-inner">
    <a href="/" class="footer-brand">Longchao 技术笔记</a>
    <a href="{REPO}">站点源码</a>
  </div></footer>
</body>
</html>
"""


def inline(text):
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escape(text))


def article_blocks(source):
    """Render the small Markdown subset used by the notes."""
    headings = []
    blocks = []
    for block in re.split(r"\n\s*\n", source.strip()):
        if match := re.fullmatch(r"## (.+) \{#([a-z-]+)\}", block):
            title, key = match.groups()
            headings.append((title, key))
            blocks.append(f'<h2 id="{key}">{escape(title)}</h2>')
        elif match := re.fullmatch(r"!\[([^\]]+)\]\((/assets/[\w.-]+)\)", block):
            alt, src = match.groups()
            blocks.append(f'<figure><img src="{src}" alt="{escape(alt, quote=True)}" '
                          f'width="1200" height="690" loading="lazy"><figcaption>{escape(alt)}</figcaption></figure>')
        elif block.startswith("- "):
            items = "".join(f"<li>{inline(line[2:])}</li>" for line in block.splitlines())
            blocks.append(f"<ul>{items}</ul>")
        elif block.startswith("```text\n") and block.endswith("\n```"):
            blocks.append(f"<pre><code>{escape(block[8:-4])}</code></pre>")
        else:
            blocks.append(f"<p>{inline(block)}</p>")
    return "\n".join(blocks), headings


HOME = f"""
<main id="main">
  <section class="hero shell" aria-labelledby="site-title">
    <div class="hero-copy">
      <p class="eyebrow"><span class="dash"></span> FDE <span class="dot">·</span> AGENT ENGINEERING</p>
      <h1 id="site-title">Longchao<br><span>技术笔记</span></h1>
      <p class="hero-description">记录企业 AI 落地中的架构设计、工程取舍和动手实验。</p>
      <div class="actions"><a class="button primary" href="{ARTICLE}">阅读精选文章</a><a class="button secondary" href="{REPO}">GitHub 源码</a></div>
    </div>
    <div class="blueprint" aria-label="Agent 执行架构概览">
      <div class="board-top"><span>架构速览</span><span class="board-marker"></span></div>
      <div class="architecture">
        <div class="component input"><span>任务入口</span><small>身份与权限</small></div>
        <div class="line-vertical" aria-hidden="true"></div>
        <div class="component control"><span>控制面</span><small>推理 · 策略 · 状态</small></div>
        <div class="line-vertical" aria-hidden="true"></div>
        <div class="branches" aria-hidden="true"></div>
        <div class="architecture-row">
          <div class="component"><span>执行沙箱</span><small>隔离算力</small></div>
          <div class="component"><span>工作区</span><small>持久资产</small></div>
        </div>
      </div>
      <div class="board-bottom"><span>AGENT PLATFORM</span><span>手脑分离</span></div>
    </div>
  </section>
  <section id="notes" class="notes shell" aria-labelledby="notes-title">
    <div class="section-head"><h2 id="notes-title">架构与实践</h2></div>
    <a class="feature" href="{ARTICLE}">
      <div><span class="tag">架构设计</span><h3>{TITLE}</h3>
      <p class="feature-subtitle">{SUBTITLE}</p><p class="feature-description">{SUMMARY}</p></div>
      <span class="feature-link">阅读文章</span>
    </a>
  </section>
  <section id="about" class="about shell" aria-labelledby="about-title">
    <h2 id="about-title">关于 Longchao</h2>
    <p>我关注企业里的 AI 系统怎样从原型走到可交付、可维护。这里整理我对 Agent 工程、系统边界和 FDE 交付的思考。</p>
    <a class="text-link" href="{PROFILE}">我的 GitHub</a>
  </section>
</main>
"""


def write_file(relative, contents):
    target = OUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(contents, encoding="utf-8")


def build():
    # Build into the Pages directory while preserving unrelated repository files.
    shutil.copytree(ROOT / "site", OUT, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("._*", ".DS_Store"))
    source = (ROOT / "content/agent-platform.md").read_text(encoding="utf-8")
    article, headings = article_blocks(source)
    toc = "".join(f'<li><a href="#{key}">{escape(heading)}</a></li>' for heading, key in headings)
    detail = f"""
<main id="main" class="shell note-page">
  <a class="back-link" href="/#notes">返回文章</a>
  <div class="note-header">
    <span class="tag">架构设计笔记</span>
    <h1>{TITLE}</h1><p class="note-subtitle">{SUBTITLE}</p>
    <p class="note-byline">Longchao · 据飞书同题文稿整理</p>
  </div>
  <div class="reading-layout">
    <aside class="toc"><nav aria-label="本页目录"><div class="toc-title">本页目录</div><ul>{toc}</ul></nav></aside>
    <article class="prose" aria-label="{TITLE}">{article}</article>
  </div>
</main>
"""
    write_file("index.html", page("Longchao 技术笔记", "企业 AI 落地、FDE 和 Agent 工程的个人技术笔记。", "/", HOME))
    write_file("notes/agent-platform/index.html", page(f"{TITLE} · Longchao 技术笔记", SUMMARY, ARTICLE, detail))
    write_file("404.html", page("页面未找到 · Longchao 技术笔记", "返回 Longchao 技术笔记首页。", "/404.html",
                               '<main class="shell missing" id="main"><h1>页面未找到</h1><p><a class="text-link" href="/">返回首页</a></p></main>'))
    write_file("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n")
    write_file("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               f'<url><loc>{ORIGIN}/</loc></url><url><loc>{ORIGIN}{ARTICLE}</loc></url></urlset>\n')


if __name__ == "__main__":
    build()
