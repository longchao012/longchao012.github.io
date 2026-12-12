"""Build the static Pages directory from article originals and site assets."""
from dataclasses import dataclass
from html import escape, unescape
from pathlib import Path
import json
import re
import shutil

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
    Note("enterprise-agent-build", "搭建一个企业级 Agent（已落地）", "沿着企业售后工单工作台，记录从需求、原型和技术选型到开发及交付的过程。", "projects"),
    Note("enterprise-rag-guide", "企业级 RAG 深度指南", "从文档处理和检索讲到评估、优化与生产级知识系统。", "retrieval"),
    Note("rpa-selection", "哪些流程值得交给 RPA？", "从重复性、复杂度、价值与可行性入手，给候选流程打分，确定试点顺序。", "rpa"),
    Note("qwen-writing", "从 Qwen 到个人写作模型", "用自己的数据做一次 LoRA 微调，比较基线、训练结果和盲测表现。", "engineering"),
    Note("rpa-finance", "财务自动化与对账异常处理", "发票录入、流水匹配与差异复核，记录一套财务自动化流程如何落地。", "rpa"),
    Note("scheduler-recovery", "分布式定时任务重复与漏执行", "从 Cron 漂移到幂等补偿，梳理多实例任务的触发与恢复。", "development"),
    Note("rpa-locators", "Shadow DOM 与 iframe 定位实战", "在嵌套页面里定位控件，区分加载延迟、遮挡和选择器失效。", "rpa"),
    Note("rpa-dpi", "桌面 RPA 为什么总是点偏？", "从多屏原点、缩放比例和进程感知模式定位坐标偏移。", "rpa"),
    Note("kafka-lag", "Kafka 消费积压与频繁再均衡", "排查订单补偿服务的延迟，调整消费批次、位点提交与背压。", "development"),
    Note("rpa-dialogs", "一闪而过的弹窗，RPA 怎样可靠接住？", "跟踪窗口句柄的变化，用事件与幂等记录处理短生命周期弹窗。", "rpa"),
    Note("rpa-rollout", "企业 RPA 如何从试点走到规模化部署", "从第一个试点走向跨部门运行，梳理流程优先级、监控和交接。", "rpa"),
    Note("ai-digital-workforce", "企业 AI 数字员工系统", "Multi-Agent 办公自动化平台的场景设计、角色分工与关键实现。", "projects"),
    Note("customer-support-agent", "企业内部业务支持 Agent", "基于 RAG 与 Function Calling 的内部业务支持系统，包括检索、工具调用和开发实践。", "projects"),
    Note("rag-project-retrospective", "从 0 到 1 搭建企业级 RAG 知识库项目", "从一句“E4 亮了”看企业知识库如何接入售后工单。重构系统架构、调整 AI 模型后，工单处理时间缩短至 10 秒内。", "retrieval"),
    Note("rag-eight-architectures", "RAG 实战：一文拆解 8 种 RAG 架构", "对照 Naive、Corrective、Agentic、Graph 等八种检索增强架构。", "retrieval"),
    Note("vector-knowledge-base", "搭建向量知识库", "从 Embedding API、数据处理到向量数据库，附原文的完整代码示例。", "retrieval"),
    Note("rag-product-design", "AI 产品经理实战：设计可扩展的企业级 RAG 系统", "把 RAG 的工程模块、选型约束和排查思路转成项目方案和交付清单。", "retrieval"),
    Note("claude-code-harness", "拆解 Claude Code 的 harness 设计", "梳理指令记忆、上下文压缩、工具扩展、反馈验证和会话持久化。", "engineering"),
    Note("codex-harness", "拆解 Codex 的 harness 设计", "从分层指令、上下文到 app-server、工具边界和验证流程。", "engineering"),
    Note("deepseek-harness", "拆解 DeepSeek Harness 的设计", "拆解能力接缝、事件流水线与会话事件日志的职责。", "engineering"),
    Note("llm-inference-optimization", "大模型推理优化：6 种核心技术", "汇总推理优化技术的选型比较，以及企业项目里的应用方式。", "engineering"),
    Note("fde-workbench", "FDE 工作台搭建实战", "从开发环境、MCP 和 Skills 到测试评估与本地部署，搭建 AI 工程交付环境。", "engineering"),
    Note("vibe-coding-project", "从零搭建可运行的 AI 项目", "用工单管理系统走通 Vibe Coding 的环境准备、项目规则、任务拆分与验证。", "engineering"),
    Note("ai-requirements-review", "AI 产品需求评审助手", "从产品需求、界面设计到代码与验收的一次案例演练。", "projects"),
    Note("product-knowledge-navigation", "AI 产品经理知识库导航系统", "通过产品设计、知识分类和代码示例搭建可浏览的知识导航。", "projects"),
    Note("portfolio-site-demo", "AI 产品经理个人作品集网站 Demo", "用需求、页面视觉与完整 Demo 说明个人作品集网站的搭建和验收。", "projects"),
    Note("discovery", "需求调研与沟通澄清", "用访谈、现场观察和样本互证，把模糊的 AI 诉求变成可核对的问题。", "delivery"),
    Note("business-mapping", "业务梳理与需求分析", "画出实际流程和例外，从一组能判对错的样本界定 MVP。", "delivery"),
    Note("requirements-delivery", "需求表达与文档交付", "把用户故事写成可验收的承诺，处理异常、变更和交接。", "delivery"),
    Note("model-selection", "技术方案预判与 AI 模型选型", "先跑通最小可验证链路，再比较模型、规则与 Agent 方案。", "engineering"),
    Note("legacy-systems", "理解现有业务系统", "用访谈、资料和数据流画出现状地图，确定集成切口。", "engineering"),
    Note("client-communication", "FDE 现场沟通与业务协作软技能", "从访谈和范围协商到延期预警，把关键决定记录下来。", "people"),
    Note("agent-platform", "手脑分离与边界治理", "从控制面与执行面拆分出发，梳理临时算力、凭据、长任务和团队工作区的设计取舍。", "engineering"),
)


def page(title, description, url, content):
    body_class = ' class="home-page"' if url == "/" else ""
    cover = url.split("/")[2] if url.startswith("/notes/") else "home"
    if not (ROOT / "site/assets/covers" / f"{cover}.png").is_file():
        cover = "home"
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
  <meta property="og:type" content="{'website' if not url.startswith('/notes/') else 'article'}">
  <meta property="og:url" content="{ORIGIN}{url}">
  <meta property="og:image" content="{ORIGIN}/assets/covers/{cover}.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="canonical" href="{ORIGIN}{url}">
  <link rel="icon" href="/assets/icon.png">
  <link rel="stylesheet" href="/assets/site.css?v=15">
  <link rel="stylesheet" href="/assets/experience.css?v=1">
  <script src="/assets/theme.js"></script>
  <script defer src="/assets/reader.js"></script>
</head>
<body{body_class}>
  <a class="skip" href="#main">跳到正文</a>
  <header class="header"><div class="shell header-inner">
    <a class="brand" href="/" aria-label="Longchao 技术笔记首页"><span class="monogram" aria-hidden="true">L<span>.</span></span><span class="brand-name">Longchao</span><span class="brand-note">技术笔记</span></a>
    <nav aria-label="主导航">
      <a class="nav-practice" href="/#practice">项目实践</a>
      <a href="/#notes">技术笔记</a>
      <a href="/lab/">实验室</a>
      <a href="{SIMULATOR}">沟通模拟器</a>
      <a class="nav-about" href="/#about">关于</a>
      <a class="nav-repo" href="{REPO}">GitHub</a>
      <select id="theme" aria-label="配色模式"><option value="auto">随系统</option><option value="light">浅色</option><option value="dark">深色</option></select>
    </nav>
  </div></header>
  {content.strip()}
  <footer class="footer"><div class="shell footer-inner">
    <a href="/" class="footer-brand">Longchao 技术笔记</a>
    <a href="{REPO}">站点源码</a>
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
    <span class="card-action">阅读笔记</span>
  </a>
</li>"""


FEATURED_TOPICS = (
    ("discovery", "discovery", "现场调研", "需求是怎么问出来的？",
     "从一句「我们想上 AI」开始，用访谈、观察和样本收敛问题。", ("访谈", "观察", "抽样")),
    ("enterprise-agent-build", "project", "项目实战", "企业级 Agent 如何交付？",
     "用一个售后工单项目，串起需求澄清、页面原型、技术选型和开发交付。", ("定范围", "做原型", "交付")),
    ("enterprise-rag-guide", "rag", "RAG 与知识库", "RAG 怎么走到生产？",
     "从文档处理和检索出发，梳理评估、优化与生产级知识系统。", ("检索", "评估", "优化")),
    ("legacy-systems", "system", "系统与架构", "怎么接手公司里的旧系统？",
     "通过访谈、资料和数据流画出现状地图，找到风险可控的集成切口。", ("盘点", "追踪", "集成")),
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
      <section class="hero-visual" aria-label="精选文章与互动练习" data-featured-carousel>
        <div class="visual-orbit" aria-hidden="true"></div>
        <div class="featured-stack spotlight-stack" data-stack="topics">{"".join(topics)}
        </div>
        <div class="featured-shortcuts">
          <a class="hero-related hero-simulator" href="{SIMULATOR}" data-tone="discovery">
            <span class="hero-initial" aria-hidden="true">练</span>
            <span><strong>项目沟通模拟器</strong><small>三轮对话，查看复盘</small></span>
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
      {featured_decks().strip()}
    </section>
  </div>
  <section id="practice" class="practice shell">
    <div class="section-head"><h2>项目实践</h2><a class="text-link" href="/lab/">进入交互实验室 →</a></div>
    <div class="case-grid">{practice_cards()}</div>
  </section>
  <section id="notes" class="notes shell" aria-labelledby="notes-title">
    <div class="section-head">
      <h2 id="notes-title">技术笔记</h2>
      <p>从看懂业务现场，到设计能运行、能验收的系统。</p>
    </div>
    <div class="notes-controls" hidden>
      <div class="filters" role="group" aria-label="按主题筛选">
        <button type="button" data-filter="all" aria-pressed="true">全部</button>{filters}
      </div>
      <label class="search"><span class="visually-hidden">搜索笔记</span><input type="search" placeholder="全文搜索 · ⌘ / Ctrl K"></label>
    </div>
    <p class="search-status" id="result-count" aria-live="polite"></p>
    <ul class="notes-grid">{cards}</ul>
    <div class="empty-state" hidden><p>没有找到符合条件的笔记。</p><button type="button" class="text-link" id="reset-search">查看全部笔记</button></div>
  </section>
  <section class="sim-home shell" aria-labelledby="practice-title">
    <div><h2 id="practice-title">项目沟通模拟器</h2><p>用三轮对话练习澄清问题、量化目标和界定试点。</p></div>
    <a class="button primary" href="{SIMULATOR}">试一次沟通练习</a>
  </section>
  <section id="about" class="about shell" aria-labelledby="about-title">
    <div>
      <h2 id="about-title">关于 Longchao</h2>
      <p>我关注企业里的 AI 系统怎样从原型走到可交付、可维护。这里记录我对 Agent 工程、系统边界和 FDE 交付的思考。</p>
      <p>邮箱 <a class="text-link" href="mailto:{EMAIL}">{EMAIL}</a></p>
    </div>
    <a class="button secondary" href="{PROFILE}">我的 GitHub</a>
  </section>
</main>
<script src="/assets/notes.js?v=2" defer></script>
<script src="/assets/featured.js?v=5" defer></script>
"""


def note_page(note, original):
    article = original["body"]
    toc = "".join(f'<li><a href="#{section["id"]}">{escape(section["title"])}</a></li>'
                  for section in original["sections"])
    title = escape(original["title"])
    related = related_links(note, NOTES)
    return f"""
<main id="main" class="shell note-page">
  <div id="reading-progress" aria-hidden="true"></div>
  <a class="back-link" href="/#notes">返回技术笔记</a>
  <button class="text-link" id="resume" hidden>继续上次阅读</button>
  <header class="note-header">
    {topic_chip(note)}
    <h1>{title}</h1>
    <p class="note-byline">Longchao</p>
  </header>
  <div class="reading-layout">
    <aside class="toc"><nav aria-label="本页目录"><details open><summary>本页目录</summary><ul>{toc}</ul></details></nav></aside>
    <button id="toc-toggle" hidden>目录</button>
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
                               '<main class="shell missing" id="main"><h1>页面未找到</h1><p><a class="text-link" href="/">返回首页</a></p></main>'))
    write_file("robots.txt", f"User-agent: *\nAllow: /\nSitemap: {ORIGIN}/sitemap.xml\n")
    locations = "".join(f'<url><loc>{ORIGIN}{url}</loc></url>' for url in ["/", "/lab/", SIMULATOR, *(note.url for note in NOTES)])
    write_file("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
               f'{locations}</urlset>\n')


if __name__ == "__main__":
    build()
