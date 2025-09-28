"""Dependency Guard (Task 13/20)

Purpose:
    Prevent new imports from deprecated top-level proxy modules (brain.py, memory.py, behavior.py,
    environment.py, saiga_backend.py) in project Python source outside explicitly allowed legacy zones.

Strategy:
    - Walk project tree (default root is project root or provided path)
    - Parse .py files (excluding virtual env, data, logs, backups, ontogen_env, tests allowlist if needed)
    - Use AST to collect 'import' and 'from ... import ...' statements
    - Flag occurrences where module name equals one of deprecated proxies WITHOUT being in allowlist paths
    - Exit code 1 if any violations found; prints structured report

Allowlist rationale:
    Some legacy tests or migration shims may still import proxies until full refactor completes.

Usage:
    python scripts/guards/dependency_guard.py  [--root .] [--fail-on warning|error]

Integration:
    Add to pre-commit or CI pipeline (GitHub Actions) before running tests.

Future extensions:
    - Enforce layering (no infra -> domain leakage) via configurable rules
    - Detect circular deps via import graph build
"""
from __future__ import annotations

import ast
import argparse
import sys
from pathlib import Path
from dataclasses import dataclass
from typing import List, Tuple

DEPRECATED_MODULES = {"brain", "memory", "behavior", "environment", "saiga_backend"}
# Files (relative paths) allowed to import deprecated proxies temporarily
ALLOWED_REL_PATH_PREFIXES = {
    # Top-level proxies themselves
    "brain.py",
    "memory.py",
    "behavior.py",
    "environment.py",
    "saiga_backend.py",
    # Specific legacy tests can be added here while migrating
    # "tests/legacy_compat/",
}

EXCLUDE_DIRS = {
    ".git", "ontogen_env", "__pycache__", "logs", "data", "backups", "lora_out", "lora_smoke_out"
}

@dataclass
class Violation:
    file: Path
    line: int
    imported: str
    statement: str


def is_allowed(path: Path) -> bool:
    rel = path.as_posix()
    for prefix in ALLOWED_REL_PATH_PREFIXES:
        if rel == prefix or rel.startswith(prefix.rstrip('/') + '/'):
            return True
    return False


def scan_file(path: Path) -> List[Violation]:
    try:
        source = path.read_text(encoding='utf-8')
    except Exception:
        return []
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError:
        return []
    violations: List[Violation] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split('.')[0]
                if root in DEPRECATED_MODULES and not is_allowed(path):
                    violations.append(Violation(path, node.lineno, root, f"import {alias.name}"))
        elif isinstance(node, ast.ImportFrom):
            # Skip relative imports (level>0) — they are already using local package path
            if node.level and node.level > 0:
                continue
            if node.module:
                root = node.module.split('.')[0]
                if root in DEPRECATED_MODULES and not is_allowed(path):
                    violations.append(Violation(path, node.lineno, root, f"from {node.module} import ..."))
    return violations


def iter_python_files(root: Path):
    for p in root.rglob('*.py'):
        if any(part in EXCLUDE_DIRS for part in p.parts):
            continue
        yield p


def main(argv: List[str]) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', default='.', help='Root path to scan')
    parser.add_argument('--fail-on', choices=['warning', 'error'], default='error',
                        help='Failure level: currently identical (placeholder for future severity)')
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    violations: List[Violation] = []
    for f in iter_python_files(root):
        violations.extend(scan_file(f))
    if violations:
        print("Dependency Guard Report:")
        for v in violations:
            rel = v.file.relative_to(root)
            print(f"  {rel}:{v.line}: forbidden import '{v.imported}' -> {v.statement}")
        print(f"Found {len(violations)} forbidden imports. Refactor to 'from src.core.*' or add temp allowlist entry.")
        return 1
    print("Dependency Guard: OK (no forbidden imports found)")
    return 0


if __name__ == '__main__':  # pragma: no cover
    sys.exit(main(sys.argv[1:]))
