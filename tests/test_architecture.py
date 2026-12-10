"""House-style rules from AGENTS.md, checked on every module under ``app/``."""

from __future__ import annotations

import ast
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"
MODULES = sorted(APP.rglob("*.py"))
DATA_LAYER = ("app.foundation.database_service", "app.foundation.common_service", "app.config")
SHARED = {"database_service", "common_service"}  # any service may import these, functions too
# defaults: world balance; main: the server; desktop: the same servers in a window (plan 21)
ROOT_FILES = {"__init__.py", "config.py", "defaults.py", "desktop.py", "main.py"}
GROUPS = {"foundation", "agent", "mind", "world", "sim", "fleet", "insight"}
# A group may import services of its own group and of the groups listed (downward only).
ALLOWED = {
    "foundation": {"foundation"},
    "agent": {"foundation", "agent"},
    "mind": {"foundation", "agent", "mind"},
    "world": {"foundation", "agent", "mind", "world"},
    "sim": {"foundation", "agent", "mind", "world", "sim"},
    "insight": {"foundation", "agent", "mind", "world", "sim", "insight"},
    "fleet": GROUPS,
}
MAX_LINES = 250


def _name(path: Path) -> str:
    parts = path.relative_to(APP.parent).with_suffix("").parts
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def _imports(tree: ast.Module) -> list[tuple[ast.stmt, str]]:
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            found.append((node, node.module))
        elif isinstance(node, ast.Import):
            found.extend((node, alias.name) for alias in node.names)
    return found


def _domain(module: str) -> str | None:
    parts = module.split(".")
    return parts[2] if len(parts) > 2 and parts[2].endswith("_service") else None


def _group(module: str) -> str | None:
    parts = module.split(".")
    return parts[1] if len(parts) > 1 and parts[1] in GROUPS else None


def _package(module: str) -> str:
    return ".".join(module.split(".")[:3])


def _has_all(tree: ast.Module) -> bool:
    return any(
        isinstance(n, ast.Assign)
        and any(isinstance(t, ast.Name) and t.id == "__all__" for t in n.targets)
        or isinstance(n, ast.AnnAssign)
        and getattr(n.target, "id", "") == "__all__"
        for n in tree.body
    )


def _violations() -> list[str]:
    problems: list[str] = []
    for path in MODULES:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        here, own_domain, own_group = _name(path), _domain(_name(path)), _group(_name(path))
        top_level = {id(node) for node in tree.body}
        if not _has_all(tree):
            problems.append(f"{here}: no __all__")
        if len(source.splitlines()) > MAX_LINES:
            problems.append(f"{here}: more than {MAX_LINES} lines")
        for node, target in _imports(tree):
            where = f"{here}:{node.lineno}"
            if id(node) not in top_level:
                problems.append(f"{where}: import inside a function or block ({target})")
            if not target.startswith("app."):
                continue
            other, other_group = _domain(target), _group(target)
            if here.startswith(DATA_LAYER) and other and other not in SHARED:
                if ".models" not in target:
                    problems.append(f"{where}: data layer imports a service ({target})")
            if not here.startswith("app.api") and here != "app.main":
                if target.startswith(("app.api", "app.main", "app.web")):
                    problems.append(f"{where}: upward import of the API layer ({target})")
            if own_group and other_group and other_group not in ALLOWED[own_group]:
                problems.append(f"{where}: {own_group} imports upward from {other_group}")
            if other and other != own_domain and ".functions" in target and other not in SHARED:
                problems.append(f"{where}: imports another domain's functions ({target})")
            if here.endswith(".service") and isinstance(node, ast.ImportFrom):
                if target.startswith(f"{_package(here)}.functions."):
                    problems.append(f"{where}: facade imports a function symbol ({target})")
    return problems


def test_architecture_has_no_upward_or_function_level_imports():
    assert _violations() == []


def test_only_config_defaults_and_main_live_at_the_root_of_app():
    loose = sorted(p.name for p in APP.glob("*.py") if p.name not in ROOT_FILES)
    assert loose == []


def test_every_service_lives_in_a_group_folder():
    services = {p.relative_to(APP).parts for p in APP.glob("**/*_service") if p.is_dir()}
    assert services and all(len(parts) == 2 and parts[0] in GROUPS for parts in services)
