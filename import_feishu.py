"""Import published Feishu articles with the site’s editorial conventions."""
from base64 import b64decode
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

from note_supplements import supplement, package_demo
from article_editorial import edit_article_text

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
ORIGINAL = CONTENT / "original"
ASSETS = ROOT / "site/assets/original"
TAGS = set("p h2 h3 h4 h5 h6 strong b em i u s del mark span sub sup blockquote "
           "ol ul li hr br pre code table caption colgroup col thead tbody tfoot tr th td "
           "div aside figure figcaption a img input".split())
VOID = {"hr", "br", "col", "img", "input"}
SKIP = {"script", "style", "template", "iframe", "object", "svg"}
PNG = b"\x89PNG\r\n\x1a\n"
IMAGE_PLACEHOLDER = "飞书文档 - 图片"
HEADING_TAGS = {f"h{n}" for n in range(1, 7)}
PRIVATE_ATTACHMENT_HOST = "internal-api-drive-stream.feishu.cn"
PRIVATE_ATTACHMENT_URL = re.compile(
    r"https?://" + re.escape(PRIVATE_ATTACHMENT_HOST) + r"/[^\s<>]+", re.IGNORECASE
)
# Keep the old deep links working where their subjects map to original sections.
ALIASES = {
    "agent-platform": {1: ("constraints",), 2: ("compute",), 3: ("credentials",),
                       4: ("tasks",), 5: ("workspace",), 7: ("checks",)},
    "discovery": {2: ("evidence", "three-days"), 3: ("follow-ups",), 5: ("outputs",)},
    "business-mapping": {1: ("as-is",), 2: ("structured",), 3: ("mvp",), 4: ("outputs",)},
    "requirements-delivery": {1: ("acceptance", "exceptions"), 2: ("prd",), 3: ("change",)},
    "model-selection": {1: ("mechanism",), 2: ("evaluation",), 3: ("slice",), 4: ("decision",)},
    "legacy-systems": {2: ("discovery",), 3: ("maps",), 6: ("integration",), 7: ("risk",)},
    "client-communication": {2: ("audience",), 3: ("interview",), 4: ("expectations",),
                             7: ("handoff",), 9: ("incidents",)},
}


def attributes(values):
    return "".join(f' {key}="{escape(str(value), quote=True)}"' for key, value in values.items())


class Outline(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_body = False
        self.levels = []

    def handle_starttag(self, tag, attrs):
        if tag == "body":
            self.in_body = True
        if self.in_body and tag in HEADING_TAGS:
            self.levels.append(int(tag[1]))

    def handle_endtag(self, tag):
        if tag == "body":
            self.in_body = False

    @property
    def first_section_level(self):
        levels = self.levels.copy()
        if 1 in levels:
            levels.remove(1)  # The first H1 is shown in the page header.
        return min(levels, default=2)


def image_details(bitmap):
    if bitmap.startswith(PNG) and len(bitmap) >= 24:
        return "png", int.from_bytes(bitmap[16:20], "big"), int.from_bytes(bitmap[20:24], "big")
    if bitmap.startswith(b"\xff\xd8"):
        # JPEG dimensions appear in a Start of Frame segment before the scan.
        frames = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
        offset = 2
        while offset + 4 <= len(bitmap) and bitmap[offset] == 0xff:
            marker = bitmap[offset + 1]
            if marker == 0xff:
                offset += 1
                continue
            if marker in {0xD9, 0xDA}:
                break
            size = int.from_bytes(bitmap[offset + 2:offset + 4], "big")
            if size < 2 or offset + 2 + size > len(bitmap):
                break
            if marker in frames and size >= 8:
                height = int.from_bytes(bitmap[offset + 5:offset + 7], "big")
                width = int.from_bytes(bitmap[offset + 7:offset + 9], "big")
                return "jpg", width, height
            offset += 2 + size
    raise ValueError("Expected a PNG or JPEG with dimensions")


class Article(HTMLParser):
    def __init__(self, slug, read_asset, section_level):
        super().__init__()
        self.slug = slug
        self.read_asset = read_asset
        self.section_level = section_level
        self.document_title = False
        self.code_depth = 0
        self.in_body = False
        self.skip = None
        self.heading = None
        self.heading_text = []
        self.title_tag = False
        self.title_text = []
        self.title = ""
        self.sections = []
        self.parts = []

    def display_tag(self, tag):
        if tag in HEADING_TAGS:
            return f"h{min(6, max(2, int(tag[1]) + 2 - self.section_level))}"
        return tag

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if tag == "title":
            self.title_tag = True
        if tag == "body":
            self.in_body = True
        if not self.in_body or self.skip:
            return
        if tag in SKIP:
            self.skip = tag
            return
        if tag in {"pre", "code"}:
            self.code_depth += 1
        source_tag = tag
        tag = self.display_tag(tag)
        if source_tag == "h1" and not self.title:
            self.document_title = True
        if self.document_title or tag == "h2":
            if source_tag in HEADING_TAGS:
                self.heading = source_tag
                self.heading_text = []
        if tag not in TAGS or self.document_title:
            return
        safe = {}
        if tag == "h2":
            index = len(self.sections) + 1
            safe["id"] = f"section-{index}"
            aliases = ALIASES.get(self.slug, {}).get(index, ())
            self.parts.extend(f'<span id="{alias}" class="section-anchor"></span>' for alias in aliases)
        if tag == "img":
            self.parts.append(self.image(data))
            return
        if tag == "a":
            href = data.get("href", "")
            link = urlsplit(href)
            if link.scheme in {"https", "http"} and link.hostname and link.hostname != PRIVATE_ATTACHMENT_HOST:
                safe = {"href": href, "rel": "noopener noreferrer"}
        if tag == "input":
            if data.get("type") != "checkbox":
                return
            safe = {"type": "checkbox", "disabled": "", "aria-label": "原文检查项"}
            if "checked" in data:
                safe["checked"] = ""
        if tag in {"div", "figure"} and data.get("class") in {
            "feishu-table-wrap", "image-row", "feishu-visual-block", "feishu-file-card", "feishu-unsupported-block",
        }:
            safe["class"] = data["class"]
        if tag == "col" and re.fullmatch(r"width:\s*\d+(?:\.\d+)?%", data.get("style", "")):
            safe["style"] = data["style"]
        if tag in {"td", "th"}:
            safe.update({k: v for k, v in data.items() if k in {"colspan", "rowspan"} and v.isdecimal()})
        self.parts.append(f"<{tag}{attributes(safe)}>")

    def handle_endtag(self, tag):
        if tag == "title":
            self.title_tag = False
        if tag == "body":
            self.in_body = False
        if self.skip == tag:
            self.skip = None
            return
        if not self.in_body or self.skip:
            return
        if tag in {"pre", "code"}:
            self.code_depth -= 1
        if self.heading == tag:
            title = "".join(self.heading_text).strip()
            self.heading = None
            if self.document_title:
                self.title = title
                self.document_title = False
                return
            self.sections.append({"id": f"section-{len(self.sections) + 1}", "title": title})
        tag = self.display_tag(tag)
        if tag in TAGS - VOID and not self.document_title:
            self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        if self.title_tag:
            self.title_text.append(edit_article_text(data))
        if not self.in_body or self.skip:
            return
        data = PRIVATE_ATTACHMENT_URL.sub("附件需原访问权限", data)
        if not self.code_depth:
            data = edit_article_text(data)
        if data.strip() == IMAGE_PLACEHOLDER:
            return
        if self.heading:
            self.heading_text.append(data)
        if not self.document_title:
            self.parts.append(escape(data, quote=False))

    def image(self, attrs):
        src = attrs["src"]
        if re.match(r"^data:image/(?:png|jpeg);base64,", src):
            bitmap = b64decode(src.split(",", 1)[1], validate=True)
        else:
            bitmap = self.read_asset(src)
        extension, width, height = image_details(bitmap)
        if not width or not height:
            raise ValueError(f"Invalid image dimensions in {self.slug}")
        digest = sha256(bitmap).hexdigest()[:16]
        # These exports contain a clipped top edge or the same blank sheet preview.
        if attrs.get("alt") == "Sheet" and (height == 25 or digest == "8617e027d9070bad"):
            print(f"{self.slug}: incomplete sheet preview {digest}")
            return '<span class="source-gap">表格预览缺失，待补充。</span>'
        dest = ASSETS / f"{self.slug}-{digest}.{extension}"
        dest.write_bytes(bitmap)
        url = "/assets/original/" + dest.name
        alt = edit_article_text(attrs.get("alt", ""))
        if not alt.strip() or alt.strip() in {IMAGE_PLACEHOLDER, "Sheet"} or re.fullmatch(r"image\.\w+", alt, re.I):
            alt = (self.sections[-1]["title"] if self.sections else self.display_title) + " · 配图"
        image = attributes({"src": url, "alt": alt, "width": width, "height": height, "loading": "lazy"})
        label = escape(f"查看原图：{alt}" if alt else "查看原图", quote=True)
        return f'<a class="original-image" href="{url}" aria-label="{label}"><img{image}></a>'

    @property
    def display_title(self):
        title = self.title or "".join(self.title_text).removesuffix(" - 飞书云文档").strip()
        return re.sub(r"^\s*[0-9]\ufe0f?\u20e3\s*", "", title)


def resolve_asset(document, ref):
    path = PurePosixPath(unquote(ref))
    if urlsplit(ref).scheme or path.is_absolute() or ".." in path.parts:
        raise ValueError("Only article-local image paths are supported")
    return document.parent / path


def render_article(html, slug, read_asset):
    outline = Outline()
    outline.feed(html)
    outline.close()
    article = Article(slug, read_asset, outline.first_section_level)
    article.feed(html)
    article.close()
    return article


def parse_article(file, slug):
    if file.suffix.lower() == ".zip":
        with ZipFile(file) as archive:
            documents = [PurePosixPath(name) for name in archive.namelist()
                         if name.endswith(".html") and not PurePosixPath(name).name.startswith("._")]
            if len(documents) != 1:
                raise ValueError(f"Expected exactly one HTML document in {file.name}")
            document = documents[0]
            article = render_article(archive.read(str(document)).decode("utf-8-sig"), slug,
                                     lambda ref: archive.read(str(resolve_asset(document, ref))))
    else:
        article = render_article(file.read_text(encoding="utf-8-sig"), slug,
                                 lambda ref: resolve_asset(file, ref).read_bytes())
    if not article.display_title or not article.sections:
        raise ValueError(f"Missing article title or section in {file.name}")
    return article


def clean_export(article, slug):
    body = "".join(article.parts).strip()

    def code_block(match):
        code = match[1]
        code = re.sub(r"^代码块\u200b(?:Plain Text|JavaScript|Markdown|Python|JSON|XML)", "", code)
        code = code.replace("\u200b", "\n").replace("\xa0", " ").replace("&lt;br/&gt;", "\n")
        if not code.strip():
            print(f"{slug}: empty code block in export")
            return '<p class="source-gap">此处示例待补充。</p>'
        return "<pre><code>" + code.strip("\n") + "</code></pre>"

    body = re.sub(r"<pre>(?:<code>)?(.*?)(?:</code>)?</pre>", code_block, body, flags=re.S)
    body = re.sub(r'(<p class="source-gap">此处示例待补充。</p>\s*)+',
                  '<p class="source-gap">此处示例待补充。</p>\n', body)
    body = body.replace("\u200b", "")
    body = re.sub(r"<p>\s*</p>", "", body)
    body = re.sub(r"<li>\s*•\s*", "<li>", body)
    body = re.sub(r"<ol><li>(\d+)\.", r'<ol start="\1"><li>', body)
    body = body.replace("评论区留一个等级。下一篇《从一页产品说明到企业级 Agent，完整复盘》，我会把这条能够复用到其他行业的完整路径重新串起来。", "")
    body = re.sub(r'<div class="feishu-unsupported-block"><strong>Iframe</strong><p>企业工单管理系统.html</p>.*?</div>',
                  '<p class="source-gap">工单系统的操作示例见下方代码。独立 HTML 附件暂未提供。</p>', body, flags=re.S)

    def table(match):
        cleaned, removed = re.subn(r"<tr>(?:<td>\s*</td>)+</tr>", "", match[0])
        if removed:
            print(f"{slug}: {removed} empty table rows in export")
        if removed and "<td" not in cleaned:
            if slug == "rag-project-retrospective":
                return ("<p><strong>平均处理时长</strong>　基线 11 分钟，三个月后 6.1 分钟，"
                        "一期目标为 6 分钟以内。</p>")
            raise ValueError(f"Empty table in {slug}")
        return cleaned

    body = re.sub(r"<table>.*?</table>", table, body, flags=re.S)
    body = re.sub(r'(?<!<div class="feishu-table-wrap">)(<table>.*?</table>)',
                  r'<div class="feishu-table-wrap">\1</div>', body, flags=re.S)
    body = supplement(slug, body)
    return "\n".join(line.rstrip() for line in body.strip().splitlines())


def main():
    sources = json.loads((CONTENT / "sources.json").read_text(encoding="utf-8"))
    source_root = ROOT.parent / "fde-source"
    ORIGINAL.mkdir(exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    package_demo()
    metadata = {}
    for name, entry in sources.items():
        source = source_root / name
        if sha256(source.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Source changed; review and update manifest before publishing: {name}")
        if not entry.get("original", True):
            continue
        slug = entry["note"]
        if slug in metadata:
            raise ValueError(f"Multiple originals for {slug}")
        article = parse_article(source, slug)
        (ORIGINAL / f"{slug}.html").write_text(clean_export(article, slug) + "\n", encoding="utf-8")
        for section in article.sections:
            section["title"] = section["title"].replace("\u200b", "")
        metadata[slug] = {"title": article.display_title.replace("\u200b", ""), "sections": article.sections}
        print(f"{slug}: {len(article.sections)} sections")
    (ORIGINAL / "index.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
