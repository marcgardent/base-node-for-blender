"""Write the expected lowerings of conformance/records/cases.json, as records.lower of the Python
library gives them: each case's lowered text in conformance/records/<name>.bn, its errors in the
case's `diagnostics`, and in its `issues` what check_targets says of the text against each version
of Blender (`graph what name line:col`). The Rust library lowers and checks every case the same
way (rust/tests/records.rs), python/tests/test_records.py checks they are up to date.

    PYTHONPATH=core/python:python python3 tools/records_cases.py           # write them
    PYTHONPATH=core/python:python python3 tools/records_cases.py --check   # fail if one changed
"""

import json
import sys
from pathlib import Path

from base_node_blender import BnError, check_targets, parse
from base_node_blender._core import key, to_source
from base_node_blender.records import lower, module_types

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "conformance" / "records"
CASES = DIR / "cases.json"
FILENAME = "t.bn"
TARGETS = ("blender@4.5-lts", "blender@5.2-lts", "blender@5.3")


def source(entry):
    """A case's text, or a module's: written in the case, or the file of the repository it names."""
    return entry["text"] if "text" in entry else (ROOT / entry["file"]).read_text(encoding="utf-8")


def lowered(case):
    """(the case's lowered text, its errors as `line:col: message`)."""
    imported, callables = [], {}
    for name, module in case.get("modules", {}).items():
        m = lower(parse(source(module), f"{name}.bn"))
        imported.append(module_types(m))
        for g in m.graphs:
            callables[f"{name}::{key(g.name)}"] = callables[key(g.name)] = g
    diags = []
    try:
        file = parse(source(case), FILENAME)
    except BnError as e:
        raise SystemExit(f"{case['name']}: {e}") from e
    out = lower(file, FILENAME, diags, callables, imported, case.get("bundles", True))
    return to_source(out), [f"{d.line}:{d.col}: {d.message}" for d in diags]


def issues(case):
    """{target: the Issues of the case's text outside it, `graph what name line:col`}."""
    file = parse(source(case), FILENAME)
    return {t: [f"{i.graph} {i.what} {i.name} {i.line}:{i.col}" for i in check_targets(file, [t])] for t in TARGETS}


def main(check):
    data = json.loads(CASES.read_text(encoding="utf-8"))
    stale = []
    for case in data["cases"]:
        text, diagnostics = lowered(case)
        found = issues(case)
        path = DIR / f"{case['name']}.bn"
        if not path.is_file() or path.read_text(encoding="utf-8") != text or case.get("diagnostics") != diagnostics \
                or case.get("issues") != found:
            stale.append(case["name"])
            if not check:
                path.write_text(text, encoding="utf-8")
            case["diagnostics"], case["issues"] = diagnostics, found
    if check and stale:
        raise SystemExit(f"stale: {', '.join(stale)}; run tools/records_cases.py")
    if not check:
        CASES.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main("--check" in sys.argv[1:])
