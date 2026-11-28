"""Write the pages of each tutorial from its folder's page.html and step files: site/tutorials/<name>.html,
the tutorial at a glance, and site/tutorials/<name>/<n>/index.html, a page by step (`<h2 id="step-<n>">`).

  python3 examples/tutorials/page.py                   # write the pages
  python3 examples/tutorials/page.py --check           # fail if a page is not up to date
  python3 examples/tutorials/page.py toon_lights ...   # write (or check) these tutorials' pages alone

A tutorial is a folder of this one with a page.html: lunar_ground/ writes lunar-ground.html. Without
names, the pages written are those site/tutorials/ already has: the packs' tutorials have their folder
here but their page in the private studio, which lays its pages over this repository. Name a new
tutorial to write its first page.
`{{code step2_crater.bn crater_profile lunar_ground}}` becomes a <bn-view> of the whole file, its code beside
its nodes, open on the first graph named (the others are in its menu); `{{file step2_crater.bn}}` becomes a
<bn-file>, the file as a card to drag onto Blender. A page shows the files its folder's render.py builds,
and nothing else.
"""

import html
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parents[1] / "site" / "tutorials"
HEIGHT = 480  # px, of each <bn-view>
STDLIB = HERE.parents[1] / "stdlib"
SITE_URL = re.search(r'^url\s*=\s*"([^"]+)"', (HERE.parents[1] / "site" / "site.toml").read_text(encoding="utf-8"), re.M).group(1)


def graph(source, name, filename):
    """The text of one graph of a file: from its declaration to the `}` that closes it."""
    match = re.search(
        r"^(?:\w+(?:\([^)]*\))? )?graph " + re.escape(name) + r"\(.*?^\}$", source, re.S | re.M)
    if not match:
        raise SystemExit(f"{filename}: no graph {name}")
    return match.group(0)


def render(folder):
    template = (folder / "page.html").read_text(encoding="utf-8")

    def code(match):
        filename, *names = match.group(1).split()
        source = (folder / filename).read_text(encoding="utf-8")
        for name in names:
            graph(source, name, filename)  # a name the file does not have stops here
        assert "</script" not in source, f"{filename} would close the <script> that holds it"
        shown = ", ".join(f"<code>{html.escape(n)}</code>" for n in names)
        return (
            f'<p class="file">{html.escape(filename)}: {shown}</p>\n'
            f'    <bn-view graph="{html.escape(names[0])}" height="{HEIGHT}"><script type="text/bn">\n'
            f"{source}</script></bn-view>"
        )

    def card(match):
        filename = match.group(1).strip()
        source = (folder / filename).read_text(encoding="utf-8")
        assert "</script" not in source, f"{filename} would close the <script> that holds it"
        return f'<bn-file><script type="text/bn">\n{source}</script></bn-file>'

    page = re.sub(r"\{\{code ([^}]+)\}\}", code, template)
    return re.sub(r"\{\{file ([^}]+)\}\}", card, page)


def modules_of(folder):
    """The modules of the standard library the files of a tutorial `use`, in order: those of the
    packs, which this repository does not have, aside."""
    names = {p.stem for p in STDLIB.glob("*.bn")}
    text = "\n".join(f.read_text(encoding="utf-8") for f in sorted(folder.glob("*.bn")))
    return sorted({m for m in re.findall(r"^\s*use\s+(\w+)", text, re.M) if m in names})


def uses(modules, up, link=True):
    """The tags of the modules a tutorial uses: links to their page of the reference, or words."""
    if not modules:
        return '<p class="uses"><span class="tag">Blender\'s nodes only</span></p>'
    tag = (lambda m: f'<a class="tag" href="{up}reference/stdlib/{m}/">{m}</a>') if link else (lambda m: f'<span class="tag">{m}</span>')
    return '<p class="uses">Standard library: ' + " ".join(tag(m) for m in modules) + "</p>"


def with_uses(page, modules, up):
    """The page with the tags of its modules under its lead, the paragraph after its <h1> (a step's:
    under the list of steps)."""
    page = re.sub(r'\n *<p class="uses">.*?</p>', "", page)
    after = "</ol>" if '<ol class="step-nav">' in page else "</p>"
    at = page.index(after, page.index("</h1>")) + len(after)
    return page[:at] + "\n    " + uses(modules, up) + page[at:]


CHIPS = re.compile(r"\n *<!-- modules -->.*?<!-- /modules -->", re.S)
FILTER = """<script>
document.querySelectorAll(".chips button").forEach(function (b) {
  b.addEventListener("click", function () {
    var m = b.getAttribute("data-module");
    document.querySelectorAll(".chips button").forEach(function (o) { o.setAttribute("aria-pressed", o === b ? "true" : "false"); });
    document.querySelectorAll("a.card[data-modules]").forEach(function (c) {
      c.hidden = m !== "" && (" " + c.getAttribute("data-modules") + " ").indexOf(" " + m + " ") < 0;
    });
  });
});
</script>"""


def indexed(index):
    """site/tutorials/index.html with each card tagged by the modules its tutorial uses, and a chip per
    module to keep only the tutorials that use it."""
    found = {}

    def card(m):
        href, body = m.group(1), m.group(2)
        folder = HERE / href.removesuffix(".html").replace("-", "_")
        modules = modules_of(folder) if folder.is_dir() else []
        found.update(dict.fromkeys(modules))
        body = re.sub(r'\n *<p class="uses">.*?</p>', "", body)
        body = body.replace("</div>", f"  {uses(modules, '../', link=False)}\n      </div>", 1)
        return f'<a class="card" href="{href}" data-modules="{" ".join(modules)}">{body}</a>'

    index = re.sub(r'<a class="card" href="([^"]*)"(?: data-modules="[^"]*")?>(.*?)</a>', card, index, flags=re.S)
    index = CHIPS.sub("", index)
    chips = "".join(f'<button type="button" data-module="{m}" aria-pressed="false">{m}</button>' for m in sorted(found))
    block = (f'\n    <!-- modules -->\n    <div class="chips" role="group" aria-label="Filter by module of the standard library">'
             f'<button type="button" data-module="" aria-pressed="true">All</button>{chips}</div>\n    {FILTER}\n    <!-- /modules -->')
    at = index.index("</p>", index.index("</h1>")) + 4
    return index[:at] + block + index[at:]


def page_of(folder):
    """site/tutorials/<name>.html, the page of the tutorial `folder`."""
    return SITE / (folder.name.replace("_", "-") + ".html")


H2 = re.compile(r'^[ \t]*<h2 id="([^"]+)">(.*?)</h2>[ \t]*\n', re.M)
RELATIVE = re.compile(r'(href|src)="(?![a-z]+:|#|/)([^"]*)"')


def text_of(fragment, limit=160):
    """The text of HTML, on one line, cut at a word under `limit` characters."""
    text = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", fragment))).strip()
    return text if len(text) <= limit else text[: text.rfind(" ", 0, limit - 1)].rstrip(",;:") + "…"


def split(page, name):
    """{name: text} of a tutorial's page: `<name>.html` at a glance, its steps listed, and
    `<name>/<n>/index.html` for each step. A page without steps stays whole."""
    found = list(H2.finditer(page))
    steps = [m for m in found if re.fullmatch(r"step-\d+", m.group(1))]
    if not steps:
        return {f"{name}.html": page}
    end = page.index("<footer>")
    end = page.rfind("\n", 0, end) + 1
    after = next((m.start() for m in found if m.start() > steps[-1].start()), end)
    bounds = [m.start() for m in steps] + [after]
    sections = [(m, page[bounds[i]:bounds[i + 1]]) for i, m in enumerate(steps)]
    numbers = {m.group(1): m.group(1).removeprefix("step-") for m in steps}
    title = text_of(re.search(r"<h1>(.*?)</h1>", page, re.S).group(1))
    first = page[: steps[0].start()]
    rest = page[after:]

    # At a glance: what comes before the steps, the steps listed (each keeps its old anchor), what follows
    items = []
    for m, body in sections:
        n = numbers[m.group(1)]
        para = re.search(r"<p>(.*?)</p>", body, re.S)
        items.append(f'      <li id="{m.group(1)}"><a href="{name}/{n}/">{m.group(2)}</a>'
                     f'<span>{text_of(para.group(1), 150) if para else ""}</span></li>\n')
    listing = ('    <h2 id="steps">Steps</h2>\n    <p class="muted">A page by step: its complete file, its nodes and its picture.</p>\n'
               f'    <ol class="step-list">\n{"".join(items)}    </ol>\n\n')
    glance = first + listing + rest
    glance = re.sub(r'href="#(step-\d+)"', lambda m: f'href="{name}/{numbers[m.group(1)]}/"' if m.group(1) in numbers else m.group(0), glance)
    out = {f"{name}.html": glance}

    # A page by step, two folders down: the links of the page go up two levels
    def up(fragment):
        return RELATIVE.sub(lambda mm: f'{mm.group(1)}="../../{mm.group(2)}"', fragment)

    head = up(page[: page.rfind("\n", 0, page.index("<h1>")) + 1])
    tail = up(page[end:])
    for i, (m, body) in enumerate(sections):
        n = numbers[m.group(1)]
        heading = m.group(2)
        bare = text_of(re.sub(r'<span class="n">.*?</span>', "", heading))
        content = body[m.end() - m.start():]
        para = re.search(r"<p>(.*?)</p>", content, re.S)
        description = text_of(para.group(1)) if para else f"{title}, step {n}: {bare}."

        def inner(mm):
            # A step is a page; an anchor of this step stays; the rest is on the page at a glance
            ident = mm.group(1)
            if ident in numbers:
                return f'href="../{numbers[ident]}/"'
            return mm.group(0) if f'id="{ident}"' in content else f'href="../../{name}.html#{ident}"'

        content = re.sub(r'href="#([^"]+)"', inner, up(content))
        nav = "".join(f'      <li><a href="../{numbers[x.group(1)]}/"{" aria-current=" + chr(34) + "step" + chr(34) if x is m else ""}>{x.group(2)}</a></li>\n'
                      for x, _b in sections)
        before = (f'<a href="../{numbers[sections[i - 1][0].group(1)]}/"><small>Previous</small>{sections[i - 1][0].group(2)}</a>' if i
                  else f'<a href="../../{name}.html"><small>Back to</small>{title}</a>')
        if i + 1 < len(sections):
            following = f'<a class="after" href="../{numbers[sections[i + 1][0].group(1)]}/"><small>Next</small>{sections[i + 1][0].group(2)}</a>'
        else:
            m2 = next((x for x in found if x.start() >= bounds[-1]), None)
            following = (f'<a class="after" href="../../{name}.html#{m2.group(1)}"><small>Next</small>{m2.group(2)}</a>' if m2
                         else f'<a class="after" href="../../{name}.html"><small>Back to</small>{title}</a>')
        text = (head + f'    <nav class="crumbs"><a href="../../index.html">Tutorials</a> / <a href="../../{name}.html">{title}</a> / Step {n}</nav>\n'
                f"    <h1>{heading}</h1>\n" + f'    <ol class="step-nav">\n{nav}    </ol>\n'
                + content.rstrip() + f'\n\n    <nav class="next">{before}{following}</nav>\n\n' + tail)
        # Its title, description and address
        text = re.sub(r"<title>.*?</title>", lambda _m: f"<title>{html.escape(bare)} — {html.escape(title)}, step {n} | Base Node tutorials</title>", text, count=1)
        text = re.sub(r'<meta name="description" content="[^"]*">',
                      lambda _m: f'<meta name="description" content="{html.escape(description)}">\n  '
                                 f'<link rel="canonical" href="{SITE_URL}tutorials/{name}/{n}/">', text, count=1)
        out[f"{name}/{n}/index.html"] = text
    return out


def canonical(text, path):
    """A page with its canonical address, after its description, unless it has one."""
    if 'rel="canonical"' in text:
        return text
    url = SITE_URL + "tutorials/" + path.removesuffix("index.html")
    return re.sub(r'(<meta name="description" content="[^"]*">)', lambda m: f'{m.group(1)}\n  <link rel="canonical" href="{url}">', text, count=1)


def pages(names=()):
    """{page: its text} of the tutorials named, else of those whose page site/tutorials/ has: the page
    at a glance and a page by step."""
    folders = [HERE / name for name in names] or [
        p.parent for p in HERE.glob("*/page.html") if page_of(p.parent).exists()]
    for folder in folders:
        if not (folder / "page.html").is_file():
            raise SystemExit(f"no tutorial {folder.name}: no {folder / 'page.html'}")
    out = {}
    for folder in sorted(folders):
        name = page_of(folder).stem
        modules = modules_of(folder)
        for path, text in split(render(folder), name).items():
            out[SITE / path] = canonical(with_uses(text, modules, "../" * (path.count("/") + 1)), path)
    if not names:
        out[SITE / "index.html"] = indexed((SITE / "index.html").read_text(encoding="utf-8"))
    return out


def main():
    check = "--check" in sys.argv
    for out, page in pages([a for a in sys.argv[1:] if a != "--check"]).items():
        if check:
            if not out.exists() or out.read_text(encoding="utf-8") != page:
                raise SystemExit(f"{out} is not up to date: run python3 examples/tutorials/page.py")
            print(f"{out.name} is up to date")
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page, encoding="utf-8")
        print(f"wrote {out}")


if __name__ == "__main__":
    main()
