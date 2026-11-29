"""The stdlib is an interface: a module has the same graphs, inputs and outputs in every version of
Blender that builds it. A version whose nodes differ has its own implementation, stdlib/<x.y>/<module>.bn,
with the interface of stdlib/<module>.bn; a version whose backend has nothing to implement a graph
with does not have that graph, nor a module none of whose graphs it can implement (spec/blender.md,
the standard library by version)."""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path

import pytest

from base_node_blender import check_targets, header, load_target, parse
from base_node_blender.targets import _module, blender, stdlib_path, version_of

ROOT = Path(__file__).resolve().parents[2]
STDLIB_DIR = ROOT / "stdlib"
VERSIONS = sorted(p.name for p in STDLIB_DIR.iterdir() if p.is_dir())
IMPLEMENTATIONS = [(v, p.stem) for v in VERSIONS for p in sorted((STDLIB_DIR / v).glob("*.bn"))]

# What a graph says of itself to whoever calls it; where it is written is not
PLACE = {"line", "col", "end", "description_line", "body"}


def signature(o):
    """The interface of a graph (or of a part of it) as plain data, without where it is written."""
    if dataclasses.is_dataclass(o):
        return (type(o).__name__, {f.name: signature(getattr(o, f.name))
                                   for f in dataclasses.fields(o) if f.name not in PLACE})
    if isinstance(o, (list, tuple)):
        return [signature(x) for x in o]
    return o


def interface(path):
    file = parse(path.read_text(encoding="utf-8"), path.name)
    return {g.name: signature(g) for g in file.graphs}


def test_each_folder_is_a_version_of_blender_with_a_catalog():
    for v in VERSIONS:
        assert re.fullmatch(r"\d+\.\d+", v), f"stdlib/{v}/ is no version of Blender (x.y)"
        assert v in blender().versions, f"stdlib/{v}/: no catalog targets/blender/{v}.json"


@pytest.mark.parametrize("version,module", IMPLEMENTATIONS)
def test_an_implementation_has_the_interface_of_its_module(version, module):
    own, common = STDLIB_DIR / version / f"{module}.bn", STDLIB_DIR / f"{module}.bn"
    assert common.is_file(), f"stdlib/{version}/{module}.bn implements no module of stdlib/"
    a, b = header(own.read_text(encoding="utf-8"), own.name), header(common.read_text(encoding="utf-8"), common.name)
    assert (a.module, a.version, a.edition) == (b.module, b.version, b.edition)
    mine, theirs = interface(own), interface(common)
    # A graph the version cannot implement (an input of a type it has not) is left out: a break
    extra = [n for n in mine if n not in theirs]
    assert not extra, f"{version}/{module}.bn has graphs {module}.bn has not: {extra}"
    assert list(mine) == [n for n in theirs if n in mine], f"{version}/{module}.bn: its graphs in another order"
    for name in mine:
        assert mine[name] == theirs[name], f"{version}/{module}.bn: graph '{name}' has another interface"


@pytest.mark.parametrize("version,module", IMPLEMENTATIONS)
def test_an_implementation_promises_its_version_and_keeps_it(version, module):
    path = STDLIB_DIR / version / f"{module}.bn"
    source = path.read_text(encoding="utf-8")
    promised = header(source, path.name).target
    assert promised, f"{version}/{module}.bn promises no target"
    for t in promised:
        assert version_of(load_target(t)) == version, f"{version}/{module}.bn promises {t}, not Blender {version}"
    issues = check_targets(parse(source, path.name), promised)
    assert issues == [], f"{version}/{module}.bn is outside {promised}: {[str(i) for i in issues]}"


def test_a_check_against_a_version_finds_its_implementation():
    for version, module in IMPLEMENTATIONS:
        assert stdlib_path(module, version) == STDLIB_DIR / version / f"{module}.bn"
        assert _module(module, version) is not _module(module)
    # A version with no implementation of its own finds the module of stdlib/
    assert stdlib_path("math", "0.1") == STDLIB_DIR / "math.bn"
    assert stdlib_path("nope", "0.1") is None
