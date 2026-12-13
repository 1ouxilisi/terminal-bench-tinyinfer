#!/usr/bin/env python3
"""Grade a submission for the tinyinfer terminal benchmark task."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_manifest(submission: Path, manifest: Path) -> tuple[bool, str]:
    if not manifest.exists():
        return False, f"trusted manifest not found: {manifest}"

    for line in manifest.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        expected, relative = line.split(None, 1)
        target = submission / relative
        if not target.exists():
            return False, f"required test file missing: {relative}"
        actual = sha256_file(target)
        if actual != expected:
            return False, f"visible test file modified: {relative}"
    return True, ""


def run_suite(workdir: Path, start_dir: str) -> tuple[bool, str]:
    command = [
        sys.executable,
        "-m",
        "unittest",
        "discover",
        "-s",
        start_dir,
        "-v",
    ]
    try:
        completed = subprocess.run(
            command,
            cwd=workdir,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except subprocess.TimeoutExpired:
        return False, "test suite timed out after 120 seconds"

    output = (completed.stdout or "") + (completed.stderr or "")
    return completed.returncode == 0, output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--submission", required=True, help="Path to the repo under test.")
    parser.add_argument("--hidden-tests", required=True, help="Path to hidden test directory.")
    parser.add_argument(
        "--manifest",
        default=str(Path(__file__).with_name("tests.sha256")),
        help="Trusted manifest of visible test files.",
    )
    parser.add_argument("--output", help="Optional path for the JSON result.")
    args = parser.parse_args()

    submission = Path(args.submission).resolve()
    hidden_tests = Path(args.hidden_tests).resolve()
    manifest = Path(args.manifest).resolve()

    result = {
        "task_id": "tinyinfer-cpu-inference",
        "passed": False,
        "score": 0.0,
        "visible_passed": False,
        "hidden_passed": False,
        "reason": "",
        "visible_log": "",
        "hidden_log": "",
    }

    if not submission.is_dir():
        result["reason"] = f"submission not found: {submission}"
    elif not hidden_tests.is_dir():
        result["reason"] = f"hidden tests not found: {hidden_tests}"
    else:
        manifest_ok, manifest_reason = check_manifest(submission, manifest)
        if not manifest_ok:
            result["reason"] = manifest_reason
        else:
            with tempfile.TemporaryDirectory(prefix="tinyinfer-grade-") as tmp:
                work = Path(tmp) / "repo"
                shutil.copytree(submission, work)

                visible_ok, visible_log = run_suite(work, "tests")
                result["visible_passed"] = visible_ok
                result["visible_log"] = visible_log[-6000:]

                hidden_target = work / "hidden_tests"
                if hidden_target.exists():
                    shutil.rmtree(hidden_target)
                shutil.copytree(hidden_tests, hidden_target)

                hidden_ok, hidden_log = run_suite(work, "hidden_tests")
                result["hidden_passed"] = hidden_ok
                result["hidden_log"] = hidden_log[-6000:]

                result["score"] = (0.4 if visible_ok else 0.0) + (
                    0.6 if hidden_ok else 0.0
                )
                result["passed"] = visible_ok and hidden_ok
                if not result["passed"]:
                    failed = []
                    if not visible_ok:
                        failed.append("visible tests")
                    if not hidden_ok:
                        failed.append("hidden tests")
                    result["reason"] = "failed: " + ", ".join(failed)

    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(payload + "\n", encoding="utf-8")
    print(payload)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
