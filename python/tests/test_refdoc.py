"""The reference pages of the site: `base-node docs`."""

import posixpath
import re
from html.parser import HTMLParser
from pathlib import Path

from base_node_blender.cli import main
from base_node_blender.manifest import manifest
from base_node_blender.refdoc import cells, highlight, markdown, slug

ROOT = Path(__file__).resolve().parents[2]


class Anchors(HTMLParser):
    """The ids of a page and the links it makes."""

    def __init__(self):
        super().__init__()
        self.ids, self.links = set(), []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        for name in ("href", "src"):
            if attrs.get(name):
                self.links.append(attrs[name])


def build_site(tmp_path):
    """The reference written into tmp_path/reference: {path under the site: Anchors}."""
    out = tmp_path / "reference"
    assert main(["docs", "--root", str(ROOT), "--out", str(out)]) == 0
    pages = {}
    for path in out.rglob("*.html"):
        a = Anchors()
        a.feed(path.read_text(encoding="utf-8"))
        pages[path.relative_to(tmp_path).as_posix()] = a
    return out, pages


def test_every_page_is_written_and_every_link_lands(tmp_path):
    out, pages = build_site(tmp_path)
    for path in ("reference/index.html", "reference/language/index.html", "reference/versioning/index.html",
                 "reference/blender/index.html", "reference/idioms/index.html", "reference/targets/index.html",
                 "reference/stdlib/index.html", "reference/nodes/geometry/index.html",
                 "reference/nodes/shader/Math/index.html", "reference/stdlib/math/fbm/index.html"):
        assert path in pages, path
    modules = manifest(ROOT / "stdlib")["modules"]
    assert {f"reference/stdlib/{m}/index.html" for m in modules} <= set(pages)
    broken = []
    for name, a in pages.items():
        for link in a.links:
            if re.match(r"[a-z]+:", link) or link.startswith("//"):
                continue
            target, _, anchor = link.partition("#")
            path = posixpath.normpath(posixpath.join(posixpath.dirname(name), target)) if target else name
            if target.endswith("/") or target == "" and not name.endswith(".html"):
                path = posixpath.join(path, "index.html")
            if path.startswith("reference/") and not path.endswith(".html"):
                if not (tmp_path / path).exists():
                    broken.append(f"{name}: {link}")
            elif path.startswith("reference/"):
                if path not in pages or anchor and anchor not in pages[path].ids:
                    broken.append(f"{name}: {link}")
            elif not (ROOT / "site" / path).exists():
                broken.append(f"{name}: {link}")
    assert not broken, "\n".join(broken[:20])


def test_one_object_one_page_with_what_a_search_engine_reads(tmp_path):
    out, _pages = build_site(tmp_path)
    fbm = (out / "stdlib/math/fbm/index.html").read_text(encoding="utf-8")
    assert fbm.count("<h1>") == 1 and "<h1><code>fbm</code></h1>" in fbm
    assert '<link rel="canonical" href="https://blender.basenode.ludopant.com/reference/stdlib/math/fbm/">' in fbm
    assert '<meta name="description" content="fbm: ' in fbm
    assert '"@type": "TechArticle"' in fbm and '"@type": "BreadcrumbList"' in fbm
    assert "use math (fbm)" in fbm
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://blender.basenode.ludopant.com/reference/stdlib/math/fbm/</loc>" in sitemap
    assert "<loc>https://blender.basenode.ludopant.com/reference/nodes/geometry/</loc>" in sitemap
    # A node's page, little more than Blender's tooltip, is left to its hub: not indexed, its links followed
    assert "/reference/nodes/geometry/SetPosition/" not in sitemap
    set_position = (out / "nodes/geometry/SetPosition/index.html").read_text(encoding="utf-8")
    assert '<meta name="robots" content="noindex, follow">' in set_position
    assert 'name="robots"' not in fbm
    # An old address sends to where its objects went, and is not indexed
    old = (out / "stdlib-math.html").read_text(encoding="utf-8")
    assert '<meta name="robots" content="noindex">' in old and '"fbm": "stdlib/math/fbm/"' in old
    assert "stdlib-math.html" not in sitemap


def test_a_graph_page_says_where_it_builds(tmp_path):
    out, _pages = build_site(tmp_path)
    math = out / "stdlib" / "math"
    assert (math / "gain" / "index.html").is_file()
    # A comparison builds in every tree; a node a tree lacks does not
    assert not any("no Compare in a shader tree" in p.read_text(encoding="utf-8") for p in math.glob("*/index.html"))
    assert any("not in a shader tree: unknown node &#x27;RandomValue&#x27; in a shader tree" in p.read_text(encoding="utf-8")
               for p in math.glob("*/index.html"))


def test_the_idioms_show_their_nodes(tmp_path):
    out, _pages = build_site(tmp_path)
    idioms = [p.read_text(encoding="utf-8") for p in (out / "idioms").glob("*/index.html")]
    assert len(idioms) >= 10
    assert all('<script type="module" src="../../../view/bn-view.js"></script>' in t for t in idioms)
    # The language's fragments stay highlighted code: they are not whole texts
    assert not any("<bn-view" in p.read_text(encoding="utf-8") for p in (out / "language").rglob("*.html"))


def test_markdown_tables_keep_a_pipe_in_code():
    assert cells("| `a |> f` | b |") == ["`a |> f`", "b"]


def test_markdown_lists_hold_their_tables():
    out = markdown("1. **One**: text\n   goes on.\n\n   | A | B |\n   |---|---|\n   | 1 | 2 |\n2. Two")
    assert out.startswith("<ol><li><strong>One</strong>: text goes on.<table>")
    assert "<li>Two</li></ol>" in out


def test_headings_have_the_anchors_github_gives_them():
    assert slug("3.0 Shader and Compositor Graphs") == "30-shader-and-compositor-graphs"
    assert slug("C. What they ask of the language") == "c-what-they-ask-of-the-language"
    assert slug("`use` and modules") == "use-and-modules"


def test_bn_code_is_highlighted():
    out = highlight('geometry graph f(x: Float = 1.0) -> Float {\n  return Mix(factor: x, a: "a") // why\n}')
    assert '<span class="kw">graph</span>' in out
    assert '<span class="fn">Mix</span>' in out
    assert '<span class="ty">Float</span>' in out
    assert '<span class="str">&quot;a&quot;</span>' in out
    assert '<span class="cmt">// why</span>' in out


def test_a_string_with_escapes_is_one_string_to_a_highlighter():
    html = highlight(r'x = F(s: "a \"b\" \u{1F600}", t: inf)')
    assert '<span class="str">&quot;a \\&quot;b\\&quot; \\u{1F600}&quot;</span>' in html
    assert '<span class="num">inf</span>' in html


def test_the_reference_lists_the_tutorials_that_use_a_module(tmp_path):
    out, _pages = build_site(tmp_path)
    math = (out / "stdlib" / "math" / "index.html").read_text(encoding="utf-8")
    assert '<h2 id="tutorials">Tutorials that use it</h2>' in math
    assert 'href="../../../tutorials/shaping-motion.html"' in math


def test_the_stdlib_pages_say_first_the_three_kinds_of_tree(tmp_path):
    out, _pages = build_site(tmp_path)
    for path in ("stdlib/index.html", "stdlib/math/index.html"):
        text = (out / path).read_text(encoding="utf-8")
        strip = text.index('<div class="trees">')
        assert strip < text.index("IN SHORT"), path
        for label in ("Geometry Nodes", "Shaders", "Compositor"):
            assert f"<strong>{label}</strong>" in text, (path, label)
