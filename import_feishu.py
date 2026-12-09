"""Import the published Feishu sources without rewriting their article text."""
from base64 import b64decode
from hashlib import sha256
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path, PurePosixPath
import re
from urllib.parse import unquote, urlsplit
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
ORIGINAL = CONTENT / "original"
ASSETS = ROOT / "site/assets/original"
TAGS = set("p h2 h3 h4 h5 h6 strong b em i u s del mark span sub sup blockquote "
           "ol ul li hr br pre code table caption colgroup col thead tbody tfoot tr th td "
           "div figure figcaption a img input".split())
VOID = {"hr", "br", "col", "img", "input"}
SKIP = {"script", "style", "template", "iframe", "object", "svg"}
PNG = b"\x89PNG\r\n\x1a\n"
IMAGE_PLACEHOLDER = "飞书文档 - 图片"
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


class Article(HTMLParser):
    def __init__(self, slug, read_asset):
        super().__init__()
        self.slug = slug
        self.read_asset = read_asset
        self.in_body = False
        self.skip = None
        self.heading = None
        self.heading_text = []
        self.title_tag = False
        self.title_text = []
        self.title = ""
        self.sections = []
        self.parts = []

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
        if tag == "h1" or tag == "h2":
            self.heading = tag
            self.heading_text = []
        if tag not in TAGS or self.heading == "h1":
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
            if link.scheme in {"https", "http"} and link.netloc:
                safe = {"href": href, "rel": "noopener noreferrer"}
        if tag == "input":
            if data.get("type") != "checkbox":
                return
            safe = {"type": "checkbox", "disabled": "", "aria-label": "原文检查项"}
            if "checked" in data:
                safe["checked"] = ""
        if tag == "div" and data.get("class") in {"feishu-table-wrap", "image-row"}:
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
        if self.heading == tag:
            title = "".join(self.heading_text).strip()
            self.heading = None
            if tag == "h1":
                self.title = title
                return
            self.sections.append({"id": f"section-{len(self.sections) + 1}", "title": title})
        if tag in TAGS - VOID and self.heading != "h1":
            self.parts.append(f"</{tag}>")

    def handle_data(self, data):
        if self.title_tag:
            self.title_text.append(data)
        if not self.in_body or self.skip:
            return
        if self.slug == "discovery" and data.strip() == IMAGE_PLACEHOLDER:
            return
        if self.heading:
            self.heading_text.append(data)
        if self.heading != "h1":
            self.parts.append(escape(data, quote=False))

    def image(self, attrs):
        src = attrs["src"]
        bitmap = b64decode(src.removeprefix("data:image/png;base64,"), validate=True) if src.startswith(
            "data:image/png;base64,") else self.read_asset(src)
        if not bitmap.startswith(PNG) or len(bitmap) < 24:
            raise ValueError(f"Unsupported image in {self.slug}; review the original before publishing")
        digest = sha256(bitmap).hexdigest()[:16]
        dest = ASSETS / f"{self.slug}-{digest}.png"
        dest.write_bytes(bitmap)
        url = "/assets/original/" + dest.name
        alt = attrs.get("alt", "")
        if self.slug == "discovery" and alt.strip() == IMAGE_PLACEHOLDER:
            alt = ""
        width = int.from_bytes(bitmap[16:20], "big")
        height = int.from_bytes(bitmap[20:24], "big")
        image = attributes({"src": url, "alt": alt, "width": width, "height": height, "loading": "lazy"})
        label = escape(f"查看原图：{alt}" if alt else "查看原图", quote=True)
        return f'<a class="original-image" href="{url}" aria-label="{label}"><img{image}></a>'

    @property
    def display_title(self):
        return self.title or "".join(self.title_text).removesuffix(" - 飞书云文档").strip()


def resolve_asset(document, ref):
    path = PurePosixPath(unquote(ref))
    if urlsplit(ref).scheme or path.is_absolute() or ".." in path.parts:
        raise ValueError("Only article-local image paths are supported")
    return document.parent / path


def parse_article(file, slug):
    if file.suffix.lower() == ".zip":
        with ZipFile(file) as archive:
            documents = [PurePosixPath(name) for name in archive.namelist()
                         if name.endswith(".html") and not PurePosixPath(name).name.startswith("._")]
            if len(documents) != 1:
                raise ValueError(f"Expected exactly one HTML document in {file.name}")
            document = documents[0]
            article = Article(slug, lambda ref: archive.read(str(resolve_asset(document, ref))))
            article.feed(archive.read(str(document)).decode("utf-8"))
    else:
        article = Article(slug, lambda ref: resolve_asset(file, ref).read_bytes())
        article.feed(file.read_text(encoding="utf-8"))
    article.close()
    if not article.display_title or not article.sections:
        raise ValueError(f"Missing article title or section in {file.name}")
    return article


def main():
    sources = json.loads((CONTENT / "sources.json").read_text(encoding="utf-8"))
    source_root = ROOT.parent / "fde-source"
    ORIGINAL.mkdir(exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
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
        (ORIGINAL / f"{slug}.html").write_text("".join(article.parts).strip() + "\n", encoding="utf-8")
        metadata[slug] = {"title": article.display_title, "sections": article.sections}
        print(f"{slug}: {len(article.sections)} sections")
    (ORIGINAL / "index.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
