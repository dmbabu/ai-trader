"""The risk package must not depend on AI code, LLM clients, or the broker."""
import ast
from pathlib import Path

import ai_trader.engine.risk

FORBIDDEN = ("ai_trader.engine.ai", "ai_trader.ai", "ai_trader.api", "frappe", "anthropic", "openai", "ib_async")


def test_risk_package_has_no_forbidden_imports():
    root = Path(ai_trader.engine.risk.__file__).parent
    offenders = []
    for py in root.rglob("*.py"):
        for node in ast.walk(ast.parse(py.read_text())):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            offenders += [f"{py.name}: {n}" for n in names if n.startswith(FORBIDDEN)]
    assert not offenders, offenders
