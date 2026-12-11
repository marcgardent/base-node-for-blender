"""The reference pages of the site: the language, the targets, the nodes of Blender, the stdlib, the idioms.

    base-node docs [--core <checkout of the core>] [--root .] [--out site/reference]

Everything is read from the checkouts: the language's `spec/*.md` from the core's, and from this
library's (`root`) its own `spec/*.md` (the targets, the idioms), `targets/*.json` for the targets (and
`targets/blender/` for the versions and the variants of `blender`), `targets/backends/blender-<x.y>.json`
for the nodes of each kind of tree and `targets/backends/blender-<x.y>/<module>.json` where each stdlib
graph builds (written in Blender by `addon/tests/export_backend.py`), and `stdlib/*.bn` with their heads
for the modules. No dependency, no Blender: the Pages workflow runs it.
"""

from __future__ import annotations

import dataclasses
import html
import importlib.util
import json
import posixpath
import re
from pathlib import Path

from base_node.ast import flatten
from base_node.lexer import tokenize, width
from base_node.names import key
from base_node.parser import parse
from .manifest import manifest as stdlib_manifest
from .targets import ALIASES, BLENDER, NOT_JSON, Blender, Target, catalog

# The repositories on GitHub: this library's, and the core's, whose checkout is `core`
REPO = "https://github.com/marcgardent/base-node-for-blender"
CORE_REPO = "https://github.com/marcgardent/base-node-language"
KINDS = ("geometry", "shader", "compositor")

# The spec's pages, by the name of their source: the language's (the core's spec/), then Blender's
# (this library's spec/)
PAGES = {"reference.md": "language.html", "versioning.md": "versioning.html", "blender.md": "blender.html",
         "idioms.md": "idioms.html", "targets.md": "targets.html"}

def chip(text):
    """`text` as code, nothing when it is empty."""
    return f"<code>{esc(text)}</code>" if text else ""


def esc(s):
    return html.escape(str(s), quote=True)


# ---- .bn code ----

def highlight(code):
    """HTML of .bn code with its keywords, types, calls, strings, numbers and comments marked."""
    starts = [0]
    for line in code.split("\n"):
        starts.append(starts[-1] + len(line) + 1)
    tokens = [t for t in tokenize(code, strict=False) if t.kind != "EOF"]
    out, pos = [], 0
    for i, t in enumerate(tokens):
        at = starts[t.line - 1] + t.col - 1
        if at < pos:
            continue
        out.append(esc(code[pos:at]))
        end = at + width(t)
        text = code[at:end]
        nxt = tokens[i + 1].text if i + 1 < len(tokens) else ""
        cls = {"KEYWORD": "kw", "NUMBER": "num", "STRING": "str", "OPEN_STRING": "str", "COMMENT": "cmt",
               "COLOR": "num"}.get(t.kind)
        if t.kind == "IDENT":
            cls = "fn" if nxt in ("(", "[") else "ty" if t.text[:1].isupper() else None
        out.append(f'<span class="{cls}">{esc(text)}</span>' if cls else esc(text))
        pos = end
    out.append(esc(code[pos:]))
    return "".join(out)


def bn_view(code):
    """A `<bn-view>` of a whole .bn text: its code beside its nodes, to copy or download for Blender."""
    lines = code.strip("\n").count("\n") + 1
    height = min(max(300, 24 * lines + 160), 560)
    code = code.replace("</script", "<\\/script")
    return f'<bn-view height="{height}"><script type="text/bn">\n{code}\n</script></bn-view>'


def code_block(code, lang="bn", wrap=False):
    body = highlight(code) if lang == "bn" else esc(code)
    cls = ' class="sig"' if wrap else ""
    return f"<pre{cls}><code>{body}</code></pre>"



# ---- Markdown, the part of it the spec uses ----

def slug(text):
    """The anchor GitHub gives a heading: `3.0 Shader and Compositor Graphs` -> `30-shader-and-compositor-graphs`."""
    text = re.sub(r"[`*_]|\[([^\]]*)\]\([^)]*\)", lambda m: m.group(1) or "", text).strip().lower()
    return re.sub(r"\s", "-", re.sub(r"[^\w\s-]", "", text))


def github(path, root, core):
    """The address on GitHub of a file of the core's checkout `core`, else of this library's `root`,
    else None. The core is looked at first: it may be a folder of `root` (its submodule core/)."""
    path = Path(path).resolve()
    for checkout, repo in ((core, CORE_REPO), (root, REPO)):
        try:
            rel = path.relative_to(Path(checkout).resolve()).as_posix()
        except ValueError:
            continue
        return f"{repo}/{'tree' if path.is_dir() else 'blob'}/main/{rel}"
    return None


def spec_dirs(root, core):
    """The folders of the spec pages: this library's, then the core's."""
    return [(Path(root) / "spec").resolve(), (Path(core) / "spec").resolve()]


class Links:
    """Rewrites the links of a Markdown file: a spec page to its page of the reference (`@spec:`, whose
    chapter is known once every page is cut), a file of the repository to GitHub."""

    def __init__(self, root, source, core, page=None):
        self.root, self.source, self.core, self.page = root, source, core, page

    def __call__(self, url):
        path, _, anchor = url.partition("#")
        # A page of the core's spec, linked on GitHub, is a page of the reference too
        name = path.removeprefix(f"{CORE_REPO}/blob/main/spec/")
        if name != path and name in PAGES:
            return f"@spec:{PAGES[name]}#{anchor}"
        if url.startswith("#") and self.page:
            return f"@spec:{self.page}#{anchor}"
        if re.match(r"[a-z]+:|#", url):
            return url
        target = (self.source.parent / path).resolve()
        if target.name in PAGES and target.parent in spec_dirs(self.root, self.core):
            return f"@spec:{PAGES[target.name]}#{anchor}"
        address = github(target, self.root, self.core)
        if address is None:
            return url
        return address + (f"#{anchor}" if anchor else "")


def inline(text, link=lambda u: u):
    """Inline Markdown: code, links, images, bold, italic."""
    parts = re.split(r"(`+)(.+?)\1", text)
    out = []
    for i in range(0, len(parts), 3):
        s = esc(parts[i])
        s = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", lambda m: f'<img class="figure" alt="{m.group(1)}" src="{esc(link(html.unescape(m.group(2))))}">', s)
        s = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{esc(link(html.unescape(m.group(2))))}">{m.group(1)}</a>', s)
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", s)
        out.append(s)
        if i + 2 < len(parts):
            out.append(f"<code>{esc(parts[i + 2])}</code>")
    return "".join(out)


def cells(row):
    """The cells of a table row, a `|` in code aside (`a |> f`)."""
    row = row.strip()
    row = row.removeprefix("|")
    row = row[:-1] if row.endswith("|") and not row.endswith("\\|") else row
    out, cur, tick = [], "", False
    for c in row:
        if c == "`":
            tick = not tick
        if c == "|" and not tick:
            out.append(cur.strip())
            cur = ""
        else:
            cur += c
    out.append(cur.strip())
    return out


LIST = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")


def markdown(text, link=lambda u: u, toc=None, views=False):
    """HTML of Markdown text. `toc` collects (level, id, title) of its headings; with `views`, each .bn
    example is a `<bn-view>`, its nodes beside its code."""
    lines = text.split("\n")
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("```"):
            html, i = _fence(lines, i, views)
        elif m := re.match(r"^(#{1,6})\s+(.*)$", line):
            html, i = _heading(m, link, toc), i + 1
        elif _starts_table(lines, i):
            html, i = _table(lines, i, link)
        elif line.startswith(">"):
            html, i = _quote(lines, i, link)
        elif m := LIST.match(line):
            html, i = _list(lines, i, m, link)
        elif line.lstrip().startswith("<"):
            html, i = line, i + 1
        else:
            html, i = _paragraph(lines, i, link)
        out.append(html)
    return "\n".join(out)


def _starts_block(s):
    return not s.strip() or s.startswith(("#", "```", "|", ">")) or LIST.match(s) is not None


def _fence(lines, i, views):
    """A fenced block of code from line i: (its HTML, the line after it)."""
    lang = lines[i][3:].strip()
    j = i + 1
    while j < len(lines) and not lines[j].startswith("```"):
        j += 1
    code = "\n".join(lines[i + 1:j])
    return (bn_view(code) if views and lang == "bn" else code_block(code, lang)), j + 1


def _heading(m, link, toc):
    level, title = len(m.group(1)), m.group(2).strip()
    ident = slug(title)
    if toc is not None:
        toc.append((level, ident, title))
    anchor = f'<a class="anchor" href="#{ident}">#</a>' if level > 1 else ""
    return f'<h{level} id="{ident}">{inline(title, link)}{anchor}</h{level}>'


def _starts_table(lines, i):
    """A table: a row of cells, then a line of dashes."""
    return lines[i].lstrip().startswith("|") and i + 1 < len(lines) \
        and re.match(r"^\s*\|?[\s:|-]+$", lines[i + 1]) is not None and "-" in lines[i + 1]


def _table(lines, i, link):
    head = cells(lines[i])
    j = i + 2
    rows = []
    while j < len(lines) and lines[j].lstrip().startswith("|"):
        rows.append(cells(lines[j]))
        j += 1
    html = ("<table><thead><tr>" + "".join(f"<th>{inline(c, link)}</th>" for c in head) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{inline(c, link)}</td>" for c in r) + "</tr>" for r in rows)
            + "</tbody></table>")
    return html, j


def _quote(lines, i, link):
    j = i
    while j < len(lines) and lines[j].startswith(">"):
        j += 1
    return "<blockquote>" + markdown("\n".join(l[1:].lstrip() for l in lines[i:j]), link) + "</blockquote>", j


def _list(lines, i, m, link):
    """A list from line i, its items those at its indent and of its kind: (its HTML, the line after it)."""
    indent = len(m.group(1))
    ordered = m.group(2)[0].isdigit()
    items = []
    j = i
    while j < len(lines):
        mm = LIST.match(lines[j])
        if not (mm and len(mm.group(1)) == indent and mm.group(2)[0].isdigit() == ordered):
            break
        body, j = _list_item(lines, j, mm, indent)
        items.append(body)
    tag = "ol" if ordered else "ul"
    return f"<{tag}>" + "".join(_list_item_html(body, link) for body in items) + f"</{tag}>", j


def _list_item(lines, j, mm, indent):
    """The lines of the item that starts at line j: (its lines, the line after it)."""
    content_at = len(lines[j]) - len(mm.group(3))
    body = [mm.group(3)]
    j += 1
    while j < len(lines):
        s = lines[j]
        if not s.strip():
            # A blank line ends the item, unless the item goes on indented
            if j + 1 < len(lines) and len(lines[j + 1]) - len(lines[j + 1].lstrip()) > indent and lines[j + 1].strip():
                body.append("")
                j += 1
                continue
            break
        lead = len(s) - len(s.lstrip())
        if lead <= indent and (LIST.match(s) or _starts_block(s.lstrip())):
            break
        if lead <= indent and not body:
            break
        body.append(s[min(lead, content_at):] if lead > indent else s.strip())
        j += 1
    return body, j


def _list_item_html(body, link):
    """The first lines are the item's text, what follows a block of its own."""
    first = []
    k = 0
    while k < len(body) and body[k].strip() and not _starts_block(body[k]) or (k == 0 and k < len(body)):
        first.append(body[k])
        k += 1
    rest = "\n".join(body[k:])
    return ("<li>" + inline(" ".join(s.strip() for s in first), link)
            + (markdown(rest, link) if rest.strip() else "") + "</li>")


def _paragraph(lines, i, link):
    j = i
    para = []
    while j < len(lines) and (j == i or not _starts_block(lines[j])):
        para.append(lines[j].strip())
        j += 1
    return "<p>" + inline(" ".join(para), link) + "</p>", j


# ---- Pages ----
#
# One object, one page, one address: each graph of the stdlib, each node of Blender, each chapter of the
# spec, each idiom. The modules, the kinds of tree and the spec's documents are hubs that list them.
# A page's links are written `@/<path under the site>` (a folder ends with `/`) and `@spec:<page>#<id>`
# while it is built, then made relative to the page once every page is known.

@dataclasses.dataclass
class Page:
    path: str  # under the site: reference/stdlib/math/fbm/index.html
    title: str  # its <title>
    h1: str  # HTML
    body: str
    description: str = ""
    lead: str = ""  # HTML, under the h1
    crumbs: tuple = ()  # (label, @/ link) of the pages above it
    aside: str = ""
    image: str = ""  # path under the site of its picture, for Open Graph
    hero: str = ""  # HTML beside the h1
    index: bool = True  # in reference/sitemap.xml, and for search engines (else noindex, follow)
    redirect: str = ""  # an old address: the page it moved to


def url_of(path):
    """The address under the site of the page at `path`: a folder's index.html is the folder."""
    return path[: -len("index.html")] if path.endswith("index.html") else path


def relative(target, page_path):
    """The link from the page at `page_path` to `target`, a path under the site (a folder ends with /)."""
    to, _, anchor = target.partition("#")
    tail = f"#{anchor}" if anchor else ""
    if to == url_of(page_path) and tail:
        return tail
    here = posixpath.dirname(page_path) or "."
    rel = posixpath.relpath(to or ".", here)
    if (to == "" or to.endswith("/")) and not rel.endswith("/"):
        rel += "/"
    return rel + tail


def plain(html_text, limit=160):
    """The text of HTML, on one line, cut at a word under `limit` characters."""
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", html_text))).strip()
    if len(text) <= limit:
        return text
    return text[: text.rfind(" ", 0, limit - 1)].rstrip(",;:") + "…"


def site_url(root):
    """The address of the site, from site/site.toml (one line: no TOML reader needed)."""
    text = (Path(root) / "site" / "site.toml").read_text(encoding="utf-8")
    return re.search(r'^url\s*=\s*"([^"]+)"', text, re.M).group(1)


NAV = (("@/start/", "Install"), ("@/tutorials/", "Tutorials"), ("@/reference/", "Reference"),
       ("@/developers.html", "Developers"), ("@/state-of-the-art-autumn-2026.html", "Compare"))

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600'
         '&amp;family=JetBrains+Mono:wght@400;500&amp;family=Space+Grotesk:wght@500;600;700&amp;display=swap">')

# The copy buttons: <button data-copy="text">
COPY_SCRIPT = """<script>
document.addEventListener("click", function (e) {
  var b = e.target.closest("button[data-copy]");
  if (!b) return;
  navigator.clipboard.writeText(b.getAttribute("data-copy")).then(function () {
    var t = b.textContent; b.textContent = "Copied"; setTimeout(function () { b.textContent = t; }, 1200);
  });
});
</script>"""


def copy_line(text):
    return f'<div class="copy"><code>{esc(text)}</code><button type="button" data-copy="{esc(text)}">Copy</button></div>'


def json_ld(p, site):
    url = site + url_of(p.path)
    article = {"@context": "https://schema.org", "@type": "TechArticle", "headline": plain(p.h1, 110),
               "description": p.description, "url": url, "inLanguage": "en",
               "isPartOf": {"@type": "WebSite", "name": "Base Node for Blender", "url": site}}
    if p.image:
        article["image"] = site + p.image
    items = [{"@type": "ListItem", "position": i + 1, "name": label, "item": site + link.removeprefix("@/")}
             for i, (label, link) in enumerate(p.crumbs)]
    items.append({"@type": "ListItem", "position": len(items) + 1, "name": plain(p.h1, 110), "item": url})
    crumbs = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}
    data = json.dumps([article, crumbs], ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{data}\n</script>'


def render(p, site, version, section):
    """The HTML of a page, its links still logical."""
    url = site + url_of(p.path)
    here = ' aria-current="page"'
    nav = "".join(f'<a href="{h}"{here if label == section else ""}>{label}</a>' for h, label in NAV)
    crumbs = ""
    if p.crumbs:
        crumbs = '<nav class="crumbs" aria-label="Breadcrumb">' + "".join(
            f'<span><a href="{link}">{esc(label)}</a></span>' if i else f'<a href="{link}">{esc(label)}</a>'
            for i, (label, link) in enumerate(p.crumbs)) + "</nav>"
    title_block = f"<h1>{p.h1}</h1>" + (f'<p class="lead">{p.lead}</p>' if p.lead else "")
    if p.hero:
        title_block = f'<div class="hero"><div>{title_block}</div>{p.hero}</div>'
    image = f'\n<meta property="og:image" content="{esc(site + p.image)}">' if p.image else ""
    body = p.body
    scripts = (VIEW_SCRIPT if "<bn-view" in body else "") + ("\n" + COPY_SCRIPT if "data-copy" in body + p.hero else "")
    aside = f"<aside>{p.aside}</aside>" if p.aside else ""
    robots = "" if p.index else '\n<meta name="robots" content="noindex, follow">'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(p.title)}</title>
<meta name="description" content="{esc(p.description)}">
<link rel="canonical" href="{esc(url)}">{robots}
<meta property="og:type" content="article">
<meta property="og:site_name" content="Base Node for Blender">
<meta property="og:title" content="{esc(p.title)}">
<meta property="og:description" content="{esc(p.description)}">
<meta property="og:url" content="{esc(url)}">{image}
<meta name="twitter:card" content="{'summary' if p.image else 'summary_large_image'}">
{FONTS}
<link rel="stylesheet" href="@/site.css">
{json_ld(p, site)}{scripts}
</head>
<body>
<header class="top"><div class="in"><a class="logo" href="@/"><i></i>Base Node</a>
<nav>{nav}<a href="{REPO}">GitHub</a></nav><a class="cta" href="@/start/">Get the library</a></div></header>
<div class="shell{'' if aside else ' wide'}">
{aside}<main>
{crumbs}
{title_block}
{body}
</main>
</div>
<footer class="site"><div class="in"><nav><a href="@/">Home</a><a href="@/tutorials/">Tutorials</a><a href="@/reference/">Reference</a>
<a href="@/reference/stdlib/">Standard library</a><a href="@/reference/nodes/geometry/">Nodes</a><a href="@/developers.html">Developers</a>
<a href="@/state-of-the-art-autumn-2026.html">Compare</a><a href="{REPO}">GitHub</a></nav><span>Generated from the repository by <code>base-node docs</code> · v{esc(version)} · MIT OR Apache-2.0 · Hosted and sponsored by <a href="https://ludopant.com/">Ludopant Creative Studio</a></span><a class="studio" href="https://ludopant.com/" title="Ludopant Creative Studio" style="display:block;width:max-content;line-height:0;margin-top:12px"><img src="https://ludopant.com/logo/ludopant-white.svg" alt="Ludopant Creative Studio" width="62" height="64" style="height:64px;width:auto"></a></div></footer>
</body>
</html>
"""


def redirect_page(p, site, moves):
    """An old address, kept so links to it land: it sends to the page it moved to, by anchor when it
    held several objects (`moves`, {anchor: @/ link})."""
    to = relative(p.redirect.removeprefix("@/"), p.path)
    table = json.dumps({k: relative(v.removeprefix("@/"), p.path) for k, v in moves.items()}, ensure_ascii=False)
    table = table.replace("</", "<\\/")  # no </script> inside the script
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{esc(p.title)}</title>
<meta name="robots" content="noindex">
<link rel="canonical" href="{esc(site + p.redirect.removeprefix('@/'))}">
<noscript><meta http-equiv="refresh" content="0; url={esc(to)}"></noscript>
<script>
var moves = {table};
location.replace(moves[decodeURIComponent(location.hash.slice(1))] || {json.dumps(to)});
</script>
</head>
<body><p>This page moved: <a href="{esc(to)}">{esc(p.h1)}</a>.</p></body>
</html>
"""


# The web component of site/view: the code of a .bn beside its node graph
VIEW_SCRIPT = '\n<script type="module" src="@/view/bn-view.js"></script>'


def side(groups, current):
    """An aside: (heading, [(label, @/ link, css class)]) groups, the current page marked."""
    out = []
    for head, links in groups:
        if head:
            out.append(f"<h4>{esc(head)}</h4>")
        for label, link, cls in links:
            mark = ' aria-current="page"' if link == current else ""
            out.append(f'<a{f" class={chr(34)}{cls}{chr(34)}" if cls else ""} href="{link}"{mark}>{label}</a>')
    return "\n".join(out)


def next_links(before, after):
    """The pages before and after this one: (label, @/ link) or None."""
    if not before and not after:
        return ""
    out = ['<nav class="next">']
    if before:
        out.append(f'<a href="{before[1]}"><small>Previous</small>{before[0]}</a>')
    if after:
        out.append(f'<a class="after" href="{after[1]}"><small>Next</small>{after[0]}</a>')
    return "".join(out) + "</nav>"


# ---- The spec, a page by chapter ----

# The spec pages cut into a page by chapter (their `##`), and where each lives
SPLIT = {"reference.md": "language", "blender.md": "blender", "idioms.md": "idioms"}
WHOLE = {"versioning.md": "versioning", "targets.md": "targets"}
SPEC_LABEL = {"language": "Language", "blender": "Blender", "idioms": "Idioms", "versioning": "Versioning", "targets": "Targets"}

# The spec pages whose .bn examples are whole texts, shown with their nodes
VIEWS = {"idioms.md"}


def spec_source(root, name, core):
    return next((d / name for d in spec_dirs(root, core) if (d / name).is_file()), Path(core) / "spec" / name)


def demote(chunk):
    """A chapter's HTML, its `h2` the page's `h1`: each heading one level up."""
    return re.sub(r"<(/?)h([2-6])\b", lambda m: f"<{m.group(1)}h{int(m.group(2)) - 1}", chunk)


def spec_pages(root, name, core, folder):
    """The hub and the chapters of a spec page: [Page], and {anchor: @/ link} of its headings."""
    source = spec_source(root, name, core)
    toc = []
    body = markdown(source.read_text(encoding="utf-8"), Links(root, source, core, PAGES[name]), toc, views=name in VIEWS)
    title = re.sub(r"[`*]", "", next((t for level, _i, t in toc if level == 1), name))
    label = SPEC_LABEL[folder]
    base = f"reference/{folder}/"
    first = body.find("</h1>")
    body = body[first + 5:] if first >= 0 else body
    cuts = [m.start() for m in re.finditer(r"<h2 id=", body)]
    intro, chapters = (body[: cuts[0]], [body[a:b] for a, b in zip(cuts, cuts[1:] + [len(body)])]) if cuts else (body, [])
    anchors = {}
    crumbs = (("Reference", "@/reference/"),)
    found = []
    for chunk in chapters:
        ident = re.match(r'<h2 id="([^"]*)"', chunk).group(1)
        head = re.match(r"<h2[^>]*>(.*?)</h2>", chunk, re.S).group(1)
        head = re.sub(r'<a class="anchor".*?</a>', "", head)
        slug_ = re.sub(r"^\d+-", "", ident) or ident
        link = f"@/{base}{slug_}/"
        found.append((ident, head, link, chunk))
        for a in re.findall(r'id="([^"]+)"', chunk):
            anchors[a] = link if a == ident else f"{link}#{a}"
    toc_links = [(plain(head, 80), link, "") for _i, head, link, _c in found]
    hub_link = f"@/{base}"
    pages = []
    cards = "".join(f'<a class="card" href="{link}"><b>{esc(plain(head, 80))}</b><span>{esc(plain(first_paragraph(chunk), 140))}</span></a>'
                    for _i, head, link, chunk in found)
    hub_body = intro + (f'<h2 id="chapters">Chapters</h2><div class="grid two">{cards}</div>' if found else "")
    lead = ""
    hub_desc = plain(first_paragraph(intro) or title)
    pages.append(Page(path=f"{base}index.html", title=f"{title} | Base Node", h1=esc(title), body=hub_body,
                      description=hub_desc, lead=lead, crumbs=crumbs,
                      aside=side([(label, [(label, hub_link, "")] + [(esc(t), l, "sub") for t, l, _c in toc_links])], hub_link)))
    for i, (ident, head, link, chunk) in enumerate(found):
        inner = demote(chunk)
        inner = re.sub(r"^<h1[^>]*>.*?</h1>", "", inner, flags=re.S)
        before = (esc(plain(found[i - 1][1], 80)), found[i - 1][2]) if i else (esc(title), hub_link)
        after = (esc(plain(found[i + 1][1], 80)), found[i + 1][2]) if i + 1 < len(found) else None
        bare = re.sub(r"^\d+\.\s*", "", head)
        pages.append(Page(path=url_to_path(link), title=f"{plain(bare, 80)} — {title} | Base Node", h1=bare,
                          body=inner + next_links(before, after), description=plain(first_paragraph(chunk) or head),
                          crumbs=crumbs + ((title, hub_link),),
                          aside=side([(label, [(label, hub_link, "")] + [(esc(t), l, "sub") for t, l, _c in toc_links])], link)))
    anchors[""] = hub_link
    return pages, anchors


def first_paragraph(chunk):
    m = re.search(r"<p>(.*?)</p>", chunk, re.S)
    return m.group(1) if m else ""


def url_to_path(link):
    path = link.removeprefix("@/")
    return path + "index.html" if path.endswith("/") or not path else path


def whole_spec_page(root, name, core, folder, extra=""):
    """A spec page kept whole (versioning, targets), with its contents."""
    source = spec_source(root, name, core)
    toc = []
    body = markdown(source.read_text(encoding="utf-8"), Links(root, source, core, PAGES[name]), toc, views=name in VIEWS)
    title = re.sub(r"[`*]", "", next((t for level, _i, t in toc if level == 1), name))
    first = body.find("</h1>")
    body = body[first + 5:] if first >= 0 else body
    body += extra
    toc = toc + [(2, i, t) for i, t in re.findall(r'<h2 id="([^"]+)">(.*?)<a class="anchor"', extra)]
    link = f"@/reference/{folder}/"
    contents = [(esc(plain(inline(t), 80)), f"{link}#{i}", "sub") for level, i, t in toc if level == 2]
    anchors = {a: f"{link}#{a}" for a in re.findall(r'id="([^"]+)"', body)}
    anchors[""] = link
    page = Page(path=f"reference/{folder}/index.html", title=f"{title} | Base Node", h1=esc(title), body=body,
                description=plain(first_paragraph(body) or title), crumbs=(("Reference", "@/reference/"),),
                aside=side([(SPEC_LABEL[folder], [(SPEC_LABEL[folder], link, "")] + contents)], link))
    return page, anchors


# ---- Targets ----

def read_targets(root):
    """{name: Target} of the targets of the repository at `root`, in the order of the page: `blender`
    as every version promised, each of its versions, each variant of both, then the others."""
    folder = root / "targets"
    out = {}
    b = Blender(folder) if (folder / f"{BLENDER}.json").is_file() else None
    if b is not None:
        for variant in [None] + b.variants:
            for version in [None] + b.versions:
                t = b.target(version, variant)
                out[t.name] = t
    for p in sorted(folder.glob("*.json")):
        if p.stem != BLENDER:
            data = json.loads(p.read_text(encoding="utf-8"))
            out[p.stem] = Target(**{f.name: data[f.name] for f in dataclasses.fields(Target)
                                    if f.name in data and f.name not in NOT_JSON}, path=p)
    return out, b


def anchor_of(name):
    """The id of a target on the page: `blender@5.3 gltf` is `blender-5.3-gltf`."""
    return re.sub(r"[^a-z0-9.]+", "-", name)


def targets_extra(root, targets, backend):
    """The targets, each with what it accepts: the part of the page of targets.md the spec does not write."""
    targets, b = targets
    body = ['<h2 id="every-target">Every target<a class="anchor" href="#every-target">#</a></h2>']
    for name, t in targets.items():
        rows = [("Kinds of graph", _codes(t.kinds))]
        if t.members:
            rows += _version_rows(name, t, b)
        elif t.trees:
            rows += _tree_rows(t, backend)
        else:
            rows += [("Types", _codes(t.types)), ("Zones", _codes(t.zones)), ("Implicit inputs", _codes(t.implicit)),
                     ("Nodes", ", ".join(node_link(n, backend) for n in t.nodes) or "—")]
        rows += [(f"From {_target_link(source)}", _translator_cell(tr, backend)) for source, tr in t.translators.items()]
        if t.bridges:
            rows.append(("Bridges", _codes(t.bridges)))
        note = ' <span class="tag">experimental</span>' if t.experimental else ""
        body.append(f'<h3 id="{anchor_of(name)}">{esc(name)}{note}<a class="anchor" href="#{anchor_of(name)}">#</a></h3>'
                    f'<p>{esc(t.description)}</p><table><tbody>'
                    + "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows) + "</tbody></table>")
    return "\n".join(body)


def _codes(xs):
    return ", ".join(f"<code>{esc(x)}</code>" for x in xs) or "—"


def _target_link(name):
    return f'<a href="#{anchor_of(name)}">{esc(name)}</a>'


def _version_rows(name, t, b):
    """The rows of a target made of versions; Blender's also says its aliases and variants."""
    rows = [("Versions", ", ".join(_target_link(m.name) for m in t.members)
             + ": a text fits when it fits each of them")]
    if name == BLENDER:
        aliases = [f"<code>{BLENDER}@{word}</code> ({'no catalog of it here' if b.alias(word) not in b.versions else _target_link(b.name(b.alias(word)))})"
                   for word in ALIASES]
        rows.append(("Aliases, on a command line", ", ".join(aliases)))
        rows.append(("Variants", ", ".join(_target_link(f"{BLENDER} {v}") for v in b.variants)))
    return rows


def _tree_rows(t, backend):
    """One row for each kind of tree of a target: its types, zones, implicit inputs and nodes."""
    rows = []
    for kind, tree in t.trees.items():
        left = [n for n in t.without if n not in tree["nodes"]]
        nodes = f'every node of a <a href="@/reference/nodes/{kind}/">{kind} tree</a> ({len(tree["nodes"])})'
        if left:
            nodes = (f'every node of a <a href="@/reference/nodes/{kind}/">{kind} tree</a> but {len(left)} '
                     f'({len(tree["nodes"])}):<ul>'
                     + "".join(f"<li>{node_link(n, backend)}: {esc(t.without[n])}</li>" for n in left) + "</ul>")
        rows.append((f"<code>{kind} graph</code>",
                     f'types {_codes(tree["types"])}<br>zones {_codes(tree["zones"])}<br>'
                     f'implicit inputs {_codes(tree["implicit"])}<br>{nodes}'))
    return rows


def _translator_cell(tr, backend):
    """What a translator renames: its kinds, then its nodes."""
    pairs = []
    for src, dst in tr.get("nodes", {}).items():
        dst = dst if isinstance(dst, str) else dst["node"]
        pairs.append(node_link(src, backend) + ("" if dst == src else f" → <code>{esc(dst)}</code>"))
    kinds = ", ".join(f"<code>{esc(k)}</code> → <code>{esc(v)}</code>" for k, v in tr.get("kinds", {}).items())
    return (kinds + "<br>" if kinds else "") + ", ".join(pairs)


def nodes_taken(t, kind):
    """The nodes a target takes in a graph of that kind: of several versions, those each takes."""
    if t.members:
        return set.intersection(*(nodes_taken(m, kind) for m in t.members))
    return set(t.trees.get(kind, {}).get("nodes", [])) if t.trees else set(t.nodes)


def target_links(names):
    return ", ".join(f'<a href="@/reference/targets/#{anchor_of(t)}">{esc(t)}</a>' for t in names) or "—"


def value_text(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return repr(v)
    if isinstance(v, list):
        return "(" + ", ".join(value_text(x) for x in v) + ")"
    if isinstance(v, str):
        return v if re.fullmatch(r"[A-Z0-9_]+", v) else json.dumps(v)
    return str(v)


def node_signature(node):
    ins = [f"{s['key']}: {s['type']}" + (f" = {value_text(s['default'])}" if "default" in s else "") for s in node["inputs"]]
    outs = [f"{s['key']}: {s['type']}" for s in node["outputs"]]
    sets = [f"{p['name']}: {value_text(p['default'])}" for p in node["settings"] if "default" in p]

    def listed(items, open_, close):
        return open_ + (", ".join(items) if len(", ".join(items)) < 70 else "\n  " + ",\n  ".join(items) + "\n") + close

    # Its settings in brackets, what a wire can feed in parentheses
    head = node["name"] + (listed(sets, "[", "]") if sets else "") + listed(ins, "(", ")")
    return head + (" -> (" + ", ".join(outs) + ")" if outs else "")


# ---- Stdlib ----

def module_files(root, module):
    """Its pictures under site/images and its example, as the README shows them."""
    stem = module.replace("_", "-")
    images = sorted((root / "site" / "images").glob(f"{stem}.png")) + \
        sorted((root / "site" / "images").glob(f"{stem}-*.png"))
    examples = sorted((root / "examples").glob(f"{module}_showcase.bn")) + sorted((root / "examples").glob(f"{module}.bn"))
    return images, examples


def module_intro(source):
    """The comment at the head of a module, its `@` lines aside, as paragraphs."""
    lines = []
    for line in source.split("\n"):
        s = line.strip()
        if not s.startswith("//"):
            if s:
                break
            lines.append("")
            continue
        s = s[2:].strip()
        if s.startswith("@") or s.startswith("Base Node Standard Library") or s.startswith("----"):
            continue
        lines.append(s)
    return [p for p in " ".join(x if x else "\n" for x in lines).split("\n") if p.strip()]


def graph_header(source, graph):
    """The text of a graph's declaration, up to its body."""
    lines = source.split("\n")[graph.line - 1:]
    out, depth = [], 0
    for line in lines:
        cut = None
        for i, c in enumerate(line):
            if c in "([":
                depth += 1
            elif c in ")]":
                depth -= 1
            elif c == "{" and depth == 0:
                cut = i
                break
        out.append(line if cut is None else line[:cut].rstrip())
        if cut is not None:
            break
    return "\n".join(out)


def sections(source):
    """{line: title} of the `// ---- Title ----` comments of a module."""
    return {i + 1: m.group(1) for i, line in enumerate(source.split("\n"))
            if (m := re.match(r"^\s*//\s*-{2,}\s*(.+?)\s*-{2,}\s*$", line))}


def range_text(r):
    if not r:
        return ""
    lo, hi = r
    return f"{value_text(_lit(lo)) if lo is not None else ''}..{value_text(_lit(hi)) if hi is not None else ''}"


def _lit(node):
    v = getattr(node, "value", node)
    return v


def default_text(p):
    d = p.default
    if d is None:
        return ""
    if hasattr(d, "name") and hasattr(d, "args"):
        return f"{d.name}()"
    if hasattr(d, "items"):
        return "(" + ", ".join(value_text(_lit(x)) for x in d.items) + ")"
    v = _lit(d)
    if getattr(d, "is_int", False):
        return str(int(v))
    return value_text(v)


# ---- Nodes: a hub by kind of tree, a page by node ----

def node_path(kind, name):
    return f"@/reference/nodes/{kind}/{name}/"


def node_link(name, backend):
    for kind in KINDS:
        if any(n["name"] == name for n in backend["kinds"][kind]):
            return f'<a href="{node_path(kind, esc(name))}"><code>{esc(name)}</code></a>'
    return f"<code>{esc(name)}</code>"


def allowed_targets(kind, backend, targets):
    """{node: [target]} the targets a graph of this kind may promise that take the node: of `blender`,
    every version promised, whole and by variant."""
    allowed = {}
    for name, t in targets[0].items():
        if "@" in name or kind not in t.kinds:
            continue
        listed = nodes_taken(t, kind)
        for n in backend["kinds"][kind]:
            if n["name"] in listed:
                allowed.setdefault(n["name"], []).append(name)
    return allowed


def kinds_switch(current, link=lambda k: f"@/reference/nodes/{k}/"):
    here = ' aria-current="page"'
    return '<div class="switch">' + "".join(f'<a href="{link(k)}"{here if k == current else ""}>{k}</a>' for k in KINDS) + "</div>"


def nodes_hub(kind, backend):
    nodes = backend["kinds"][kind]
    rows = "".join(f'<a href="{node_path(kind, esc(n["name"]))}" data-words="{esc((n["name"] + " " + n["label"] + " " + n["bl_idname"]).lower())}">'
                   f'<b>{esc(n["name"])}</b><span>{esc(n.get("description") or n["label"])}</span></a>' for n in nodes)
    body = (kinds_switch(kind)
            + '<p><input id="filter" type="search" placeholder="Filter by name, label or bl_idname" aria-label="Filter nodes"> '
            f'<span class="muted" id="count"></span></p><div class="list" id="nodes">{rows}</div>' + FILTER_SCRIPT)
    return Page(path=f"reference/nodes/{kind}/index.html", title=f"Every node of a {kind} tree in Blender {backend['blender']} | Base Node",
                h1=f"Nodes of a {kind} tree",
                lead=f"The {len(nodes)} nodes a <code>{kind} graph</code> can write in Blender {esc(backend['blender'])}, by the name the text calls them. "
                     "Each has its page: its signature, its settings, the targets that take it.",
                description=f"The {len(nodes)} {kind} nodes of Blender {backend['blender']} as .bn calls: signature, settings and targets of each.",
                body=body, crumbs=(("Reference", "@/reference/"),), aside=reference_aside(f"@/reference/nodes/{kind}/"))


# Filters a list of links as one types
FILTER_SCRIPT = """<script>
(function () {
  var input = document.getElementById("filter"), count = document.getElementById("count");
  var rows = Array.prototype.slice.call(document.querySelectorAll("[data-words]"));
  function filter() {
    var q = input.value.trim().toLowerCase(), shown = 0;
    rows.forEach(function (r) { var hit = !q || r.getAttribute("data-words").indexOf(q) >= 0; r.hidden = !hit; if (hit) shown++; });
    count.textContent = shown + " / " + rows.length;
  }
  input.addEventListener("input", filter);
  filter();
})();
</script>"""


def node_page(kind, i, backend, allowed):
    nodes = backend["kinds"][kind]
    n = nodes[i]
    name = n["name"]
    description = n.get("description") or ""
    body = [f'<p class="muted">{esc(n["label"])} · <code>{esc(n["bl_idname"])}</code> · a node of a {kind} tree in Blender {esc(backend["blender"])}</p>',
            '<h2 id="signature">Signature</h2>', code_block(node_signature(n), wrap=True)]
    if n["inputs"]:
        body.append('<h2 id="inputs">Inputs</h2><table><thead><tr><th>Input</th><th>Type</th><th>Default</th></tr></thead><tbody>'
                    + "".join(f"<tr><td><code>{esc(s['key'])}</code></td><td><code>{esc(s['type'])}</code></td>"
                              f"<td>{chip(value_text(s['default'])) if 'default' in s else ''}</td></tr>" for s in n["inputs"])
                    + "</tbody></table>")
    if n["outputs"]:
        body.append('<h2 id="outputs">Outputs</h2><table><thead><tr><th>Output</th><th>Type</th></tr></thead><tbody>'
                    + "".join(f"<tr><td><code>{esc(s['key'])}</code></td><td><code>{esc(s['type'])}</code></td></tr>" for s in n["outputs"])
                    + "</tbody></table>")
    if n["settings"]:
        rows = []
        for p in n["settings"]:
            values = ", ".join(f"<code>{esc(i['value'])}</code>" for i in p.get("items", [])) or esc(p["kind"].lower())
            if p.get("datablock"):
                values = f"a {esc(p['datablock'])}, by name"
            rows.append(f"<tr><td><code>{esc(p['name'])}</code></td><td>{values}</td>"
                        f"<td>{esc(value_text(p['default'])) if 'default' in p else ''}</td><td>{esc(p.get('description', ''))}</td></tr>")
        body.append('<h2 id="settings">Settings</h2><p class="muted">In brackets after the name: <code>'
                    f'{esc(name)}[…]()</code>. A setting may show or hide inputs.</p>'
                    "<table><thead><tr><th>Setting</th><th>Values</th><th>Default</th><th></th></tr></thead><tbody>"
                    + "".join(rows) + "</tbody></table>")
    if n.get("data"):
        body.append("<p>Data: " + ", ".join(f"<code>{esc(d['name'])}</code> ({esc(d['kind'].lower())})" for d in n["data"]) + "</p>")
    takes = allowed.get(name, [])
    body.append('<h2 id="targets">Targets that take it</h2><div class="tags">'
                + ("".join(f'<a class="tag" href="@/reference/targets/#{anchor_of(t)}">{esc(t)}</a>' for t in takes) or '<span class="muted">none</span>')
                + "</div>")
    others = [k for k in KINDS if k != kind and any(m["name"] == name for m in backend["kinds"][k])]
    if others:
        body.append('<p>The same node in ' + ", ".join(f'<a href="{node_path(k, esc(name))}">a {k} tree</a>' for k in others) + ".</p>")
    before = (f"<code>{esc(nodes[i - 1]['name'])}</code>", node_path(kind, esc(nodes[i - 1]["name"]))) if i else None
    after = (f"<code>{esc(nodes[i + 1]['name'])}</code>", node_path(kind, esc(nodes[i + 1]["name"]))) if i + 1 < len(nodes) else None
    body.append(next_links(before, after))
    lead = esc(description) if description else ""
    meta = (f"{name}, the {n['label']} node of Blender's {kind} trees, in .bn: " + (description or "its signature, settings and targets."))
    return Page(path=f"reference/nodes/{kind}/{name}/index.html",
                title=f"{name} — {kind} node ({n['label']}) in .bn for Blender | Base Node",
                h1=f"<code>{esc(name)}</code>", lead=lead, description=plain(esc(meta)), body="\n".join(body),
                crumbs=(("Reference", "@/reference/"), ("Nodes", "@/reference/nodes/"), (kind, f"@/reference/nodes/{kind}/")),
                aside=reference_aside(f"@/reference/nodes/{kind}/"),
                # A node's page is little more than Blender's tooltip and its signature, and a node of
                # several kinds of tree has a page in each: kept out of search engines, so the hubs
                # (reference/nodes/<kind>/) stand for them.
                index=False)


def nodes_root(backend):
    cards = "".join(f'<a class="card" href="@/reference/nodes/{k}/"><b>{k}</b><span>{len(backend["kinds"][k])} nodes of a {k} tree</span></a>'
                    for k in KINDS)
    return Page(path="reference/nodes/index.html", title=f"Blender's nodes in .bn, by kind of tree | Base Node", h1="Nodes",
                lead=f"Every node of Blender {esc(backend['blender'])} a graph can call, by kind of tree. One page per node.",
                description=f"Every node of Blender {backend['blender']} as a .bn call, by kind of tree: geometry, shader, compositor.",
                body=f'<div class="grid">{cards}</div>', crumbs=(("Reference", "@/reference/"),), aside=reference_aside("@/reference/nodes/"))


# ---- The aside of the reference ----

# The stdlib's modules, for the aside of every page of the reference (build sets them)
MODULES = []


def reference_aside(current, modules=(), graphs=()):
    """The reference's sections; the stdlib's modules, and the graphs of the current module."""
    modules = modules or MODULES
    links = [("Overview", "@/reference/", ""), ("Language", "@/reference/language/", ""), ("Blender", "@/reference/blender/", ""),
             ("Targets", "@/reference/targets/", ""), ("Versioning", "@/reference/versioning/", ""), ("Idioms", "@/reference/idioms/", "")]
    nodes = [("Every kind", "@/reference/nodes/", "")] + [(k, f"@/reference/nodes/{k}/", "sub") for k in KINDS]
    stdlib = [("Every module", "@/reference/stdlib/", "")]
    for m in modules:
        stdlib.append((m, f"@/reference/stdlib/{m}/", "sub"))
    groups = [("Reference", links), ("Nodes", nodes), ("Standard library", stdlib)]
    if graphs:
        groups.append(graphs)
    return side(groups, current)


# ---- Stdlib: a hub by module, a page by graph ----

def graph_slug(name):
    return key(name).replace("_", "-")


def graph_path(module, name):
    return f"@/reference/stdlib/{module}/{graph_slug(name)}/"


def thumbnails(root):
    """{slug: path under the site} of the stdlib's thumbnails: Blender 5.3's, else 5.2's."""
    out = {}
    assets = root / "site" / "assets"
    for version in sorted((p for p in assets.iterdir() if p.is_dir()) if assets.is_dir() else [], reverse=True):
        folder = version / "base-node-stdlib_thumbnails" / "Nodetree"
        for f in sorted(folder.glob("*.webp")):
            # A Git LFS pointer is no picture: the files are fetched where the site is built
            if f.stat().st_size > 200:
                out.setdefault(f.stem, f.relative_to(root / "site").as_posix())
    return out


def tutorial_pages(root):
    """examples/tutorials/page.py, which knows the tutorials: their page, and the modules they use."""
    path = Path(root) / "examples" / "tutorials" / "page.py"
    spec = importlib.util.spec_from_file_location("tutorial_page", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def tutorial_uses(root, modules_graphs):
    """The tutorials of the site that use the stdlib: {module: [(title, @/ link)]}, and
    {(module, graph): [(title, @/ link)]} of those whose files call the graph."""
    by_module, by_graph = {}, {}
    pages = tutorial_pages(root)
    for folder in sorted(p for p in pages.HERE.glob("*/") if p.is_dir()):
        page_ = pages.page_of(folder)
        if not page_.is_file():
            continue
        text = "\n".join(f.read_text(encoding="utf-8") for f in sorted(folder.glob("*.bn")))
        m = re.search(r"<title>(.*?)</title>", page_.read_text(encoding="utf-8"), re.S)
        title = plain(m.group(1).split(" — ")[0], 90) if m else folder.name
        link = (title, f"@/tutorials/{page_.name}")
        for module in pages.modules_of(folder):
            by_module.setdefault(module, []).append(link)
            for g in modules_graphs.get(module, []):
                called = (rf'(?<![\w."]){re.escape(key(g.name))}\s*\(', rf'"{re.escape(g.name)}"\s*\(')
                if any(re.search(c, text) for c in called):
                    by_graph.setdefault((module, g.name), []).append(link)
    return by_module, by_graph


def module_graphs(root, module, info):
    source = (root / "stdlib" / info["file"]).read_text(encoding="utf-8")
    tree = parse(source, info["file"])
    heads = sections(source)
    marks = sorted(heads)
    parts = []
    for g in tree.graphs:
        title = next((heads[m] for m in reversed(marks) if m < g.line), None)
        if not parts or parts[-1][0] != title:
            parts.append((title, []))
        parts[-1][1].append(g)
    return source, tree, parts


# The three kinds of tree the stdlib's groups go into: the first thing its pages say
TREES = (("geometry", "Geometry Nodes", "meshes, curves, points, instances"),
         ("shader", "Shaders", "materials for EEVEE and Cycles"),
         ("compositor", "Compositor", "images: masks, merges, grades"))


def tree_counts(builds):
    """{kind: how many} of the graphs of `builds` ({graph: {kind: "ok" or why not}}) that build in each kind of tree."""
    return {k: sum(1 for where in builds.values() if where.get(k) == "ok") for k, _l, _w in TREES}


def trees_strip(counts):
    """The three kinds of tree, each with how many groups work there."""
    return '<div class="trees">' + "".join(
        f'<div class="tree {k}{" none" if not counts.get(k) else ""}"><b>{counts.get(k, 0)}</b><span><strong>{label}</strong> {what}</span></div>'
        for k, label, what in TREES) + "</div>"


def build_tags(where, kind):
    tags = []
    for k in KINDS:
        v = where.get(k)
        if v is None:
            continue
        ok = v == "ok"
        tip = "" if ok else f' title="{esc(v)}"'
        tags.append(f'<span class="tag {"ok" if ok else "ko"}"{tip}>{k} {"✓" if ok else "✗"}</span>')
    return '<div class="tags">' + "".join(tags) + "</div>" if tags else ""


def module_hub(root, module, info, backend, core, parts, source, thumbs, modules, tutorials=()):
    images, examples = module_files(root, module)
    builds = backend["stdlib"].get(module, {})
    deps = ", ".join(f'<a href="@/reference/stdlib/{d}/">{d}</a>' for d in info.get("dependencies", [])) or "—"
    count = sum(len(gs) for _t, gs in parts)
    body = [trees_strip(tree_counts(builds)), '<div class="box short"><p class="k">IN SHORT</p>'
            f'<p>{count} graphs. Drag them from the Asset Browser, <b>Base Node › {esc(module)}</b>, '
            f'or write <code>use {esc(module)}</code> at the head of your code.</p>{copy_line(f"use {module}")}</div>']
    for p in module_intro(source):
        body.append(f"<p>{inline(p)}</p>")
    for img in images:
        body.append(f'<img class="figure" alt="{esc(img.stem)}" src="@/images/{img.name}">')
    graphs_aside = []
    for title, graphs in parts:
        if title:
            ident = slug(title)
            body.append(f'<h2 id="{ident}">{esc(title)}<a class="anchor" href="#{ident}">#</a></h2>')
        cards = []
        for g in graphs:
            s = graph_slug(g.name)
            thumb = thumbs.get(s)
            img = f'<img src="@/{thumb}" alt="" loading="lazy" width="64" height="64">' if thumb else ""
            cards.append(f'<a class="card{" thumb" if img else ""}" href="{graph_path(module, g.name)}">{img}<div>'
                         f'<b>{esc(g.name)}</b><br><span>{esc(plain(inline(g.description or ""), 120))}</span></div></a>')
            graphs_aside.append((esc(g.name), graph_path(module, g.name), "sub"))
        body.append(f'<div class="grid two">{"".join(cards)}</div>')
    if tutorials:
        body.append('<h2 id="tutorials">Tutorials that use it</h2><div class="grid two">'
                    + "".join(f'<a class="card" href="{l}"><b>{esc(t)}</b><span>A tutorial whose files <code>use {esc(module)}</code></span></a>' for t, l in tutorials)
                    + "</div>")
    body.append('<h2 id="about">About the module</h2><table><tbody>'
                f'<tr><th>Targets</th><td>{target_links(info.get("targets", []))}</td></tr>'
                f'<tr><th>Version</th><td>{esc(info.get("version", ""))} (edition {esc(info.get("edition", ""))})</td></tr>'
                f"<tr><th>Depends on</th><td>{deps}</td></tr>"
                f'<tr><th>Import</th><td><code>use {esc(module)}</code> or <code>use {esc(module)} (name, …)</code></td></tr>'
                f'<tr><th>Source</th><td><a href="{github(root / "stdlib" / info["file"], root, core)}"><code>stdlib/{info["file"]}</code></a>'
                + "".join(f' · example <a href="{github(e, root, core)}"><code>{e.relative_to(root).as_posix()}</code></a>' for e in examples)
                + "</td></tr></tbody></table>")
    link = f"@/reference/stdlib/{module}/"
    first = next((graph_slug(g.name) for _t, gs in parts for g in gs), None)
    return Page(path=f"reference/stdlib/{module}/index.html", title=f"{module} — standard library module for Blender's nodes | Base Node",
                h1=f"<code>{esc(module)}</code>", lead=esc(info.get("description", "")),
                description=plain(esc(f"{module}, a module of Base Node's standard library: {info.get('description', '')}. {count} node groups for Blender.")),
                body="\n".join(body), crumbs=(("Reference", "@/reference/"), ("Standard library", "@/reference/stdlib/")),
                image=thumbs.get(first, ""), aside=reference_aside(link, modules, (module, graphs_aside)))


def graph_page(root, module, info, backend, core, source, parts, index, thumbs, uses, modules):
    flat = [(t, g) for t, gs in parts for g in gs]
    title, g = flat[index]
    s = graph_slug(g.name)
    thumb = thumbs.get(s, "")
    where = backend["stdlib"].get(module, {}).get(g.name, {})
    catalog_ = "Base Node › " + module + (f" › {title}" if title else "")
    hero = f'<img src="@/{thumb}" alt="The {esc(g.name)} node group" width="192" height="192">' if thumb else ""
    use = f"use {module} ({key(g.name)})"
    body = [f'<div class="tags"><span class="tag">{esc(g.kind)} graph</span><a class="tag" href="@/reference/stdlib/{module}/">module {esc(module)}</a>'
            + (f'<span class="tag">{esc(title)}</span>' if title else "") + "</div>",
            build_tags(where, g.kind),
            '<div class="use">'
            f'<div class="box"><p class="k">IN BLENDER</p><p>In the Asset Browser: <b>{esc(catalog_)}</b>. Drag it into a node tree.</p>'
            '<p class="muted">Blender 5.3: the extension <i>Base Node Standard Library</i>. Blender 5.2: a remote asset library. '
            '<a href="@/start/#assets">How to add it</a>.</p></div>'
            f'<div class="box"><p class="k">IN .BN CODE</p><p>Import it at the head of your code, then call it.</p>{copy_line(use)}</div>'
            "</div>",
            '<h2 id="signature">Signature</h2>', code_block(graph_header(source, g), wrap=True)]
    params = flatten(g.params)
    if params:
        body.append('<h2 id="inputs">Inputs</h2><table><thead><tr><th>Input</th><th>Type</th><th>Default</th><th>Range</th></tr></thead><tbody>'
                    + "".join(f"<tr><td><code>{esc(p.key)}</code></td><td><code>{esc(p.type)}</code></td>"
                              f"<td>{chip(default_text(p))}</td><td>{chip(range_text(p.range))}</td></tr>" for p in params)
                    + "</tbody></table>")
    refused = [(k, where[k]) for k in KINDS if where.get(k) not in (None, "ok")]
    if where:
        body.append('<h2 id="trees">Where it builds</h2><p>A graph of a module is built again for the caller\'s kind of tree when that tree has its nodes '
                    f"(checked in Blender {esc(backend['blender'])}).</p>" + build_tags(where, g.kind))
        if refused and any(where.get(k) == "ok" for k in KINDS if k != g.kind):
            body.append('<p class="muted">' + "; ".join(f"not in a {k} tree: {esc(v)}" for k, v in refused) + "</p>")
    used = uses.get((module, g.name), [])
    if used:
        body.append('<h2 id="tutorials">Tutorials that use it</h2><div class="grid two">'
                    + "".join(f'<a class="card" href="{l}"><b>{esc(t)}</b><span>A tutorial whose files call {esc(g.name)}</span></a>' for t, l in used)
                    + "</div>")
    near = [(t, h) for t, h in flat if t == title and h is not g]
    if near:
        body.append(f'<h2 id="near">Next to it in {esc(module)}</h2><div class="grid two">'
                    + "".join(f'<a class="card" href="{graph_path(module, h.name)}"><b>{esc(h.name)}</b><span>{esc(plain(inline(h.description or ""), 110))}</span></a>'
                              for _t, h in near[:6]) + "</div>")
    before = (f"<code>{esc(flat[index - 1][1].name)}</code>", graph_path(module, flat[index - 1][1].name)) if index else None
    after = (f"<code>{esc(flat[index + 1][1].name)}</code>", graph_path(module, flat[index + 1][1].name)) if index + 1 < len(flat) else None
    body.append(next_links(before, after))
    body.append(f'<p class="muted">From <a href="{github(root / "stdlib" / info["file"], root, core)}"><code>stdlib/{esc(info["file"])}</code></a>, line {g.line}.</p>')
    doc = plain(inline(g.description or ""), 400)
    what = doc.rstrip(".") if doc else f"a graph of the {module} module"
    crumbs = (("Reference", "@/reference/"), ("Standard library", "@/reference/stdlib/"), (module, f"@/reference/stdlib/{module}/"))
    graphs_aside = [(esc(h.name), graph_path(module, h.name), "sub") for _t, h in flat]
    return Page(path=f"reference/stdlib/{module}/{s}/index.html",
                title=f"{g.name} — {plain(what, 58)} | Blender node group, Base Node",
                h1=f"<code>{esc(g.name)}</code>", lead=inline(g.description) if g.description else "",
                description=plain(esc(f"{g.name}: {what}. A {g.kind} node group of Base Node's standard library ({module}), as an asset or in .bn code.")),
                body="\n".join(b for b in body if b), crumbs=crumbs, image=thumb, hero=hero,
                aside=reference_aside(graph_path(module, g.name), modules, (module, graphs_aside)))


def stdlib_hub(manifest, backend, thumbs, site, tutorials):
    rows = []
    for module, info in manifest["modules"].items():
        graphs = backend["stdlib"].get(module, {})
        counts = " ".join(f'<span class="tag">{k} {sum(1 for g in graphs.values() if g.get(k) == "ok")}</span>' for k in KINDS)
        rows.append(f'<tr><td><a href="@/reference/stdlib/{module}/"><code>{module}</code></a></td>'
                    f"<td>{len(graphs)}</td><td>{counts}</td><td>{len(tutorials.get(module, []))}</td><td>{esc(info.get('description', ''))}</td></tr>")
    total = sum(len(backend["stdlib"].get(m, {})) for m in manifest["modules"])
    counts = tree_counts({(m, g): w for m in manifest["modules"] for g, w in backend["stdlib"].get(m, {}).items()})
    body = (trees_strip(counts) + f'<div class="box short"><p class="k">IN SHORT</p><p>{len(manifest["modules"])} modules, {total} graphs. Each is a Blender asset '
            "to drag into a node tree, and a module to <code>use</code> in .bn code. Each graph has its page.</p></div>"
            '<h2 id="assets">In the Asset Browser</h2><div class="use">'
            '<div class="box"><p class="k">BLENDER 5.3 · LATEST</p><p>Add the repository below in <b>Preferences › Get Extensions › Repositories</b>, '
            "then install the extension <i>Base Node Standard Library</i>. Nothing to copy by hand.</p>"
            f'{copy_line(site + "extensions/index.json")}</div>'
            '<div class="box"><p class="k">BLENDER 5.2 · LTS</p><p>Add this address as a remote library in <b>Preferences › File Paths › Asset Libraries</b>.</p>'
            f'{copy_line(site + "assets/5.2/")}</div></div>'
            '<p>Or the library as one file, to open, append from or keep in a local library: '
            '<a href="@/assets/5.3/base-node-stdlib.blend" download>.blend for 5.3</a>, '
            '<a href="@/assets/5.2/base-node-stdlib.blend" download>.blend for 5.2 LTS</a>.</p>'
            '<h2 id="modules">The modules</h2>'
            f"<p>A module's graph is built again for the caller's kind of tree when that tree has its nodes: the third column counts, for each kind, "
            f"the graphs that build there (checked in Blender {esc(backend['blender'])}).</p>"
            "<table><thead><tr><th>Module</th><th>Graphs</th><th>Builds in</th><th>Tutorials</th><th></th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>")
    return Page(path="reference/stdlib/index.html", title="Standard library of node groups for Blender | Base Node",
                h1="Standard library", lead=f"Version {esc(manifest.get('stdlib_version', ''))}, edition {esc(manifest.get('edition', ''))}: "
                "ready-made graphs for Geometry Nodes, shaders and the compositor.",
                description=f"{total} ready-made node groups for Blender in {len(manifest['modules'])} modules: as assets for Blender 5.2 and 5.3, or in .bn code.",
                body=body, crumbs=(("Reference", "@/reference/"),), image=next(iter(thumbs.values()), ""),
                aside=reference_aside("@/reference/stdlib/", list(manifest["modules"])))


def index_page(manifest, backend, targets, total):
    boxes = [
        ("@/reference/stdlib/", "Standard library", f"{len(manifest['modules'])} modules, {total} graphs, each on its page: signature, inputs, the trees it builds in."),
        ("@/reference/language/", "Language", "The <code>.bn</code> grammar and semantics, a page by chapter: file, graphs, statements, expressions, limits."),
        ("@/reference/nodes/", "Nodes", f"Every node of Blender {esc(backend['blender'])}, a page each: "
         + ", ".join(f'{len(backend["kinds"][k])} {k}' for k in KINDS) + "."),
        ("@/reference/blender/", "Blender", "What the language means in Blender: trees, types, zones, what the text does not carry."),
        ("@/reference/targets/", "Targets", f"{len([t for t in targets[0] if '@' not in t and ' ' not in t])} targets: what each destination accepts."),
        ("@/reference/idioms/", "Idioms", "Ways of writing a graph that come back in most libraries, a page each, with its nodes."),
        ("@/reference/versioning/", "Versioning", "Editions, the stdlib's versions and the lifecycle."),
    ]
    cards = "".join(f'<a class="card" href="{h}"><b>{t}</b><span>{d}</span></a>' for h, t, d in boxes)
    return Page(path="reference/index.html", title="Reference of .bn, Blender's nodes and the standard library | Base Node", h1="Reference",
                lead="Everything a graph can say, one object per page: the language, Blender's nodes, the standard library.",
                description="The reference of Base Node: the .bn language, every node of Blender, the standard library of node groups, targets and idioms.",
                body=f'<div class="grid two">{cards}</div>', aside=reference_aside("@/reference/", list(manifest["modules"])))


# ---- Build ----

def resolve(text, page_path, spec):
    """The links of a page made relative to it: `@/x` and `@spec:page.html#id` (`spec`, {(page, id): @/ link})."""
    def spec_link(m):
        page_, _, anchor = m.group(2).partition("#")
        link = spec.get((page_, anchor)) or spec.get((page_, ""), "@/reference/")
        return f'{m.group(1)}="{relative(link.removeprefix("@/"), page_path)}"'
    text = re.sub(r'(href|src)="@spec:([^"]*)"', spec_link, text)
    return re.sub(r'(href|src)="@/([^"]*)"', lambda m: f'{m.group(1)}="{relative(m.group(2), page_path)}"', text)


def section_of(path):
    return "Reference"


def sitemap(pages, site):
    urls = "".join(f"  <url><loc>{esc(site + url_of(p.path))}</loc></url>\n" for p in pages if p.index and not p.redirect)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<!-- Written by base-node docs -->\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n'


def build(root, out, core):
    """Write the reference pages of this library's checkout at `root` into `out` (the site's reference/
    folder), the language's from the checkout of the core at `core`. Returns the paths written.

    `old` holds the old addresses: (page, where its objects moved, {anchor: address}, label)."""
    root, out, core = Path(root), Path(out), Path(core)
    site = site_url(root)
    manifest = stdlib_manifest(root / "stdlib")
    backend = catalog(root)
    targets = read_targets(root)
    MODULES[:] = list(manifest["modules"])
    spec_ps, spec, spec_old = _spec_part(root, core, targets, backend)
    node_ps, node_old = _nodes_part(backend, targets)
    stdlib_ps, stdlib_old, total = _stdlib_part(root, core, manifest, backend, site)
    pages = [index_page(manifest, backend, targets, total)] + spec_ps + node_ps + stdlib_ps
    return _write(out, pages, spec_old + node_old + stdlib_old, spec, site, manifest.get("stdlib_version", ""))


def _spec_part(root, core, targets, backend):
    """(the pages of the spec, {(old page, anchor): address}, the old addresses)."""
    pages, spec, old = [], {}, []
    for name, folder in SPLIT.items():
        ps, anchors = spec_pages(root, name, core, folder)
        pages += ps
        spec.update({(PAGES[name], a): l for a, l in anchors.items()})
        old.append((PAGES[name], f"@/reference/{folder}/", anchors, SPEC_LABEL[folder]))
    for name, folder in WHOLE.items():
        extra = targets_extra(root, targets, backend) if folder == "targets" else ""
        p, anchors = whole_spec_page(root, name, core, folder, extra)
        pages.append(p)
        spec.update({(PAGES[name], a): l for a, l in anchors.items()})
        old.append((PAGES[name], f"@/reference/{folder}/", anchors, SPEC_LABEL[folder]))
    return pages, spec, old


def _nodes_part(backend, targets):
    """(the pages of Blender's nodes, the old addresses)."""
    pages, old = [nodes_root(backend)], []
    for kind in KINDS:
        pages.append(nodes_hub(kind, backend))
        allowed = allowed_targets(kind, backend, targets)
        for i in range(len(backend["kinds"][kind])):
            pages.append(node_page(kind, i, backend, allowed))
        old.append((f"nodes-{kind}.html", f"@/reference/nodes/{kind}/",
                    {n["name"]: node_path(kind, n["name"]) for n in backend["kinds"][kind]}, f"{kind} nodes"))
    return pages, old


def _stdlib_part(root, core, manifest, backend, site):
    """(the pages of the standard library, the old addresses, the count of its graphs)."""
    thumbs = thumbnails(root)
    modules = list(manifest["modules"])
    read = {m: module_graphs(root, m, info) for m, info in manifest["modules"].items()}
    module_uses, uses = tutorial_uses(root, {m: [g for _t, gs in parts for g in gs] for m, (_s, _t, parts) in read.items()})
    pages = [stdlib_hub(manifest, backend, thumbs, site, module_uses)]
    old = [("stdlib.html", "@/reference/stdlib/", {}, "Standard library")]
    total = 0
    for module, info in manifest["modules"].items():
        source, _tree, parts = read[module]
        pages.append(module_hub(root, module, info, backend, core, parts, source, thumbs, modules, module_uses.get(module, [])))
        flat = [g for _t, gs in parts for g in gs]
        total += len(flat)
        for i in range(len(flat)):
            pages.append(graph_page(root, module, info, backend, core, source, parts, i, thumbs, uses, modules))
        moves = {key(g.name): graph_path(module, g.name) for g in flat}
        moves.update({slug(t): f"@/reference/stdlib/{module}/#{slug(t)}" for t, _gs in parts if t})
        old.append((f"stdlib-{module}.html", f"@/reference/stdlib/{module}/", moves, module))
    return pages, old, total


def _write(out, pages, old, spec, site, version):
    """Write the pages, a page at each old address that sends to where its objects moved, and the
    sitemap. Returns the paths written."""
    out.mkdir(parents=True, exist_ok=True)
    written = []
    for p in pages:
        path = out / p.path.removeprefix("reference/")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(resolve(render(p, site, version, section_of(p.path)), p.path, spec), encoding="utf-8")
        written.append(path)
    for name, to, moves, label in old:
        p = Page(path=f"reference/{name}", title=f"{label} | Base Node", h1=esc(label), body="", redirect=to, index=False)
        path = out / name
        path.write_text(redirect_page(p, site, {a: l for a, l in moves.items() if a}), encoding="utf-8")
        written.append(path)
    (out / "sitemap.xml").write_text(sitemap(pages, site), encoding="utf-8")
    written.append(out / "sitemap.xml")
    return written
