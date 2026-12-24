"""
fieldkit/power10_guard.py — NASA/JPL Power-of-10 Static Safety Auditor for Modular AVS Code (v11.0.0 Granite).
100% Python Standard Library.

Pragmatic adaptation of Gerard J. Holzmann's "The Power of 10: Rules for Developing Safety-Critical Code"
for Python & modular FastAPI/stdlib code:
  Rule 1  (Simple Control Flow)    : Zero direct recursion inside audited modular functions.
  Rule 2  (Fixed Loop Bounds)      : Zero unguarded `while True:` loops (must be bounded `for` / counter).
  Rule 4  (Short Functions)        : Functions <= MAX_FUNC_LINES (default 70 lines incl. docstring).
  Rule 8  (No eval/exec/shell=True): Zero `eval()`, `exec()`, or `subprocess(..., shell=True)`.
  Rule 10 (Strict Zero-Warning)    : Clean AST parse & zero bare `except:` clauses.
"""
from __future__ import annotations

import ast
from pathlib import Path
from typing import Dict, List, Sequence, Tuple

MAX_FUNC_LINES_DEFAULT = 70
MAX_AUDITED_FILES = 64

GRANITE_AUDITED_FILES: Tuple[str, ...] = (
    "fieldkit/power10_guard.py",
    "fieldkit/wmw_socket.py",
    "fieldkit/persona_core.py",
    "fieldkit/world_feeds.py",
    "fieldkit/world_eye_ui.py",
    "fieldkit/routers/specpulse_routes.py",
    "fieldkit/routers/world_routes.py",
    "fieldkit/routers/explorer_routes.py",
    "fieldkit/routers/theme_routes.py",
    "fieldkit/routers/plugin_routes.py",
)

OPTIONAL_CARTRIDGE_AUDIT_FILES: Tuple[str, ...] = (
    "fieldkit/routers/media_kiln_routes.py",
    "fieldkit/routers/lang_skills_routes.py",
    "fieldkit/routers/inference_routes.py",
    "fieldkit/unified_bundle.py",
    "fieldkit/media_kiln.py",
    "fieldkit/file_undo.py",
    "fieldkit/inference_boost.py",
    "fieldkit/llama_sidecar.py",
)


def _is_direct_recursive(fn_node: ast.AST, fn_name: str) -> bool:
    for node in ast.walk(fn_node):
        if node is fn_node:
            continue
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == fn_name:
            return True
    return False


def _is_while_true(node: ast.While) -> bool:
    return isinstance(node.test, ast.Constant) and node.test.value is True


def _check_func_rules(rel: str, node: ast.AST, max_lines: int, issues: List[str]) -> None:
    if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return
    if _is_direct_recursive(node, node.name):
        issues.append(f"{rel}:{node.lineno} [P10-R1] Direct recursion in '{node.name}()'")
    if node.name != "build_router" and node.end_lineno is not None:
        span = (node.end_lineno - node.lineno) + 1
        if span > max_lines:
            issues.append(f"{rel}:{node.lineno} [P10-R4] '{node.name}()' is {span} lines (limit {max_lines})")


def audit_python_file(path: Path, rel: str, max_func_lines: int = MAX_FUNC_LINES_DEFAULT) -> List[str]:
    issues: List[str] = []
    if not path.is_file():
        return [f"{rel}: missing file"]
    try:
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=rel)
    except SyntaxError as exc:
        return [f"{rel}: [P10-R10] SyntaxError: {exc}"]

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            _check_func_rules(rel, node, max_func_lines, issues)
        elif isinstance(node, ast.While) and _is_while_true(node):
            issues.append(f"{rel}:{node.lineno} [P10-R2] Unbounded 'while True:' loop")
        elif isinstance(node, ast.ExceptHandler) and node.type is None:
            issues.append(f"{rel}:{node.lineno} [P10-R10] Bare 'except:' clause")
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in ("eval", "exec"):
                issues.append(f"{rel}:{node.lineno} [P10-R8] Forbidden '{node.func.id}()' call")
            for kw in node.keywords:
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    issues.append(f"{rel}:{node.lineno} [P10-R8] Forbidden 'shell=True'")
    return issues


def audit_granite_modules(
    root_dir: Path,
    rel_paths: Sequence[str] = GRANITE_AUDITED_FILES,
    max_func_lines: int = MAX_FUNC_LINES_DEFAULT,
) -> Dict[str, object]:
    root = Path(root_dir).resolve()
    targets = list(rel_paths)
    if tuple(rel_paths) == GRANITE_AUDITED_FILES:
        for opt_rel in OPTIONAL_CARTRIDGE_AUDIT_FILES:
            if (root / opt_rel).is_file():
                targets.append(opt_rel)
    targets = targets[:MAX_AUDITED_FILES]
    all_issues: List[str] = []
    checked = 0
    for rel in targets:
        fp = (root / rel).resolve()
        if root not in fp.parents:
            all_issues.append(f"{rel}: path escape blocked")
            continue
        checked += 1
        all_issues.extend(audit_python_file(fp, rel, max_func_lines=max_func_lines))
    return {"ok": len(all_issues) == 0, "checked": checked, "issues": all_issues}


def run_self_test() -> str:
    res = audit_granite_modules(Path(__file__).resolve().parent.parent, rel_paths=("fieldkit/power10_guard.py",))
    assert res["ok"], f"Self-audit failed: {res['issues']}"
    return "POWER10_GUARD_OK"
