"""The design rules in documentation/architecture/system-design.md, checked on every run."""
import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LAYERS = {"common", "integrations", "permissions", "middleware", "apps", "tasks", "api", "config"}
# What a layer may use. Dependencies point towards business rules and never back out to the web or the job runner.
ALLOWED = {
    "common": set(),
    "integrations": set(),
    "middleware": set(),
    "permissions": {"apps"},
    "apps": {"common", "integrations"},
    "tasks": {"common", "apps"},
    "api": {"common", "integrations", "permissions", "apps"},
}


def unit(module):
    """apps.<name> for a domain, otherwise the layer."""
    parts = module.split(".")
    return ".".join(parts[:2]) if parts[0] == "apps" and len(parts) > 1 else parts[0]


def dependencies():
    """(importing unit, imported unit, file) for every import, including those inside functions."""
    found = set()
    for path in ROOT.rglob("*.py"):
        parts = path.relative_to(ROOT).with_suffix("").parts
        if parts[0] not in LAYERS or "migrations" in parts:
            continue
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom) and node.module and not node.level:
                names = [f"apps.{a.name}" for a in node.names] if node.module == "apps" else [node.module]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            else:
                continue
            found |= {(unit(".".join(parts)), unit(name), "/".join(parts)) for name in names
                      if name.split(".")[0] in LAYERS and unit(name) != unit(".".join(parts))}
    return found


def test_layers_only_depend_inwards():
    wrong = [f"{file} imports {target}" for source, target, file in dependencies()
             if source != "config" and source.split(".")[0] != target.split(".")[0]
             and target.split(".")[0] not in ALLOWED[source.split(".")[0]]]
    assert not wrong, "\n".join(sorted(wrong))


def test_domains_have_no_circular_dependencies():
    graph = {}
    for source, target, _ in dependencies():
        if source.startswith("apps.") and target.startswith("apps."):
            graph.setdefault(source, set()).add(target)

    def visit(node, trail):
        if node in trail:
            pytest.fail("Circular dependency: " + " -> ".join([*trail[trail.index(node):], node]))
        for target in sorted(graph.get(node, ())):
            visit(target, [*trail, node])
    for node in sorted(graph):
        visit(node, [])


def test_the_scan_sees_real_dependencies():
    assert ("apps.registrations", "integrations") in {d[:2] for d in dependencies()}
