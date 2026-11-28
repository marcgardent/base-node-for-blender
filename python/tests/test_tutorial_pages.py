"""site/tutorials/<name>.html are up to date with their folder of examples/tutorials/, and
examples/tutorials/page.py writes those pages alone: the packs' tutorials have their page in the studio."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("tutorial_page", ROOT / "examples" / "tutorials" / "page.py")
page = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(page)


def test_pages_are_up_to_date():
    pages = page.pages()
    assert page.page_of(page.HERE / "lunar_ground") in pages
    for path, text in pages.items():
        assert path.read_text(encoding="utf-8") == text, f"run `python3 examples/tutorials/page.py` ({path.name})"


def test_pages_are_those_site_tutorials_has():
    assert all(path.exists() for path in page.pages())


def test_a_tutorial_named_is_written_alone():
    written = list(page.pages(["toon_lights"]))
    assert written[0] == page.SITE / "toon-lights.html"
    assert written[1:] == [page.SITE / "toon-lights" / str(n) / "index.html" for n in range(1, len(written))]
    with pytest.raises(SystemExit, match="no tutorial nowhere"):
        page.pages(["nowhere"])


def test_a_step_is_a_page_and_the_tutorial_lists_them():
    pages = page.pages(["mini_moon"])
    glance = pages[page.SITE / "mini-moon.html"]
    assert '<li id="step-2"><a href="mini-moon/2/">' in glance
    step = pages[page.SITE / "mini-moon" / "2" / "index.html"]
    assert step.count("<h1>") == 1 and 'id="step-1"' not in step
    assert '<link rel="canonical" href="https://blender.basenode.ludopant.com/tutorials/mini-moon/2/">' in step
    assert 'href="../../tutorials.css"' in step and 'href="../3/"' in step


def test_a_tutorial_is_tagged_with_the_modules_it_uses():
    assert page.modules_of(page.HERE / "sci_fi_hud") == ["curves2d", "math", "patterns2d", "sdf2d"]
    pages = page.pages()
    glance = pages[page.SITE / "sci-fi-hud.html"]
    assert '<a class="tag" href="../reference/stdlib/sdf2d/">sdf2d</a>' in glance
    index = pages[page.SITE / "index.html"]
    assert 'href="sci-fi-hud.html" data-modules="curves2d math patterns2d sdf2d"' in index
    assert '<button type="button" data-module="sdf2d" aria-pressed="false">sdf2d</button>' in index
