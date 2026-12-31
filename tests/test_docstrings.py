"""Keep every function and method documented in the NumPy/SciPy docstring format."""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
PACKAGES = ("FoundationDesign", "foundation_utils")


def _functions():
    for path in sorted(p for name in PACKAGES for p in (ROOT / name).glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.FunctionDef):
                yield pytest.param(node, id=f"{path.stem}.{node.name}:{node.lineno}")


@pytest.mark.parametrize("node", _functions())
def test_numpy_docstring(node):
    doc = ast.get_docstring(node)
    assert doc, "missing docstring"
    arguments = [a.arg for a in node.args.args if a.arg != "self"]
    if arguments:
        assert "Parameters\n----------\n" in doc
    for argument in arguments:
        assert f"\n{argument} : " in doc, f"{argument} is not documented"
    nodes = list(ast.walk(node))
    if any(isinstance(n, ast.Return) and n.value is not None for n in nodes):
        assert "Returns\n-------\n" in doc
    if any(isinstance(n, ast.Raise) for n in nodes):
        assert "Raises\n------\n" in doc
