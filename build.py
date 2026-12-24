"""Build the static Pages directory from article originals and site assets."""
from dataclasses import dataclass
from html import escape, unescape
from pathlib import Path
import json
import re
import shutil

import trending
from practice import overview, practice_cards, related_links

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "docs"
ORIGIN = "https://jczai.com"
PROFILE = "https://github.com/longchao012"
EMAIL = "longchao012@163.com"
REPO = PROFILE + "/longchao012.github.io"
ORIGINAL = ROOT / "content/original"
SIMULATOR = "/simulator/"
REVIEW = "/simulator/review/"


@dataclass(frozen=True)
class Note:
    slug: str
    title: str
    summary: str
    category: str

    @property
    def url(self):
        return f"/notes/{self.slug}/"


CATEGORIES = {
    "delivery": "需求与交付",
    "people": "现场沟通",
    "engineering": "系统与架构",
    "retrieval": "RAG 与知识库",
    "projects": "项目案例",
    "rpa": "RPA 自动化",
    "development": "开发与运维",
}

NOTES = (
    Note("enterprise-agent-build", "售后工单 Agent 的设计与交付", "把订单核验、政策检索和回复起草放进工单工作台，保留人工确认和审计记录。", "projects"),
    Note("enterprise-rag-guide", "企业级 RAG 深度指南", "从文档处理和检索讲到评估、优化与生产级知识系统。", "retrieval"),
    Note("rpa-selection", "哪些流程值得交给 RPA？", "从重复性、复杂度、价值与可行性入手，给候选流程打分，确定试点顺序。", "rpa"),
    Note("qwen-writing", "从 Qwen 到个人写作模型", "用自己的数据做一次 LoRA 微调，比较基线、训练结果和盲测表现。", "engineering"),
    Note("rpa-finance", "财务自动化与对账异常处理", "发票录入、流水匹配与差异复核，记录一套财务自动化流程如何落地。", "rpa"),
    Note("scheduler-recovery", "分布式定时任务重复与漏执行", "从 Cron 漂移到幂等补偿，梳理多实例任务的触发与恢复。", "development"),
    Note("rpa-locators", "Shadow DOM 与 iframe 控件定位", "在嵌套页面里定位控件，区分加载延迟、遮挡和选择器失效。", "rpa"),
    Note("rpa-dpi", "桌面 RPA 为什么总是点偏？", "从多屏原点、缩放比例和进程感知模式定位坐标偏移。", "rpa"),
    Note("kafka-lag", "Kafka 消费积压与频繁再均衡", "排查订单补偿服务的延迟，调整消费批次、位点提交与背压。", "development"),
    Note("rpa-dialogs", "一闪而过的弹窗，RPA 怎样可靠接住？", "跟踪窗口句柄的变化，用事件与幂等记录处理短生命周期弹窗。", "rpa"),
    Note("rpa-rollout", "企业 RPA 如何从试点走到规模化部署", "从第一个试点走向跨部门运行，梳理流程优先级、监控和交接。", "rpa"),
    Note("ai-digital-workforce", "企业 AI 数字员工系统", "把跨部门任务拆给不同 Agent 处理，通过工作流协调 CRM 更新、数据汇总与人工审批。", "projects"),
    Note("customer-support-agent", "企业内部业务支持 Agent", "售后政策查知识库，订单进度查业务接口，权限不足或依据不全时转人工处理。", "projects"),
    Note("rag-project-retrospective", "从 0 到 1 搭建企业级 RAG 知识库项目", "售后工单接入知识库，工程师能直接核对建议和出处。系统重构后，工单处理时间缩短至 10 秒内。", "retrieval"),
    Note("rag-eight-architectures", "8 种 RAG 架构的适用场景与取舍", "对照 Naive、Corrective、Agentic、Graph 等八种检索增强架构。", "retrieval"),
    Note("vector-knowledge-base", "搭建向量知识库", "从文档解析、分块到向量入库，核对检索结果能否追溯到原文。", "retrieval"),
    Note("rag-product-design", "企业级 RAG 系统的产品设计与扩展", "把 RAG 的工程模块、选型约束和排查思路转成项目方案和交付清单。", "retrieval"),
    Note("claude-code-harness", "拆解 Claude Code 的 harness 设计", "梳理指令记忆、上下文压缩、工具扩展、反馈验证和会话持久化。", "engineering"),
    Note("codex-harness", "拆解 Codex 的 harness 设计", "从分层指令、上下文到 app-server、工具边界和验证流程。", "engineering"),
    Note("deepseek-harness", "拆解 DeepSeek Harness 的设计", "跟踪一次工具调用，了解事件如何传递、写入日志并用于恢复会话。", "engineering"),
    Note("llm-inference-optimization", "大模型推理优化：6 种核心技术", "汇总推理优化技术的选型比较，以及企业项目里的应用方式。", "engineering"),
    Note("fde-workbench", "FDE 工作台：开发、测试与部署", "从开发环境、MCP 和 Skills 到测试评估与本地部署，搭建 AI 工程交付环境。", "engineering"),
    Note("vibe-coding-project", "用 Vibe Coding 开发工单管理系统", "用 FastAPI 和 SQLite 实现工单创建、检索、状态流转和处理结果校验。", "engineering"),
    Note("ai-requirements-review", "AI 产品需求评审助手", "从产品需求、界面设计到代码与验收的一次案例演练。", "projects"),
    Note("product-knowledge-navigation", "AI 产品经理知识库导航系统", "按主题归集业务资料和项目文档，支持分类浏览和条目维护。", "projects"),
    Note("portfolio-site-demo", "个人作品集网站的设计与验收", "围绕项目职责与交付成果组织页面，核验移动端布局、项目链接和联系方式。", "projects"),
    Note("discovery", "需求调研与沟通澄清", "用访谈、现场观察和样本互证，把模糊的 AI 诉求变成可核对的问题。", "delivery"),
    Note("business-mapping", "业务梳理与需求分析", "画出实际流程和例外，从一组能判对错的样本界定 MVP。", "delivery"),
    Note("requirements-delivery", "需求表达与文档交付", "把用户故事写成可验收的承诺，处理异常、变更和交接。", "delivery"),
    Note("model-selection", "技术方案预判与 AI 模型选型", "先跑通最小可验证链路，再比较模型、规则与 Agent 方案。", "engineering"),
    Note("legacy-systems", "理解现有业务系统", "追踪业务数据的来源、流向和修改权限，确定新系统的接入位置。", "engineering"),
    Note("client-communication", "FDE 现场沟通与业务协作软技能", "从访谈和范围协商到延期预警，把关键决定记录下来。", "people"),
    Note("agent-platform", "手脑分离与边界治理", "从控制面与执行面拆分出发，梳理临时算力、凭据、长任务和团队工作区的设计取舍。", "engineering"),
)


ICONS = {
    'search': '<circle cx="10.5" cy="10.5" r="7.4"/><path d="m16 16 5 5"/>',
    'theme': '<circle cx="12" cy="12" r="9"/><path fill="currentColor" stroke="none" d="M12 3a9 9 0 0 1 0 18Z"/>',
    'external': '<path d="M6 18 18 6M6 6h12v12"/>',
    'down': '<path d="M12 3v17m-7-7 7 7 7-7"/>',
    'arrow': '<path d="M3 12h17m-7-7 7 7-7 7"/>',
    'chat': '<path d="M4 4h13v10H9l-5 4zM20 8h1v13l-4-4h-5"/>',
    'shuffle': '<path d="M3 7h3q3 0 6 5t6 5h3m-3-3 3 3-3 3M3 17h3q2 0 4-3m4-5q2-2 4-2h3m-3-3 3 3-3 3"/>',
    'menu': '<path d="M3 8h18M3 16h18"/>',
}


def icon(name):
    return f'<svg class="glyph" aria-hidden="true" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>'


def page(title, description, url, content):
    digest_css = '<link rel="stylesheet" href="/assets/trending.css?v=8"><script defer src="/assets/trending.js?v=8"></script>' if url == "/trending/" else ""
    extra = "home" if url == "/" else "reading-ui" if url.startswith("/notes/") else "tools-ui" if url in ("/lab/", SIMULATOR, REVIEW) else ""
    page_style = f'<link rel="stylesheet" href="/assets/{extra}.css?v=1">' if extra else ""
    def active(section):
        return ' aria-current="page"' if (url == section or (section == SIMULATOR and url == REVIEW)) else ""
    body_class = ' class="home-page"' if url == "/" else ""
    cover = url.split("/")[2] if url.startswith("/notes/") else "home"
    if not (ROOT / "site/assets/covers" / f"{cover}.png").is_file():
        cover = "home"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <meta name="theme-color" content="#f8f7f2">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description, quote=True)}">
  <meta property="og:title" content="{escape(title, quote=True)}">
  <meta property="og:description" content="{escape(description, quote=True)}">
  <meta property="og:type" content="{'website' if not url.startswith('/notes/') else 'article'}">
  <meta property="og:url" content="{ORIGIN}{url}">
  <meta property="og:image" content="{ORIGIN}/assets/covers/{cover}.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="canonical" href="{ORIGIN}{url}">
  <link rel="icon" href="/assets/mark.svg">
  <link rel="stylesheet" href="/assets/site.css?v=16">
  <link rel="stylesheet" href="/assets/journal.css?v=1">{page_style}{digest_css}
  <script src="/assets/theme.js?v=2"></script>
  <script defer src="/assets/reader.js?v=2"></script>
</head>
<body{body_class}>
  <a class="skip" href="#main">跳到正文</a>
  <header class="header"><div class="shell header-inner">
    <a class="brand" href="/" aria-label="Longchao 技术笔记首页"><img width="35" height="35" alt="" src="/assets/mark.svg"><span>Longchao</span></a>
    <nav aria-label="主导航" id="main-nav">
      <a href="/#practice">项目实践</a>
      <a href="/#notes"{' aria-current="page"' if url.startswith('/notes/') else ''}>技术笔记</a>
      <a href="/lab/"{active('/lab/')}>实验室</a>
      <a href="{SIMULATOR}"{active(SIMULATOR)}>沟通模拟器</a>
      <a href="/trending/"{active('/trending/')}>涨星日报</a>
      <a href="/#about">关于</a>
      <a class="menu-source" href="{REPO}">GitHub {icon('external')}</a>
    </nav>
    <div class="header-tools">
      <a class="search-link" href="/?search=#notes" aria-label="搜索文章" title="搜索文章 (⌘ / Ctrl K)">{icon('search')}</a>
      <label class="theme-control" title="配色模式">{icon('theme')}<select id="theme" aria-label="配色模式"><option value="auto">随系统</option><option value="light">浅色</option><option value="dark">深色</option></select></label>
      <a href="{REPO}" class="source-link" aria-label="GitHub 仓库">GitHub {icon('external')}</a>
      <button id="menu-toggle" aria-controls="main-nav" aria-expanded="false" aria-label="展开导航">{icon('menu')}</button>
    </div>
  </div></header>
  {content.strip()}
  <footer class="footer"><div class="shell footer-inner">
    <a href="/" class="footer-brand"><img src="/assets/mark.svg" width="22" height="22" alt=""> Longchao</a>
    <a href="{REPO}">站点源码 {icon("external")}</a>
  </div></footer>
  <button id="back-top" aria-label="回到顶部" title="回到顶部" hidden>↑</button>
</body>
</html>
"""


def topic_chip(note):
    return f'<span class="tag {note.category}">{CATEGORIES[note.category]}</span>'


def card(note):
    return f"""
<li class="note-card" data-topic="{note.category}" data-slug="{note.slug}">
  <a href="{note.url}">
    {topic_chip(note)}
    <h3>{escape(note.title)}</h3>
    <p>{escape(note.summary)}</p>
    <span class="card-action">{icon("external")}</span>
  </a>
</li>"""


FEATURED_TOPICS = (
    ("discovery", "discovery", "现场调研", "把业务诉求写成验收标准",
     "跟着一线员工走一遍流程，用真实样本确认哪些环节适合自动化。", ("访谈", "观察", "抽样")),
    ("enterprise-agent-build", "project", "项目交付", "售后工单 AI 工作台",
     "助手检索售后政策、查询订单并起草回复，客服核对依据后确认发送。", ("订单核验", "人工确认", "审计")),
    ("enterprise-rag-guide", "rag", "RAG 与知识库", "企业知识库的检索与评估",
     "用真实问题测试知识库，定位漏检、引用错误和回答不完整的原因。", ("检索", "评估", "优化")),
    ("legacy-systems", "system", "系统与架构", "梳理旧系统的数据流",
     "沿着一笔业务追踪数据从哪里来、由谁修改，确定新系统接入的位置。", ("盘点", "追踪", "集成")),
)

FEATURED_SHORTCUTS = (
    ("agent-platform", "system", "AI", "架构", "企业级 Agent 架构", "控制面、沙箱与工作区"),
    ("codex-harness", "discovery", "C", "工具链", "Codex Harness 拆解", "上下文、工具边界与验证"),
    ("fde-workbench", "rag", "工", "工作台", "FDE 工作台搭建", "从开发环境到测试与部署"),
    ("ai-digital-workforce", "project", "AI", "案例", "企业 AI 数字员工", "Multi-Agent 办公自动化"),
)


def deck_attributes(index):
    hidden = ' inert aria-hidden="true" tabindex="-1"' if index else ""
    return f'data-depth="{index}"{hidden}'


def featured_decks():
    topics = []
    for idx, (slug, tone, label, title, summary, steps) in enumerate(FEATURED_TOPICS):
        flow = "<i></i>".join(f"<span>{step}</span>" for step in steps)
        topics.append(f"""
          <a class="spotlight deck-card" href="/notes/{slug}/" data-tone="{tone}" data-peek="{label}" {deck_attributes(idx)}>
            <span class="spotlight-label"><span class="signal" aria-hidden="true"></span>{label}</span>
            <strong>{title}</strong>
            <p>{summary}</p>
            <div class="spotlight-flow" aria-hidden="true">{flow}</div>
          </a>""")
    shortcuts = [
        f"""
            <a class="hero-related deck-card" href="/notes/{slug}/" data-tone="{tone}" data-peek="{label}" {deck_attributes(idx)}>
              <span class="hero-initial" aria-hidden="true">{icon}</span>
              <span><strong>{title}</strong><small>{summary}</small></span>
            </a>"""
        for idx, (slug, tone, icon, label, title, summary) in enumerate(FEATURED_SHORTCUTS)
    ]
    return f"""
      <section class="hero-visual" aria-label="精选文章和工具" data-featured-carousel>
        <div class="deck-heading"><h2>延伸阅读</h2><span>精选文章</span></div>
        <div class="featured-stack spotlight-stack" data-stack="topics">{"".join(topics)}
        </div>
        <div class="featured-shortcuts">
          <a class="hero-related hero-simulator" href="{SIMULATOR}" data-tone="discovery">
            <span class="hero-initial" aria-hidden="true">{icon("chat")}</span>
            <span><strong>项目沟通模拟器</strong><small>三轮对话，逐轮点评</small></span>
          </a>
          <div class="featured-stack shortcut-stack" data-stack="shortcuts">{"".join(shortcuts)}
          </div>
        </div>
      </section>
"""


def homepage():
    cards = "".join(card(note) for note in NOTES)
    filters = "".join(
        f'<button type="button" data-filter="{key}" aria-pressed="false">{label}</button>'
        for key, label in CATEGORIES.items()
    )
    return f"""
<main id="main">
  <div class="hero-band">
    <div class="landscape">
      <canvas aria-hidden="true"></canvas>
      <div class="plot-marks" aria-hidden="true"><i></i><i></i><i></i></div>
      <button class="new-plot" aria-label="重新绘制山景" title="重新绘制山景">{icon('shuffle')}<span>山形</span><output>01</output></button>
    </div>
    <section class="hero shell" aria-labelledby="site-title">
      <div class="hero-copy">
        <p class="eyebrow" lang="en">Field Notes</p>
        <h1 id="site-title">技术手记<span></span></h1>
        <p class="hero-description">我是 Longchao，一名全栈工程师。<br>记录企业 AI 与自动化项目中的设计与取舍。</p>
        <div class="actions">
          <a class="button primary" href="/#notes">浏览技术笔记 {icon("down")}</a>
          <a class="button secondary" href="{SIMULATOR}">{icon('chat')} 项目沟通模拟器</a>
        </div>
      </div>
    </section>
  </div>
  <section id="practice" class="practice shell">
    <div class="section-head"><h2>项目实践</h2><span lang="en">Selected Projects</span><a class="text-link" href="/lab/">进入实验室 {icon('arrow')}</a></div>
    <div class="case-grid">{practice_cards(icon("external"))}</div>
  </section>
  <section id="notes" class="notes shell" aria-labelledby="notes-title">
    <div class="section-head">
      <h2 id="notes-title">技术笔记</h2><span lang="en">Notes Index</span>
      <label class="search">{icon("search")}<span class="visually-hidden">搜索笔记</span><input type="search" placeholder="搜索全文"><kbd>⌘ K</kbd></label>
    </div>
    <div class="notes-controls" hidden>
      <div class="filters" role="group" aria-label="按主题筛选">
        <button type="button" data-filter="all" aria-pressed="true">全部</button>{filters}
      </div>

    </div>
    <p class="search-status" id="result-count" aria-live="polite"></p>
    <ul class="notes-grid" id="note-index">{cards}</ul>
    <button type="button" id="all-notes" aria-controls="note-index" hidden>查看全部 {len(NOTES)} 篇笔记 {icon("down")}</button>
    <div class="empty-state" hidden><p>没有找到符合条件的笔记。</p><button type="button" class="text-link" id="reset-search">查看全部笔记</button></div>
  </section>
  <div class="curated shell">{featured_decks().strip()}</div>
  <section id="about" class="about shell" aria-labelledby="about-title">
    <div class="section-head"><h2 id="about-title">关于我</h2><span lang="en">Longchao</span></div>
    <div class="bio">
      <p>我做全栈开发，也负责企业 AI 和 RPA 项目的交付。写这些笔记，是为了留住项目里容易被忘掉的细节。比如一次失败的重试，或是一张工单里省下来的几分钟。</p>
      <div><a href="mailto:{EMAIL}">{EMAIL} {icon('external')}</a><a href="{PROFILE}">GitHub {icon('external')}</a></div>
    </div>
  </section>
</main>
<script src="/assets/landscape.js?v=1" defer></script>
<script src="/assets/notes.js?v=3" defer></script>
<script src="/assets/featured.js?v=5" defer></script>
"""


def note_page(note, original):
    article = original["body"]
    toc = "".join(f'<li><a href="#{section["id"]}">{escape(section["title"])}</a></li>'
                  for section in original["sections"])
    title = escape(original["title"].removeprefix("🗒️").strip())
    if "：" in title:
        lead, detail = title.split("：", 1)
        title = f'{lead}：<span class="note-detail">{detail}</span>'
    # Count CJK characters and words independently of the HTML markup.
    units = len(re.findall(r"[\u3400-\u9fff]|[a-zA-Z0-9]+", search_text(article)))
    minutes = max(1, round(units / 350))
    related = related_links(note, NOTES)
    return f"""
<main id="main" class="shell note-page">
  <div id="reading-progress" aria-hidden="true"></div>
  <header class="note-header">
    <div class="note-heading">
      <div class="note-trail">
        <a class="back-link" href="/#notes">{icon("arrow")} 技术笔记</a>
        <span aria-hidden="true">/</span><a href="/?topic={note.category}#notes">{CATEGORIES[note.category]}</a>
      </div>
      <h1>{title}</h1>
      <p class="note-byline"><span>Longchao</span><span>约 {minutes} 分钟阅读</span>
        <button class="text-link" id="resume" hidden>继续上次阅读 {icon("down")}</button>
      </p>
    </div>
    <svg class="note-plot" viewBox="0 0 300 190" aria-hidden="true" fill="none" stroke="currentColor"></svg>
  </header>
  <div class="reading-layout">
    <aside class="toc" id="contents"><nav aria-label="本页目录"><details open>
      <summary>本页目录<span class="read-percent" aria-hidden="true"></span></summary>
      <ul>{toc}</ul>
    </details></nav></aside>
    <button id="toc-toggle" aria-controls="contents" aria-expanded="false" hidden>目录</button>
    <article class="prose" aria-label="{escape(original['title'], quote=True)}">
      {overview(note.slug)}<div class="original-content">{article}</div>
      <section class="related" aria-label="相关笔记"><strong>相关笔记</strong><ul>{related}</ul></section>
    </article>
  </div>
</main>
"""


def write_file(relative, contents):
    target = OUT / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(contents, encoding="utf-8")


def articles():
    originals = json.loads((ORIGINAL / "index.json").read_text(encoding="utf-8"))
    for slug, entry in originals.items():
        entry["body"] = (ORIGINAL / f"{slug}.html").read_text(encoding="utf-8")
    for path in sorted((ROOT / "content/engineering").glob("[a-z]*.html")):
        source = path.read_text(encoding="utf-8")
        title, body = source.split("</h1>", 1)
        sections = []

        def heading(match):
            anchor = f"section-{len(sections) + 1}"
            sections.append({"id": anchor, "title": unescape(match[1])})
            return f'<h2 id="{anchor}">{match[1]}</h2>'

        originals[path.stem] = {"title": title.removeprefix("<h1>"), "sections": sections,
                                "body": re.sub(r"<h2>(.*?)</h2>", heading, body)}
    if set(originals) != {note.slug for note in NOTES}:
        raise ValueError("Check article inventory against NOTES")
    return originals


def search_text(body):
    text = unescape(re.sub(r"<[^>]*>", " ", body))
    return " ".join(text.split())


def build():
    # Build into the Pages directory while preserving unrelated repository files.
    shutil.copytree(ROOT / "site", OUT, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("._*", ".DS_Store"))
    issue = json.loads(trending.SNAPSHOT.read_text())
    write_file("trending/index.html", page(f"GitHub 涨星日报 · {issue['date']} · Longchao", issue["headline"],
               "/trending/", trending.report()))
    write_file("index.html", page("Longchao 技术笔记", "企业 AI 落地、FDE 和 Agent 工程的个人技术笔记。", "/", homepage()))
    originals = articles()
    for slug, entry in originals.items():
        body = entry["body"]
        if not entry["sections"] or any(f'id="{item["id"]}"' not in body for item in entry["sections"]):
            raise ValueError(f"Broken table of contents: {slug}")
        if re.search(r'飞书文档 - 图片|附件需原访问权限|代码块\u200b|<pre><code>\s*</code>|<tr>(?:<td>\s*</td>)+</tr>', body):
            raise ValueError(f"Review incomplete export: {slug}")
        for image in re.findall(r'<img src="/([^"]+)"', body):
            if not (ROOT / "site" / image).is_file():
                raise ValueError(f"Missing image in {slug}: {image}")
        if "source-gap" in body:
            print(f"{slug}: source material pending")
    index = {slug: entry["title"] + " " + search_text(entry["body"]) for slug, entry in originals.items()}
    write_file("assets/search.json", json.dumps(index, ensure_ascii=False))
    lab = (ROOT / "templates/lab.html").read_text(encoding="utf-8")
    write_file("lab/index.html", page("交互实验室 · Longchao", "交互探索 Agent、RAG 和流程自动化。", "/lab/", lab))
    for note in NOTES:
        original = originals[note.slug]
        write_file(f"notes/{note.slug}/index.html",
                   page(f"{original['title']} · Longchao 技术笔记", note.summary, note.url, note_page(note, original)))
    simulator = (ROOT / "templates/simulator.html").read_text(encoding="utf-8")
    write_file("simulator/index.html", page("项目沟通模拟器 · Longchao 技术笔记",
               "在虚构项目中练习三轮业务沟通，并查看四维反馈和复盘。", SIMULATOR, simulator))
    review = (ROOT / "templates/simulator-review.html").read_text(encoding="utf-8")
    write_file("simulator/review/index.html", page("项目沟通复盘 · Longchao 技术笔记",
               "查看一次项目沟通练习的四维诊断、逐轮反馈和下一步问题。", REVIEW, review))
    write_file("404.html", page("页面未找到 · Longchao 技术笔记", "返回 Longchao 技术笔记首页。", "/404.html",
                               '<main class="shell missing" id="main"><p>404</p><div><h1>页面未找到</h1><a class="text-link" href="/">← 返回首页</a></div></main>'))
    write_file("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n")
    locations = "".join(f'<url><loc>{ORIGIN}{url}</loc></url>' for url in ["/", "/trending/", "/lab/", SIMULATOR, *(note.url for note in NOTES)])
    write_file("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               f'{locations}</urlset>\n')


if __name__ == "__main__":
    build()
