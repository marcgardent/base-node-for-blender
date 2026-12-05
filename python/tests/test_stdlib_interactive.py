"""The interactive module: pure per-tick helpers, held to every promised Blender."""

from __future__ import annotations

from pathlib import Path

from base_node_blender import format_source, parse
from base_node_blender.targets import check_targets

INTERACTIVE = Path(__file__).resolve().parents[2] / "stdlib" / "interactive.bn"


def test_interactive_fits_every_promised_blender():
    text = INTERACTIVE.read_text(encoding="utf-8")
    ast = parse(text, INTERACTIVE.name)
    assert [g.name for g in ast.graphs] == [
        "rising", "falling", "toggle", "timer", "cooldown", "pulse", "approach", "approach vector",
        "damp", "damp vector", "spring", "spring vector", "tween", "random float", "chance",
        "circles overlap", "boxes overlap", "wrap position"]
    for target in ("blender@4.5-lts", "blender@5.2-lts", "blender@5.3"):
        assert check_targets(ast, [target]) == [], target


def test_interactive_needs_no_scene():
    """No node reads the scene, its time or an object: another host builds the same graphs."""
    text = INTERACTIVE.read_text(encoding="utf-8")
    for node in ("SceneTime", "SelfObject", "ObjectInfo", "Position", "Index"):
        assert f"{node}(" not in text and f"{node}[" not in text, node


def test_interactive_is_formatted():
    text = INTERACTIVE.read_text(encoding="utf-8")
    assert format_source(text) == text
