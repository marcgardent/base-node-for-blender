"""The tick module: pure per-tick helpers, held to every promised Blender."""

from __future__ import annotations

from pathlib import Path

from base_node_blender import format_source, parse
from base_node_blender.targets import check_targets, stdlib_issues

STDLIB = Path(__file__).resolve().parents[2] / "stdlib"
TICK = STDLIB / "tick.bn"
TICK_45 = STDLIB / "4.5" / "tick.bn"


def test_tick_fits_every_promised_blender():
    text = TICK.read_text(encoding="utf-8")
    ast = parse(text, TICK.name)
    assert [g.name for g in ast.graphs] == [
        "press", "rising", "falling", "toggle", "timer", "cooldown", "pulse", "approach",
        "approach vector", "damp", "damp vector", "spring", "spring vector", "ease", "tween",
        "advance", "random float", "chance", "circles overlap", "boxes overlap", "wrap position"]
    assert stdlib_issues("tick", ["blender"]) == []
    for target in ("blender@5.2-lts", "blender@5.3"):
        assert check_targets(ast, [target]) == [], target


def test_tick_of_blender_45_takes_no_record():
    """Blender 4.5 has no Bundle: its implementation holds the graphs that take no record, as
    they are written in the module."""
    ast = parse(TICK_45.read_text(encoding="utf-8"), TICK_45.name)
    assert [g.name for g in ast.graphs] == [
        "approach", "approach vector", "damp", "damp vector", "ease"]
    assert check_targets(ast, ["blender@4.5-lts"]) == []


def test_tick_needs_no_scene():
    """No node reads the scene, its time or an object: another host builds the same graphs."""
    for path in (TICK, TICK_45):
        text = path.read_text(encoding="utf-8")
        for node in ("SceneTime", "SelfObject", "ObjectInfo", "Position", "Index"):
            assert f"{node}(" not in text and f"{node}[" not in text, node


def test_tick_is_formatted():
    for path in (TICK, TICK_45):
        text = path.read_text(encoding="utf-8")
        assert format_source(text) == text, path
