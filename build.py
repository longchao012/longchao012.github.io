"""Build the static Pages directory from article Markdown and site assets."""
from dataclasses import dataclass
from html import escape
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"
ORIGIN = "https://jczai.com"
PROFILE = "https://github.com/longchao012"
REPO = PROFILE + "/longchao012.github.io"
@dataclass(frozen=True)
class Note:
    slug: str
    title: str
    summary: str
    category: str
    source: str
    subtitle: str = ""

    @property
    def url(self):
        return f"/notes/{self.slug}/"


CATEGORIES = {
    "delivery": "需求与交付",
    "people": "现场沟通",
    "engineering": "系统与架构",
}

NOTES = (
    Note("discovery", "需求调研与沟通澄清", "用访谈、现场观察和样本互证，把模糊的 AI 诉求变成可核对的问题。", "delivery", "需求调研与沟通澄清"),
    Note("business-mapping", "业务梳理与需求分析", "画出实际流程和例外，从一组能判对错的样本界定 MVP。", "delivery", "业务梳理与需求分析"),
    Note("requirements-delivery", "需求表达与文档交付", "把用户故事写成可验收的承诺，处理异常、变更和交接。", "delivery", "需求表达与文档交付"),
    Note("model-selection", "技术方案与 AI 模型选型", "先跑通最小可验证链路，再比较模型、规则与 Agent 方案。", "engineering", "技术方案预判与 AI 模型选型"),
    Note("legacy-systems", "梳理客户现有系统", "用访谈、资料和数据流画出现状地图，确定集成切口。", "engineering", "理解客户现有系统（Legacy 逆向与梳理）"),
    Note("client-communication", "现场沟通与客户管理", "从访谈和范围协商到延期预警，把关键决定记录下来。", "people", "FDE 现场沟通与客户管理软技能"),
    Note("agent-platform", "手脑分离与边界治理", "从控制面与执行面拆分出发，梳理临时算力、凭据、长任务和团队工作区的设计取舍。", "engineering", "手脑分离与边界治理：企业级 Agent 平台的总体架构设计", "企业级 Agent 平台的总体架构设计"),
)


def page(title, description, url, content):
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="theme-color" content="#fafbff">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description, quote=True)}">
  <meta property="og:title" content="{escape(title, quote=True)}">
  <meta property="og:description" content="{escape(description, quote=True)}">
  <meta property="og:type" content="{'website' if url == '/' else 'article'}">
  <meta property="og:url" content="{ORIGIN}{url}">
  <link rel="canonical" href="{ORIGIN}{url}">
  <link rel="icon" href="/assets/icon.png">
  <link rel="stylesheet" href="/assets/site.css?v=2">
</head>
<body>
  <a class="skip" href="#main">跳到正文</a>
  <header class="header"><div class="shell header-inner">
    <a class="brand" href="/" aria-label="Longchao 技术笔记首页"><span class="monogram" aria-hidden="true">L<span>.</span></span>Longchao<span class="brand-note">技术笔记</span></a>
    <nav aria-label="主导航">
      <a href="/#notes">技术笔记</a>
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
            image_file = ROOT / "site" / src.lstrip("/")
            with image_file.open("rb") as image:
                header = image.read(24)
            if header[:8] != b"\x89PNG\r\n\x1a\n":
                raise ValueError(f"Expected a PNG image: {image_file}")
            width = int.from_bytes(header[16:20], "big")
            height = int.from_bytes(header[20:24], "big")
            description = escape(alt, quote=True)
            blocks.append(f'<figure><a href="{src}" aria-label="查看原图：{description}">'
                          f'<img src="{src}" alt="{description}" width="{width}" height="{height}" loading="lazy">'
                          f'</a><figcaption>{escape(alt)}</figcaption></figure>')
        elif block.startswith("- "):
            items = "".join(f"<li>{inline(line[2:])}</li>" for line in block.splitlines())
            blocks.append(f"<ul>{items}</ul>")
        elif block.startswith("```text\n") and block.endswith("\n```"):
            blocks.append(f"<pre><code>{escape(block[8:-4])}</code></pre>")
        else:
            blocks.append(f"<p>{inline(block)}</p>")
    return "\n".join(blocks), headings


def topic_chip(note):
    return f'<span class="tag {note.category}">{CATEGORIES[note.category]}</span>'


def card(note):
    return f"""
<li class="note-card" data-topic="{note.category}">
  <a href="{note.url}">
    {topic_chip(note)}
    <h3>{escape(note.title)}</h3>
    <p>{escape(note.summary)}</p>
    <span class="card-action">阅读笔记</span>
  </a>
</li>"""


def homepage():
    cards = "".join(card(note) for note in NOTES)
    filters = "".join(
        f'<button type="button" data-filter="{key}" aria-pressed="false">{label}</button>'
        for key, label in CATEGORIES.items()
    )
    return f"""
<main id="main">
  <div class="hero-band">
    <section class="hero shell" aria-labelledby="site-title">
      <div class="hero-copy">
        <p class="eyebrow">Longchao · FDE 技术笔记</p>
        <h1 id="site-title">从业务问题<br>到<span>可交付的 AI</span></h1>
        <p class="hero-description">记录企业 AI 落地中的现场调研、系统设计与工程取舍。</p>
        <div class="actions">
          <a class="button primary" href="/#notes">浏览技术笔记</a>
          <a class="button secondary" href="{REPO}">GitHub 源码</a>
        </div>
      </div>
      <div class="hero-visual" aria-label="精选技术笔记">
        <div class="visual-orbit" aria-hidden="true"></div>
        <a class="spotlight" href="/notes/discovery/">
          <span class="spotlight-label"><span class="signal" aria-hidden="true"></span>现场调研</span>
          <strong>需求是怎么问出来的？</strong>
          <p>从一句「我们想上 AI」开始，用访谈、观察和样本收敛问题。</p>
          <div class="spotlight-flow" aria-hidden="true"><span>访谈</span><i></i><span>观察</span><i></i><span>抽样</span></div>
        </a>
        <a class="hero-related" href="/notes/agent-platform/">
          <span class="hero-initial" aria-hidden="true">AI</span>
          <span><strong>企业级 Agent 架构</strong><small>控制面、沙箱与工作区</small></span>
        </a>
      </div>
    </section>
  </div>
  <section id="notes" class="notes shell" aria-labelledby="notes-title">
    <div class="section-head">
      <h2 id="notes-title">技术笔记</h2>
      <p>从看懂客户现场，到设计能运行、能验收的系统。</p>
    </div>
    <div class="notes-controls" hidden>
      <div class="filters" role="group" aria-label="按主题筛选">
        <button type="button" data-filter="all" aria-pressed="true">全部</button>{filters}
      </div>
      <label class="search"><span class="visually-hidden">搜索笔记</span><input type="search" placeholder="搜索笔记"></label>
    </div>
    <p class="visually-hidden" id="result-count" aria-live="polite"></p>
    <ul class="notes-grid">{cards}</ul>
    <div class="empty-state" hidden><p>没有找到符合条件的笔记。</p><button type="button" class="text-link" id="reset-search">查看全部笔记</button></div>
  </section>
  <section id="about" class="about shell" aria-labelledby="about-title">
    <div>
      <h2 id="about-title">关于 Longchao</h2>
      <p>我关注企业里的 AI 系统怎样从原型走到可交付、可维护。这里记录我对 Agent 工程、系统边界和 FDE 交付的思考。</p>
    </div>
    <a class="button secondary" href="{PROFILE}">我的 GitHub</a>
  </section>
</main>
<script src="/assets/notes.js" defer></script>
"""


def note_page(note):
    source = (ROOT / "content" / f"{note.slug}.md").read_text(encoding="utf-8")
    article, headings = article_blocks(source)
    toc = "".join(f'<li><a href="#{key}">{escape(heading)}</a></li>' for heading, key in headings)
    subtitle = f'<p class="note-subtitle">{escape(note.subtitle)}</p>' if note.subtitle else ""
    links = [other for other in NOTES if other != note and other.category == note.category]
    if not links:
        links = [other for other in NOTES if other.slug == "discovery"]
    related = "".join(f'<li><a href="{other.url}">{escape(other.title)}</a></li>' for other in links)
    return f"""
<main id="main" class="shell note-page">
  <a class="back-link" href="/#notes">返回技术笔记</a>
  <header class="note-header">
    {topic_chip(note)}
    <h1>{escape(note.title)}</h1>{subtitle}
    <p class="note-byline">Longchao · 据飞书《{escape(note.source)}》整理</p>
  </header>
  <div class="reading-layout">
    <aside class="toc"><nav aria-label="本页目录"><div class="toc-title">本页目录</div><ul>{toc}</ul></nav></aside>
    <article class="prose" aria-label="{escape(note.title, quote=True)}">
      {article}
      <section class="related" aria-label="相关笔记"><strong>相关笔记</strong><ul>{related}</ul></section>
    </article>
  </div>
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
    write_file("index.html", page("Longchao 技术笔记", "企业 AI 落地、FDE 和 Agent 工程的个人技术笔记。", "/", homepage()))
    for note in NOTES:
        write_file(f"notes/{note.slug}/index.html",
                   page(f"{note.title} · Longchao 技术笔记", note.summary, note.url, note_page(note)))
    write_file("404.html", page("页面未找到 · Longchao 技术笔记", "返回 Longchao 技术笔记首页。", "/404.html",
                               '<main class="shell missing" id="main"><h1>页面未找到</h1><p><a class="text-link" href="/">返回首页</a></p></main>'))
    write_file("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n")
    locations = "".join(f'<url><loc>{ORIGIN}{url}</loc></url>' for url in ["/", *(note.url for note in NOTES)])
    write_file("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               f'{locations}</urlset>\n')


if __name__ == "__main__":
    build()
