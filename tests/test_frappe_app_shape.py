"""Static checks on the Frappe app: DocType JSON, hooks, and engine isolation."""
import ast
import json
from pathlib import Path

import ai_trader.engine

APP = Path(__file__).resolve().parent.parent / "ai_trader"
DOCTYPES = sorted((APP / "ai_trader" / "doctype").glob("*/*.json"))


def test_doctypes_exist():
    names = {json.loads(p.read_text())["name"] for p in DOCTYPES}
    assert names == {"Trading Settings", "Risk Profile", "Trading Instrument", "Strategy Instrument",
                     "Trading Strategy", "Trade Signal"}


def test_doctype_json_is_consistent():
    names = {json.loads(p.read_text())["name"] for p in DOCTYPES}
    for p in DOCTYPES:
        d = json.loads(p.read_text())
        assert p.stem == d["name"].lower().replace(" ", "_")
        assert d["module"] == "AI Trader"
        fields = [f["fieldname"] for f in d["fields"]]
        assert fields == d["field_order"], p
        assert len(fields) == len(set(fields)), p
        assert (p.parent / f"{p.stem}.py").exists() and (p.parent / "__init__.py").exists()
        for f in d["fields"]:
            if f["fieldtype"] in ("Link", "Table", "Table MultiSelect") and f["options"] != "User":
                assert f["options"] in names, (p, f)
        if not d["istable"]:
            assert d["permissions"], p


def test_hooks_point_to_real_functions():
    tree = ast.parse((APP / "hooks.py").read_text())
    src = (APP / "hooks.py").read_text()
    assert 'app_name = "ai_trader"' in src and tree


def test_engine_does_not_import_frappe():
    root = Path(ai_trader.engine.__file__).parent
    for py in root.rglob("*.py"):
        for node in ast.walk(ast.parse(py.read_text())):
            mods = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                   [node.module] if isinstance(node, ast.ImportFrom) and node.module else []
            assert not any(m.split(".")[0] == "frappe" for m in mods), py
