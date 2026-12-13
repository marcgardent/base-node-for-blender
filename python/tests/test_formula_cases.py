"""The formulas of conformance/formula-cases.json: the cases rust/tests/formula.rs reads too, so that
the Python and the Rust tables write the same node."""

import json
from pathlib import Path

import pytest

from base_node_blender.sugar import choose

CASES = json.loads((Path(__file__).parents[2] / "conformance" / "formula-cases.json").read_text("utf-8"))


@pytest.mark.parametrize("case", CASES, ids=lambda c: f"{c['op']} {','.join(c['types'])}")
def test_formula_case(case):
    if case["node"] is None:
        with pytest.raises(ValueError):
            choose(case["op"], case["types"])
        return
    node, props, order = choose(case["op"], case["types"])
    assert node == case["node"]
    assert props["operation"] == case["operation"]
    assert props.get("data_type") == case.get("data_type")
    assert (order == (1, 0)) == case.get("swap", False)
