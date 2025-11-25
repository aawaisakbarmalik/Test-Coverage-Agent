from __future__ import annotations

import os
import sys
import json
import uuid
import shutil
import zipfile
import tempfile
import subprocess
from datetime import datetime, timezone
from typing import Dict, Any, Tuple, List, Optional

import ast
from git import Repo

# In-memory task registry
TASKS: Dict[str, Dict[str, Any]] = {}


# ---------- helpers ----------

def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def _safe_copytree(src: str, dst: str) -> None:
    if not os.path.exists(src):
        raise FileNotFoundError(f"source path not found: {src}")
    shutil.copytree(src, dst, dirs_exist_ok=False)


def _clone_git(url: str, branch: Optional[str], dest: str) -> None:
    Repo.clone_from(url, dest, branch=branch or "main", depth=1)


def _extract_zip(path: str, dest: str) -> None:
    if not os.path.exists(path):
        raise FileNotFoundError(f"zip path not found: {path}")
    with zipfile.ZipFile(path, "r") as z:
        z.extractall(dest)


def _run_pytest_with_coverage(repo_dir: str) -> subprocess.CompletedProcess:
    # Run with the same interpreter to avoid PATH issues on Windows
    proc = subprocess.run(
        [sys.executable, "-m", "coverage", "run", "-m", "pytest", "-q"],
        cwd=repo_dir,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        [sys.executable, "-m", "coverage", "json", "-o", "coverage.json"],
        cwd=repo_dir,
        capture_output=True,
        text=True,
    )
    return proc


def _parse_coverage_json(path: str) -> Tuple[Optional[float], List[Dict[str, Any]]]:
    """Return (overall_ratio, per_file[]) from coverage.py JSON."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    totals = data.get("totals") or {}
    files = data.get("files") or {}

    # Per-file entries with coverage ratio and missing lines
    per_file: List[Dict[str, Any]] = []
    total_num = 0
    total_cov = 0

    for fpath, info in files.items():
        summary = info.get("summary") or {}
        num = summary.get("num_statements")
        if num is None:
            num = summary.get("num_lines", 0)  # fallback
        covered = summary.get("covered_lines", 0) or 0
        cov = (covered / num) if num else 0.0

        total_num += (num or 0)
        total_cov += covered

        per_file.append(
            {
                "path": fpath.replace("\\", "/"),
                "coverage": cov,
                "missing_lines": info.get("missing_lines", []) or [],
                "executed_lines": info.get("executed_lines", []) or [],
            }
        )

    # Prefer top-level totals if they look valid; otherwise compute from per-file
    overall: Optional[float]
    if totals and (totals.get("num_lines") or totals.get("num_statements")):
        num_lines = totals.get("num_lines") or totals.get("num_statements") or 0
        covered_lines = totals.get("covered_lines", 0) or 0
        overall = (covered_lines / num_lines) if num_lines else None
    else:
        overall = (total_cov / total_num) if total_num else None

    return overall, per_file


# ---------- suggestions ----------

def _py_functions_in_file(file_path: str) -> List[Dict[str, Any]]:
    """Return [{'name': str, 'lineno': int, 'endlineno': int, 'args': [str]}] for a .py file."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            src = f.read()
    except Exception:
        return []
    try:
        tree = ast.parse(src, filename=file_path)
    except Exception:
        return []
    functions: List[Dict[str, Any]] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            end = max([getattr(n, "lineno", node.lineno) for n in ast.walk(node)], default=node.lineno)
            args = [a.arg for a in node.args.args]
            functions.append({"name": node.name, "lineno": node.lineno, "endlineno": end, "args": args})
    return functions


def _func_for_line(funcs: List[Dict[str, Any]], line: int) -> Optional[Dict[str, Any]]:
    for f in funcs:
        if f["lineno"] <= line <= f["endlineno"]:
            return f
    return None


def _suggest_tests(repo_dir: str, per_file: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Heuristic suggestions:
    - For each uncovered line, create a simple pytest skeleton targeting the function containing it.
    - If everything is covered, produce a few edge-case suggestions for simple arithmetic/string functions.
    """
    suggestions: List[Dict[str, Any]] = []
    any_missing = any(f["missing_lines"] for f in per_file)

    for entry in per_file:
        path = entry["path"].replace("/", os.sep)
        abs_path = os.path.join(repo_dir, path)
        if not abs_path.endswith(".py"):
            continue
        funcs = _py_functions_in_file(abs_path)

        if entry["missing_lines"]:
            for ml in sorted(set(entry["missing_lines"]))[:5]:  # cap per file
                target = _func_for_line(funcs, ml)
                func_name = target["name"] if target else "unknown"
                test_name = f"test_{os.path.splitext(os.path.basename(path))[0]}_{func_name}_line_{ml}"
                template = (
                    f"def {test_name}():\n"
                    f"    from {os.path.splitext(os.path.basename(path))[0]} import {func_name}\n"
                    f"    # TODO: call {func_name}(...) to execute line {ml}\n"
                    f"    assert True\n"
                )
                suggestions.append({
                    "id": str(uuid.uuid4()),
                    "target": f"{path}::{func_name}",
                    "description": f"Cover line {ml} in {path} ({func_name})",
                    "test_template": template,
                    "priority": "high"
                })

    # If fully covered, still suggest a couple of edge cases for public functions
    if not any_missing:
        for entry in per_file:
            path = entry["path"].replace("/", os.sep)
            if not path.endswith(".py") or os.path.basename(path).startswith("test_"):
                continue
            abs_path = os.path.join(repo_dir, path)
            funcs = _py_functions_in_file(abs_path)
            for f in funcs[:2]:  # keep it small
                base = os.path.splitext(os.path.basename(path))[0]
                fn = f["name"]
                test_name = f"test_{base}_{fn}_edge_cases"
                template = (
                    f"def {test_name}():\n"
                    f"    from {base} import {fn}\n"
                    f"    # Edge cases suggested automatically\n"
                    f"    # Example numeric edges\n"
                    f"    try:\n"
                    f"        {fn}(0, 0)\n"
                    f"        {fn}(-1, 5)\n"
                    f"        {fn}(999999, 1)\n"
                    f"    except TypeError:\n"
                    f"        # adjust arguments if function signature differs\n"
                    f"        pass\n"
                )
                suggestions.append({
                    "id": str(uuid.uuid4()),
                    "target": f"{path}::{fn}",
                    "description": f"Edge-case tests for {fn} in {path}",
                    "test_template": template,
                    "priority": "medium"
                })
                if len(suggestions) >= 5:
                    break
            if len(suggestions) >= 5:
                break

    return suggestions


def _build_task_response(
    assignment: Dict[str, Any],
    *,
    success: bool,
    results: Optional[Dict[str, Any]] = None,
    errors: Optional[str] = None,
) -> Dict[str, Any]:
    return {
        "message_id": str(uuid.uuid4()),
        "version": assignment.get("version", "1.0"),
        "sender": "worker",
        "recipient": "supervisor",
        "type": "task_response",
        "related_message_id": assignment.get("message_id"),
        "status": "success" if success else "failed",
        "task": assignment.get("task"),
        "results": results,
        "errors": errors,
        "timestamp": _utcnow(),
    }


# ---------- worker entry ----------

def start_worker_sync(task_id: str, payload: Dict[str, Any]) -> None:
    record = TASKS.get(task_id)
    if not record:
        return

    record["status"] = "running"
    assignment = record["assignment"]

    tmp = tempfile.mkdtemp(prefix="tca_")
    repo_dir = os.path.join(tmp, "repo")

    try:
        input_type = payload.get("input_type")
        url_or_path = payload.get("url_or_path")
        branch = payload.get("branch")

        if input_type == "git":
            _clone_git(url_or_path, branch, repo_dir)
        elif input_type == "zip":
            os.makedirs(repo_dir, exist_ok=True)
            _extract_zip(url_or_path, repo_dir)
        elif input_type == "files":
            _safe_copytree(url_or_path, repo_dir)
        else:
            raise RuntimeError(f"unsupported input_type: {input_type}")

        proc = _run_pytest_with_coverage(repo_dir)
        cov_json = os.path.join(repo_dir, "coverage.json")

        if not os.path.exists(cov_json):
            res = {
                "summary": {
                    "note": "coverage.json not produced (no tests or failures).",
                    "pytest_returncode": proc.returncode,
                    "pytest_stdout": proc.stdout,
                    "pytest_stderr": proc.stderr,
                }
            }
            record["status"] = "finished"
            record["result"] = _build_task_response(
                assignment, success=False, results=res, errors="coverage json missing"
            )
            return

        overall, per_file = _parse_coverage_json(cov_json)
        suggestions = _suggest_tests(repo_dir, per_file)

        results = {
            "summary": {
                "overall_coverage": overall,
                "total_files": len(per_file),
                "message": "Test Coverage Agent – ensures critical paths are tested and proposes new tests.",
            },
            "coverage_by_file": per_file,
            "suggested_tests": suggestions,
            "artifacts": [{"type": "coverage_report", "format": "json", "path": cov_json}],
        }

        record["status"] = "finished"
        record["result"] = _build_task_response(assignment, success=True, results=results)

    except Exception as e:
        record["status"] = "failed"
        record["result"] = _build_task_response(
            assignment, success=False, results=None, errors=str(e)
        )
    finally:
        # keep tmp for inspection (flip to cleanup if desired)
        pass
