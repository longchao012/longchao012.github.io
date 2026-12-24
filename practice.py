"""Entry points for case studies and related reading."""
from html import escape
from engravings import plate

PRACTICE = {
    "rag-project-retrospective": (
        "知识库复盘", "工单处理从 11 分钟到 10 秒内",
        "将 RAG 知识库接入售后工单系统，工程师在工单里就能查看处理建议和对应的手册条款，省去逐份翻查资料的时间。",
        "rag", "混合检索", "模型调整", "流程重构",
        [
            ("业务问题", "一线工程师需要在七处资料里查找同一个故障的解决办法。"),
            ("关键取舍", "同时看接口耗时和工程师核对、回填的时间，保留版本、权限与引用校验。"),
            ("落地结果", "一期平均处理时长从 11 分钟降到 6.1 分钟。后续重构系统架构、调整 AI 模型，工单处理缩短至 10 秒内。"),
        ], "rag", "试试检索与重排",
    ),
    "agent-platform": (
        "Agent 架构", "Agent 任务中断后可由团队接手",
        "平台为每个任务分配独立沙箱，把进度和文件保存在团队工作区。执行中断后，成员可以接着上次的进度继续处理。",
        "discovery", "控制面", "沙箱", "工作区",
        [
            ("设计场景", "多个团队共用 Agent 服务，长任务可能经历工作进程退出、重试和接管。"),
            ("关键取舍", "把调度和持久状态放在控制面，用短生命周期的沙箱运行工具，将凭据留在代理侧。"),
            ("验证方法", "中断一次执行，检查新实例能否恢复任务、旧实例能否继续写入，以及工作区是否保留。"),
        ], "architecture", "探索架构图",
    ),
    "rpa-finance": (
        "RPA 实践", "单笔报销从 20 分钟缩短到 5 分钟",
        "机器人自动录入发票、匹配银行流水，把差异交给财务复核。发票处理准确率从 92% 提升到 99.5%。",
        "project", "票据识别", "流水匹配", "人工复核",
        [
            ("业务问题", "发票、银行流水和财务系统分散，人工搬运数据容易遗漏，也很难追溯差异。"),
            ("关键取舍", "分阶段接入识别、核验与匹配。把未匹配、重复和规则冲突的记录交给相应负责人。"),
            ("验收口径", "同时看单笔处理时间、识别准确率、异常闭环和账目核对结果。"),
        ], "rpa", "模拟一次对账",
    ),
}

READING = [
    ("discovery", "business-mapping", "requirements-delivery", "client-communication"),
    ("rag-project-retrospective", "rag-eight-architectures", "enterprise-rag-guide", "vector-knowledge-base", "rag-product-design"),
    ("agent-platform", "enterprise-agent-build", "ai-digital-workforce", "customer-support-agent"),
    ("rpa-finance", "rpa-selection", "rpa-rollout", "legacy-systems", "model-selection"),
    ("rpa-dialogs", "rpa-dpi", "rpa-locators", "rpa-rollout"),
    ("scheduler-recovery", "kafka-lag", "rpa-rollout", "enterprise-agent-build"),
    ("claude-code-harness", "codex-harness", "deepseek-harness", "agent-platform"),
    ("qwen-writing", "llm-inference-optimization", "model-selection"),
    ("fde-workbench", "vibe-coding-project", "enterprise-agent-build"),
    ("ai-requirements-review", "product-knowledge-navigation", "portfolio-site-demo", "requirements-delivery"),
]

TOOLS = {
    "discovery": ("/simulator/", "练习需求澄清"),
    "client-communication": ("/simulator/", "试试项目沟通模拟器"),
    "enterprise-agent-build": ("/lab/#agent", "查看 Agent 执行过程"),
    "rpa-selection": ("/lab/#choice", "比较自动化方案"),
    "model-selection": ("/lab/#cost", "估算模型调用成本"),
    "enterprise-rag-guide": ("/lab/#rag", "试试检索与重排"),
}


def practice_cards(arrow):
    cards = []
    for index, (slug, (label, title, description, *_)) in enumerate(PRACTICE.items(), 1):
        cards.append(f"""
        <a class="case-link" href="/notes/{slug}/">
          <div class="case-plate">
            <span class="case-kind"><b>{index:02}</b> {label}</span>{arrow}{plate(slug)}
          </div>
          <h3>{title}</h3><p>{description}</p>
        </a>""")
    return "".join(cards)


def overview(slug):
    if slug not in PRACTICE:
        return ""
    *_, details, demo, label = PRACTICE[slug]
    rows = "".join(f"<dt>{key}</dt><dd>{value}</dd>" for key, value in details)
    return f"""<section class="case-overview"><h2>实践概览</h2><dl>{rows}</dl>
        <a class="text-link" href="/lab/#{demo}">{label} →</a></section>"""


def related_links(note, notes):
    topics = [slug for group in READING if note.slug in group for slug in group]
    topics.extend(other.slug for other in notes if other.category == note.category)
    by_slug = {other.slug: other for other in notes}
    links = []
    if note.slug in TOOLS:
        url, label = TOOLS[note.slug]
        links.append(f'<li><a href="{url}">{label} →</a></li>')
    for slug in dict.fromkeys(topics):
        if slug != note.slug and len(links) < 4:
            other = by_slug[slug]
            links.append(f'<li><a href="{other.url}">{escape(other.title)}</a></li>')
    return "".join(links)
