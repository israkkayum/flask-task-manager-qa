"""Execute every suite, preserve failures, and aggregate authentic evidence."""
import argparse
import ast
from collections import Counter
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from qa_support import META, source_dir, sha256

SUITES = ["unit", "api", "integration", "selenium", "playwright", "non_functional"]


def inventory():
    records = []
    for suite in SUITES:
        folder = ROOT / (suite if suite == "non_functional" else "tests/" + suite)
        for path in sorted(folder.glob("test_*.py")):
            tree = ast.parse(path.read_text())
            for node in tree.body:
                if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
                    continue
                marks = {}
                for decorator in node.decorator_list:
                    if isinstance(decorator, ast.Call) and isinstance(decorator.func, ast.Attribute) and decorator.args:
                        marks[decorator.func.attr] = ast.literal_eval(decorator.args[0])
                doc = ast.get_docstring(node) or ""
                records.append({"id": marks["case"], "suite": suite, "requirement": doc.split(":", 1)[0], "objective_expected": doc.split(":", 1)[-1].strip(), "defect": marks.get("defect"), "attribute": marks.get("attribute"), "file": str(path.relative_to(ROOT)), "function": node.name})
    assert len({r["id"] for r in records}) == len(records), "Duplicate test IDs"
    return records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", help="New directory name; existing runs are never overwritten")
    args = parser.parse_args()
    stamp = datetime.now(ZoneInfo("Asia/Dhaka"))
    run_id = args.run_id or stamp.strftime("%Y%m%d-%H%M%S")
    if Path(run_id).name != run_id:
        parser.error("run-id must be a directory name")
    output = ROOT / "test-results" / run_id
    output.mkdir(parents=True, exist_ok=False)
    source = source_dir()
    catalogue = inventory()
    suite_results = []
    for suite in SUITES:
        target = output / suite
        target.mkdir()
        test_path = suite if suite == "non_functional" else "tests/" + suite
        command = [sys.executable, "-m", "pytest", test_path, "-v", "--tb=short", f"--junitxml={target / 'junit.xml'}"]
        if suite == "unit":
            command += ["--cov=services", "--cov=models", "--cov=routes", "--cov-branch", f"--cov-report=json:{target / 'coverage.json'}", f"--cov-report=html:{target / 'coverage-html'}", "--cov-report=term-missing"]
        env = {**os.environ, "SQA_RUN_DIR": str(target), "COVERAGE_FILE": str(target / ".coverage"), "SQA_APP_DIR": str(source)}
        print(f"\nRunning {suite} ...", flush=True)
        completed = subprocess.run(command, cwd=ROOT, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        (target / "execution.log").write_text(completed.stdout)
        print("\n".join(completed.stdout.splitlines()[-4:]), flush=True)
        outcome_file = target / "outcomes.json"
        data = json.loads(outcome_file.read_text()) if outcome_file.exists() else {"tests": [], "infrastructure_error": completed.stdout}
        suite_results.append({"suite": suite, "command": ["python" if i == 0 else part.replace(str(ROOT), ".") for i, part in enumerate(command)], "exit_code": completed.returncode, **data})
    by_id = {t["id"]: t for suite in suite_results for t in suite["tests"]}
    tests = [{**case, **by_id.get(case["id"], {"status": "Not run", "detail": "Suite did not produce an outcome"})} for case in catalogue]
    counts = Counter(t["status"] for t in tests)
    executed = counts["Pass"] + counts["Fail"]
    summary = {
        "run_id": run_id, "started_dhaka": stamp.isoformat(), "finished_dhaka": datetime.now(ZoneInfo("Asia/Dhaka")).isoformat(),
        "application": META, "planned": len(tests), "executed": executed,
        "passed": counts["Pass"], "failed": counts["Fail"], "blocked": counts["Blocked"], "not_run": counts["Not run"],
        "execution_rate": 100 * executed / len(tests), "pass_rate": 100 * counts["Pass"] / executed if executed else None,
        "source_hashes": {str(p.relative_to(source)): sha256(p) for p in sorted(source.rglob("*")) if p.is_file() and ".git" not in p.parts and p.suffix in {".py", ".html", ".txt", ".md"}},
        "qa_code_hashes": {str(p.relative_to(ROOT)): sha256(p) for p in sorted(ROOT.rglob("*.py")) if not any(part.startswith(".") for part in p.relative_to(ROOT).parts)},
        "tests": tests, "suites": suite_results,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (ROOT / "test-results" / "latest.json").write_text(json.dumps({"run_id": run_id}, indent=2) + "\n")
    print(f"Run {run_id}: {len(tests)} planned, {counts['Pass']} passed, {counts['Fail']} failed, {counts['Blocked']} blocked, {counts['Not run']} not run.")
    return 1 if counts["Fail"] or counts["Blocked"] or counts["Not run"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
