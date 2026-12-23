"""Editorial additions for known gaps in the December exports."""
from html import escape
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
APP = ROOT / 'examples/tickets'


def package_demo():
    folder = ROOT / 'site/examples'
    folder.mkdir(exist_ok=True)
    page = (APP / 'static/index.html').read_text()
    demo = page[:page.index('async function api')] + (APP / 'demo.js').read_text() + page[page.index('function bind'):]
    (folder / 'tickets.html').write_text(demo)
    with ZipFile(folder / 'tickets.zip', 'w') as archive:
        for file in ['app.py','static/index.html','requirements.txt','tests/test_app.py','README.md','AGENTS.md','PRD.md','.gitignore','企业工单管理系统.html']:
            data = demo.encode() if file.endswith('系统.html') else (APP / file).read_bytes()
            archive.writestr(ZipInfo(file), data, compress_type=ZIP_DEFLATED)


def row(line, cell='td'):
    return '<tr>' + ''.join(f'<{cell}>{escape(v)}</{cell}>' for v in line.split('|')) + '</tr>'


def table(text):
    header, *lines = text.strip().splitlines()
    assert all(line.count('|') == header.count('|') for line in lines)
    return ('<div class="feishu-table-wrap"><table><thead>' + row(header, 'th')
            + '</thead><tbody>' + ''.join(map(row, lines)) + '</tbody></table></div>')


def code(text):
    return '<pre><code>' + escape(text.strip(), quote=False) + '</code></pre>'


def pseudo(text):
    return '<p><strong>伪代码</strong></p>' + code(text)


agent = [
table("""看哪一层|拿工单核验页举例
使用人|当前是接单人还是复核人？两个人能做的操作不一样。
任务|这一步要判断能不能发出回复，先把待核验的原稿摆出来。
信息|型号、故障描述、引用的条款要能同时看到。
动作|点引用定位到原段落，修改回复时保留原稿。
状态|检索没有命中、模型还在生成、生成失败，各给一个明确提示。
后果|确认后谁能看到回复？重复点击会不会发两次？"""),
table("""位置|负责|边界
页面|展示草稿、证据和待确认事项|按钮是否可见不能代替鉴权
API|核验身份、资源归属、当前状态和版本|不接受前端自报的操作者
检索|在可读范围内返回片段和出处|无证据就返回空集
模型适配层|把流式响应还原成草稿和引用候选|无权发送回复或关闭工单
数据库|在同一事务内记录状态变更和审计|写入失败时一并回滚
Worker|领取索引和评测任务，记录进度|重试时按任务键去重"""),
table("""决策|当前选择|什么情况下重看
主接口|已选择独立 TypeScript API|出现可复现的并发瓶颈再与 Go 比较
业务数据|已选择 PostgreSQL|用同一套事务与迁移用例比较 Prisma 和 Drizzle
异步任务|已选择数据库任务表，延后 Redis|积压影响在线查询时再拆
模型|DeepSeek 走统一适配层|更换模型时重跑流式、引用和异常用例
中文检索|暂选关键词与向量双路召回|用同一批型号、别名和口语问法验证召回
部署|延后确定云环境|先验证备份、恢复和回滚"""),
table("""要验收什么|拿什么核对|什么情况下退回
写入边界|越权请求的响应和数据库前后快照|接口报错，记录却已经改变
模型输出|原始事件、解析结果和引用校验记录|断流的半句话进入正式回复
任务恢复|同一个任务重复投递的执行记录|多出一份索引或重复发送
尚未定案的选型|候选方案、测试数据、负责人|只有结论，复现不了比较过程"""),
table("""阶段|交付|进入下一步之前
D01|数据模型与迁移|验证冲突、事务回滚和重新建库
D02|会话和权限|跨团队访问被拒绝
D03|工单工作台|同一工单并发领取只能成功一次
D04|知识版本与检索|能从命中片段找到有效原文
D05|模型运行记录|断流后仍可识别未完成的原稿
D06|人工确认|能比对原稿、修改稿和确认人
D07|固定评测集|按知识和运行版本重放失败样本
D08|审计与异常复核（建议）|查漏记的操作、重复任务和失败重试
D09|全链路验收|用同一张工单走完主流程和失败分支
D10|部署与恢复|验证环境配置、备份和回退"""),
code("""读完 D00、任务索引和当前阶段的任务书，先告诉我三件事：
上一步留下了哪些可用的输入？本轮只验收哪一件事？哪些文件会改？
缺少前置证据就停下来，列出缺什么。不要替我扩大范围。

先给出一个能复现问题的例子，再做最小改动。
用同一份输入重跑，另测一条会被拒绝的路径。
交付时列出改动、验证命令、实际输出和仍未验证的部分。
涉及权限放宽、删除数据或向外发送消息，先等我确认。
通过测试后把索引更新为“待人工验收”，等我确认后再进入下一阶段。"""),
code("""请用同一条售后问题跑四遍，把每次返回的文档版本、片段编号和原文位置列出来。
1. 用完整型号提问，再换成业务常用的简称，核对两次引用。
2. 换成无权访问该文档的账号。检查召回候选、摘要和引用，均不得出现该内容。
3. 发布新版本并撤下旧版，重复原问题，确认引用指向新条款。
4. 问一条资料里没有答案的问题。记下缺少的条件，返回补问或转人工。
保留每次的查询条件、候选顺序和耗时。失败时注明从哪一步开始偏离预期。""")]

guide = [
table("""在线步骤|以“XR-7200 还能保修吗”为例
理解问题|保留完整型号，识别保修资格这个意图
召回|按账号权限和文档有效期过滤，分别查型号和保修条款
重排|同型号、适用地区一致的条款优先
组装上下文|把期限、起算日和例外条款一起交给模型
回答|给出条款出处，缺购买日期就先问日期"""),
table("""抽检样本|解析后看哪里
双栏 PDF|读完左栏再进右栏，页眉页脚没有插进句子
扫描件|逐字核对型号中的 0 和 O，抽查小数点
电子表格|每行数值仍能对应列名、单位和合并表头
演示文稿|图注和结论保留在同一页，能回到原页
带标题的文档|同名小节能通过上级标题区分"""),
table("""方法|用在哪|最容易漏掉什么
固定长度|快速跑一轮基线|段尾的限制条件可能落到下一块
语义分块|没有固定标题的访谈记录|话题相近的不同产品可能混在一起
递归分块|章节清楚的操作手册|先按标题、段落、句子依次切，超长表格另处理
滑动窗口|上下句依赖强的连续文本|相邻块重复，拼上下文前要去重
父子分块|有总则和例外的制度|用短条款检索，回取父段时再核对权限"""),
table("""环节|一组可试的起点|检查方法
范围|两路使用相同的租户、权限和版本条件|换账号重放同一问题
关键词|保留型号与错误码，各查前 20 条|看 XR-7200 是否被拆散
向量|用自然问法取前 20 条|用“三包”和“坏了能免费修吗”对照
融合|按片段 ID 合并，对每路名次累加 1/(60+名次)|未命中的一路不计分
重排|先试前 10 条重排，最多保留 3 条证据|证据不足时允许少返回或不回答"""),
table("""失败样本|先查哪一步|只改一处再重跑
准确型号搜不到|查看分词结果|保留带连字符的完整型号
换个说法就找不到|对照关键词和向量两路候选|为业务简称补同义表达
正确段落进了候选却没进提示词|记录融合前后和重排后的名次|扩大重排候选范围，观察延迟
引用了过期规则|按版本检查候选|在召回前排除失效文档"""),
table("""信号|复查动作|怎么确认修好
新制度已经生效，仍然答旧条款|对齐发布时间、索引版本和缓存键|重放旧问题并点开新引用
无结果的问题变多|按产品和问法分组抽样|区分资料缺失与检索漏召
用户说出处不对|从引用跳回原页，检查表头和段落偏移|把错位样本放进回归集
高峰时回答变慢|分开看排队、检索、重排和首字耗时|在相同并发下复测 P95""")]

vector = [
'<p>沿用前面读出的 pdf_pages 和 md_pages。先把两组文档放到一起，保留每一页的来源信息。整本书拼成一个字符串，等到要标注引用页码时就麻烦了。</p>' +
code("""from langchain_text_splitters import RecursiveCharacterTextSplitter

docs = [d for d in [*pdf_pages, *md_pages] if d.page_content.strip()]
if not docs:
    raise ValueError("没有读到正文，先检查文件路径和解析结果")"""),
code(r"""CHUNK_OVERLAP = 50
splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n\n", "\n", "。", "；", " ", ""],
    length_function=len,
    add_start_index=True,
)
split_docs = splitter.split_documents(docs)
for part in split_docs[:3]:
    print(part.metadata, len(part.page_content))
    print(part.page_content[:80])""") +
'<p>先看前三块的开头，检查页眉有没有反复出现，句子是否从中间断掉。这里的 50 是期望重叠的字符数，分隔符的位置会影响实际重叠长度。下面是原样本的输出，换一批文档总数也会变。</p>',
code("""from pathlib import Path

file_paths = sorted(p for p in file_paths
                    if Path(p).suffix.lower() in {".md", ".pdf"}
                    and not Path(p).name.startswith("._"))
if not file_paths:
    raise FileNotFoundError(f"目录里没有可读的 PDF 或 Markdown：{folder_path}")
for path in file_paths[:3]:
    print(Path(path).name, Path(path).stat().st_size, "bytes")"""),
'<p>上面打印的是教材原文。下面几条商品评论是教材里的摘要练习，不能直接当成切分结果。拿到评论原文后，可以逐条处理，保留编号，免得把台灯的售后问题写进牙刷的评价里。</p>' +
pseudo("""逐条读取（编号，评论原文）：
    摘要 = 概括商品、实际体验和售后结果，原文没提到的略过
    对照原文复查价格、日期和否定词
    输出 编号、摘要""") + '<p>教材中的输出示例：</p>']

fills = {
    'enterprise-agent-build': agent,
    'enterprise-rag-guide': guide,
    'vector-knowledge-base': vector,
    'fde-workbench': [code('python --version\npython -m pip --version') +
        '<p>如果 macOS 或 Linux 只识别 python3，创建环境时也用 python3 -m venv .venv。激活后再看 pip 的路径，应该落在当前项目的 .venv 里。</p>'],
    'rag-eight-architectures': [pseudo("""候选 = 在用户可读的有效文档里检索(问题)
证据 = 逐段筛出能回答问题且适用当前型号的条款(候选)
如果 证据不足 且 问题允许公开检索：
    公开问法 = 去掉姓名、工单号和内部资料后重新表述(问题)
    补充 = 查询允许访问的公开来源(公开问法)
    证据 = 按来源和版本去重(证据 + 核对适用范围后的补充)
如果 条款互相冲突 或 证据仍不足：
    返回 缺失的条件和待核实的出处，交给人工确认
返回 只依据证据生成的回答及逐条引用""") +
        '<p>例如厂商网页可以补充公开的规格参数，但一份内部采购合同能否延期保修，要回到合同条款里查。</p>'],
    'rag-product-design': [
        code("""片段 01
章节：第一章 / 产品介绍
正文：本产品是一套企业智能客服系统，主要服务于售前咨询和售后服务。""") +
        '<p>这里有个容易忽略的细节。第二章只有“售后服务”这个标题，正文还没出现。先把它记作后续段落的章节路径，不单独入库。否则用户一问售后，搜到的可能只有这四个字。</p>',
        table("""问题：退款申请从哪里提交？|初排|重排
退款多久能到账|第 1 位|第 3 位
退款申请入口及提交步骤|第 2 位|第 1 位
申请退款需要准备的材料|第 3 位|第 2 位""") +
        '<p>这组顺序用来说明判断方法。问的是“从哪里提交”，能指出入口的段落应该排在前面。把问题换成“钱什么时候回来”，到账时间才该排第一。</p>'],
    'llm-inference-optimization': [table("""权重格式|每个参数|70 亿个参数（十进制）|折合 GiB
FP32|4 字节|28 GB|约 26.08
FP16|2 字节|14 GB|约 13.04
INT8|1 字节|7 GB|约 6.52
INT4|两个参数占 1 字节|3.5 GB|约 3.26""") +
        '<p>以 FP16 为例，70 亿乘以 2，得到 140 亿字节。换算成 GiB 要再除以 1024 的三次方。看显存时先把单位对齐。</p>'],
    'vibe-coding-project': [
        '<p><a href="/examples/tickets.html">在浏览器里试用工单流程</a> · <a href="/examples/tickets.zip">下载完整 Python 项目和独立 HTML</a></p><p>先试着提交一张“月报无法导出”的工单，再点开它，填入处理结果并标为已解决。网页版刷新就会重置。要检查数据有没有真正写进 SQLite，请运行下方的本地版本。</p>',
        table("""任务|输入和输出|怎么验收
初始化|建立数据库和健康检查接口|连续启动两次，不清空已有工单
建单|提交标题与描述，返回编号|空标题不能保存，带引号的描述能原样读出
查询|按关键词查列表，按编号查详情|不存在的编号返回 404
处理|保存状态和处理结果|标为已解决时必须写明处理结果
联调|页面展示全量状态统计|查询只改变列表，保存状态后统计随之更新"""),
        code('http://127.0.0.1:8000/') + '<p>提交一条测试记录，重启服务后按标题搜索。还能查到，再看项目目录下是否生成了 tickets.db。</p>']
}


def supplement(slug, body):
    if slug == 'product-knowledge-navigation':
        body = body.replace('AI 产品经理相关学习资料和项目文章', '产品方案、技术资料和项目记录')
        # This category is part of a sample prompt, outside normal prose editing.
        body = body.replace('6. FDE 项目实战', '6. FDE 项目交付')
    if slug in fills:
        holes = (r'<figure class="feishu-visual-block"><span class="source-gap">[^<]+</span></figure>'
                 r'|<p class="source-gap">[^<]+</p>')
        parts = re.split(holes, body)
        if len(parts) != len(fills[slug]) + 1:
            raise ValueError(f"Export changed, review supplements for {slug}")
        body = parts[0] + ''.join(add + rest for add, rest in zip(fills[slug], parts[1:]))
    if slug == 'legacy-systems':
        body = append_rows(body, '图类型', ['痛点热力图|把等待、返工和人工抄录标在具体步骤，注明频次与耗时|流程图叠加颜色，附抽样记录|业务负责人、实施团队'])
        body = append_rows(body, '核心要点', ['现场交接|抽一笔已办结的单据，沿四张图走一遍。把卡点、证据、责任人和下一次核对日期填进同一张痛点表。'])
    if slug == 'codex-harness':
        body = append_rows(body, 'Codex 的实现', [
            '上下文|按需读取文档，压缩长会话，只传环境变化|压缩后检查任务约束和未完成事项是否还在',
            '交互协议|App Server 通过事件通知宿主处理进度和审批请求|界面可以区分正在执行和等待确认',
            '工具与边界|用 worktree 分开改动，沙箱限制可访问的资源|工作目录隔离和权限控制要分别检查',
            '反馈|把验证命令写进仓库规范|换一个人检出同一提交，也能复跑并核对结果'])
    if slug == 'vector-knowledge-base':
        body = body.replace("file_type = file_path.split('.')[-1]", "file_type = file_path.split('.')[-1].lower()")
        body = body.replace('text = texts[1]', 'if not texts:\n    raise ValueError("文件已找到，但解析结果为空")\ntext = next((t for t in texts if "Summarizing" in t.metadata.get("source", "")), texts[0])')
        body = body.replace('meta_data 为文档', 'metadata 为文档')
        body = body.replace('# 知识库中相邻文本重合长度</code></pre>\n<pre><code>', '# 知识库中相邻文本重合长度\n')
    if slug == 'vibe-coding-project':
        body = body.replace('# Project: Ticket System\n\n## 1. Project Overview', escape((APP/'AGENTS.md').read_text().strip()))
        body = body.replace('2. 使用 SQLite。</code>', '''2. 使用 SQLite。
3. 先写一个失败用例：没有填写处理结果就关闭工单，接口必须拒绝，数据库状态不能变。
4. 实现后运行测试，给出复现步骤。不要改动页面或使用真实工单。</code>''')
        example = fills[slug][0]
        body = body.replace(example, '').replace('<h3>2.2 创建 Python 虚拟环境', example + '\n<h3>2.2 创建 Python 虚拟环境')
        body = re.sub(r'<div class="feishu-file-card">📎 <a>企业工单管理系统.html</a></div>\s*<p>本文暂未被其它文档引用</p>', '', body)
        body = re.sub(r'<pre><code>from datetime import datetime, timezone.*?</code></pre>',
                      lambda _: code((APP/'app.py').read_text()), body, count=1, flags=re.S)
        anchor = '<p>在 static 目录下创建 index.html：</p>'
        body = body.replace(anchor, anchor + '<details><summary>展开完整的 static/index.html</summary>' +
                            code((APP/'static/index.html').read_text()) + '</details>')
        body = body.replace('fastapi\nuvicorn[standard]\npytest\nhttpx', escape((APP/'requirements.txt').read_text().strip()))
        body = body.replace('创建 app.py：', '本地版本使用 SQLite 3.35 及以上版本的 RETURNING 语法。创建 app.py：')
    if slug in fills or slug in ('legacy-systems', 'codex-harness', 'rag-project-retrospective'):
        body = body.replace('<p>本文暂未被其它文档引用</p>', '')
    return finish_examples(slug, body)


def append_rows(body, key, lines):
    tables = [m for m in re.finditer('<table>.*?</table>', body, re.S) if key in m[0]]
    if len(tables) != 1:
        raise ValueError(f'Review table: {key}')
    pos = body.index('</tbody>', tables[0].start())
    return body[:pos] + ''.join(map(row, lines)) + body[pos:]


def finish_examples(slug, body):
    if slug == 'rag-project-retrospective':
        summary = (ROOT / 'content/engineering/rag-project-retrospective.html').read_text()
        result = summary.split('<!-- results -->')[1]
        return re.sub(r'<div class="feishu-table-wrap"><p><strong>平均处理时长</strong>.*?</div>', lambda _: result.strip(), body)
    if slug == 'vector-knowledge-base':
        body = body.replace('文档加载后储存在 pages 变量中', '文档加载后储存在 pdf_pages 变量中')
        body = body.replace('from openai import OpenAI</code>', '''from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI()
response = client.embeddings.create(
    model="text-embedding-3-small",
    input=["要生成 embedding 的输入文本。"],
)</code>''')
        body = body.replace('<pre><code>import requests\nimport json</code></pre>', pseudo('取得有权使用的访问凭据\n向向量服务提交一组测试文本\n检查响应状态，失败时记录错误并停止\nresponse = 解析返回的 JSON'))
        body = body.replace(',"role":"user"}</code></pre>', ',"role":"user"}</code></pre>' + pseudo('response = 调用当前版本的段落编码接口(xunfei_embedding, text)，取出首条向量'))
        body = body.replace('pdf 文档路径</code>', '''pdf 文档路径
loader = PyMuPDFLoader("../../data_base/knowledge_db/pumkin_book/pumpkin_book.pdf")
pdf_pages = loader.load()</code>''')
        body = body.replace('md_page.page_content[0:][:200]}", </code>', 'md_page.page_content[:200]}", sep="\\n")</code>')
        body = body.replace('model="embedding-3",</code>', '''model="embedding-3",
        input=[text],
    )
    return response

response = zhipu_embedding("要生成 embedding 的输入文本。")</code>''')
        body += '<h3>3.4.2 写入后，拿一条问题查回来</h3><p>先挑一页能人工核对的内容。例如上面的《文本概括》，用“怎么把长评论缩成一句话”去查。第一次跑通时，先看返回的是哪一页，别急着让模型写答案。</p>' + pseudo("""片段列表 = splitter.split_documents(texts)
对每个片段：
    键 = (文档标识, 版本, 页码或章节, 起始位置)
    向量 = 用选定的嵌入模型编码(片段正文)
    按键写入或更新(向量, 正文, 来源, 可见范围)
问题向量 = 用同一模型的查询模式编码("怎么把长评论缩成一句话")
命中 = 在当前账号可读的有效版本内检索(问题向量, 前3条)
逐条打印(命中里的文件名、页码、片段开头)""") + '<p>同一批文件再导入一次，片段数不应翻倍。试着删掉一段再发布新版本，旧句子也不该继续被搜到。</p>'
    if slug == 'rag-product-design':
        body = body.replace('from typing import Optional</code>', '''from typing import Optional

class Chunk(BaseModel):
    doc_id: str
    content: str
    version: str
    page: Optional[int] = None</code>''')
        body = body.replace('"doc_id": doc["doc_id"],</code>', '''"doc_id": doc["doc_id"],
                "page": doc.get("page"),
            }
            for doc in documents
        ],
    }</code>''')
        body = body.replace('return {</code>', 'return {"indexed": len(chunks)}</code>')
        body = body.replace('allowed_departments = user.departments</code>', '''allowed_departments = user.departments
    if not allowed_departments:
        return []
    return vector_db.search(query=query, departments=allowed_departments)</code>''')
        body = body.replace('def query_pipeline(question, user):','def query_pipeline(question, user, vector_db, llm, prompt_template):')
        body = body.replace('documents = retrieve(\n        query=query,\n        user=user\n    )','''documents = retrieve_with_acl(query, user, vector_db)
    if not documents:
        return {"answer": "没有找到可用资料", "sources": []}''')
        body = body.replace('documents=ranked_docs\n    )</code>', '''documents=ranked_docs,
        llm=llm,
        prompt_template=prompt_template,
    )
    return answer</code>''')
        body = body.replace('常见检索方式有：</p>', '常见检索方式有关键词检索、向量检索和两路融合检索。</p>')
        body = body.replace('常见接口包括：</p>', '常见接口包括文档上传、索引状态查询、知识检索和回答反馈。</p>')
        body = body.replace('<pre><code>def ', '<p><strong>伪代码</strong></p><pre><code>def ')
        body = body.replace('keyword_results = bm25_index.search(\n        query=query,\n        top_k=top_k\n    )</code>', '''keyword_results = bm25_index.search(
        query=query,
        top_k=top_k
    )
    return fuse_by_rank(vector_results, keyword_results)[:top_k]</code>''')
    if slug == 'rag-eight-architectures':
        body = body.replace('all-MiniLM-L6-v2",</code>', 'all-MiniLM-L6-v2",\n        )</code>')
        body = body.replace('返回JSON格式：</code>', '''返回JSON格式：
            输出实体列表和关系三元组，每条关系附原文证据。文本：{text}"""
        )
        return (prompt | self.llm).invoke({"text": text})</code>''')
        body = body.replace('LanceDB.from_documents(</code>', '''LanceDB.from_documents(
            docs, self.embeddings, connection=self.db
        )</code>''')
        steps = {
            1:'切分文档并保留出处 → 建立向量索引 → 召回与问题最接近的片段 → 根据片段回答并列出出处',
            2:'分别计算不同表示下的查询向量 → 各自在对应索引中检索 → 按片段编号合并排名 → 对比单路召回',
            4:'列出当前缺少的事实 → 选择允许使用的工具 → 记录返回的证据 → 证据够用就回答，达到调用上限就报告缺口',
            5:'抽取实体和关系 → 核对原句 → 从问题中的实体出发查相邻关系 → 沿关系回到原文再回答',
            6:'判断是否需要查资料 → 检索并生成草稿 → 逐句核对引用 → 对缺证据的句子补查或删去',
            7:'简单问题直接检索；多跳问题先找中间实体，再用它补查。没有新增证据或达到最大跳数就停止。',
            8:'先召回候选段落 → 将问题与各段落成对打分 → 保留靠前且不重复的证据 → 生成带出处的答复'}
        sections = body.split('<h2 id="section-')
        for i, text in steps.items():
            if i == 1:
                sections[i] = sections[i].replace('<pre><code>', '<p>以下示例保留各方案的关键代码片段。对照伪代码看，重点是每次检索之后还要做什么。</p><pre><code>', 1)
            sections[i] += pseudo(text.replace(' → ', '\n')) + '\n'
        body = '<h2 id="section-'.join(sections)
    return body
