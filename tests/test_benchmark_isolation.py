"""The benchmark (other managers' picks and results) is monitoring only:
players are judged on underlying performance, never on what other managers
own, buy or captain. No decision code or decision agent may read it."""

from __future__ import annotations

import ast
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BENCHMARK_MODULES = {"benchmark", "benchmark_report"}
ALLOWED_IMPORTERS = {"__main__", *BENCHMARK_MODULES}
DECISION_AGENTS = (
    "data-collector", "fixture-analyst", "player-analyst", "squad-optimizer",
    "red-team-reviewer", "finalizer", "plan-builder", "team-executor",
    "late-prep", "late-check",
)


def _imported_fpl_modules(path: Path) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.ImportFrom) and node.module:
            if node.module == "fpl":
                names.update(alias.name for alias in node.names)
            elif node.module.startswith("fpl."):
                names.add(node.module.split(".")[1])
        elif isinstance(node, ast.Import):
            names.update(a.name.split(".")[1] for a in node.names if a.name.startswith("fpl."))
    return names


def test_only_the_cli_and_the_benchmark_itself_import_the_benchmark():
    offenders = [
        path.name for path in sorted((REPO / "fpl").glob("*.py"))
        if path.stem not in ALLOWED_IMPORTERS
        and _imported_fpl_modules(path) & BENCHMARK_MODULES
    ]
    assert offenders == []


def test_no_other_module_mentions_the_benchmark():
    offenders = [
        path.name for path in sorted((REPO / "fpl").glob("*.py"))
        if path.stem not in ALLOWED_IMPORTERS
        and "benchmark" in path.read_text(encoding="utf-8").lower()
    ]
    assert offenders == []


def test_no_decision_agent_mentions_the_benchmark():
    offenders = [
        name for name in DECISION_AGENTS
        if "benchmark" in (REPO / "agents" / f"{name}.md").read_text(encoding="utf-8").lower()
    ]
    assert offenders == []


def test_only_the_cli_imports_the_cup_report():
    offenders = [
        path.name for path in sorted((REPO / "fpl").glob("*.py"))
        if path.stem not in {"__main__", "cup"} and "cup" in _imported_fpl_modules(path)
    ]
    assert offenders == []


def test_no_decision_agent_mentions_the_cup_report():
    offenders = [
        (name, term) for name in (*DECISION_AGENTS, "retro-analyst")
        for term in ("fpl cup", "data/cup", "cup.json")
        if term in (REPO / "agents" / f"{name}.md").read_text(encoding="utf-8").lower()
    ]
    assert offenders == []
