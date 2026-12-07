"""Quality gate for the course itself (this is what CI runs).

A tutorial repo can rot silently, so we test the *course*, not just the code:

  1. STRUCTURE   every module has a README; `exercises.py` / `solutions.py` / `test_exercises.py`
                 come as a set and expose the same public names.
  2. SOLUTIONS   with ACADEMY_SOLUTIONS=1 every test passes (the reference answers are correct).
  3. STUBS       with the learner's `exercises.py` every test FAILS (no exercise is pre-solved,
                 and no test passes by accident).
  4. LESSONS     every `lesson_*.py` script runs to completion in OFFLINE mode.
                 (Opt out with a line `# academy: skip-verify` in the first 10 lines.)
  5. DIAGRAMS    every animated SVG is up to date with its `diagrams.py` spec.
  6. LECTURES    every Markdown link / image resolves; every module README has visuals
                 (an animated SVG or a Mermaid diagram) and a "Checkpoint" section.

Run:  uv run python scripts/verify_course.py [--quick]     (--quick skips step 4)
"""

from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LESSON_ROOTS = [ROOT / "modules", ROOT / "engagements"]
failures: list[str] = []


def fail(msg: str) -> None:
    failures.append(msg)
    print(f"  FAIL  {msg}")


def public_names(path: Path) -> set[str]:
    tree = ast.parse(path.read_text())
    names: set[str] = set()
    for node in tree.body:
        is_def = isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        if is_def and not node.name.startswith("_"):
            names.add(node.name)
    return names


def check_structure() -> None:
    print("1/6 structure")
    for module in sorted((ROOT / "modules").iterdir()):
        if not module.is_dir() or module.name.startswith((".", "_")):
            continue
        if not (module / "README.md").exists():
            fail(f"{module.name}: missing README.md")
        has = {
            n: (module / n).exists() for n in ("exercises.py", "solutions.py", "test_exercises.py")
        }
        if any(has.values()) and not all(has.values()):
            fail(f"{module.name}: exercises/solutions/test_exercises must come together: {has}")
        if has["exercises.py"] and has["solutions.py"]:
            only_ex = public_names(module / "exercises.py") - public_names(module / "solutions.py")
            only_sol = public_names(module / "solutions.py") - public_names(module / "exercises.py")
            if only_ex or only_sol:
                fail(
                    f"{module.name}: public API differs (only in exercises: {sorted(only_ex)}, "
                    f"only in solutions: {sorted(only_sol)})"
                )


def run_pytest(env_extra: dict[str, str], paths: list[str]) -> tuple[int, ET.Element]:
    with tempfile.TemporaryDirectory() as tmp:
        xml_path = Path(tmp) / "report.xml"
        env = {**os.environ, **env_extra}
        proc = subprocess.run(
            [
                sys.executable,
                "-m",
                "pytest",
                *paths,
                "-q",
                "--no-header",
                "--tb=line",
                "-p",
                "no:cacheprovider",
                f"--junitxml={xml_path}",
            ],
            cwd=ROOT,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if not xml_path.exists():
            print(proc.stdout[-3000:], proc.stderr[-3000:])
            raise SystemExit("pytest produced no report (collection error?)")
        return proc.returncode, ET.parse(xml_path).getroot()


def testcases(root: ET.Element):
    for case in root.iter("testcase"):
        status = "passed"
        for child in case:
            if child.tag in ("failure", "error"):
                status = "failed"
            elif child.tag == "skipped":
                status = "skipped"
        yield f"{case.get('classname')}::{case.get('name')}", status


def check_solutions() -> None:
    print("2/6 solutions pass")
    code, report = run_pytest({"ACADEMY_SOLUTIONS": "1"}, ["modules", "engagements", "tests"])
    results = list(testcases(report))
    bad = [name for name, status in results if status == "failed"]
    for name in bad[:20]:
        fail(f"solution test failed: {name}")
    if code != 0 and not bad:
        fail(f"pytest (solutions) exited with {code}")
    print(
        f"  {sum(s == 'passed' for _, s in results)} passed, {len(bad)} failed, "
        f"{sum(s == 'skipped' for _, s in results)} skipped"
    )


def check_stubs_fail() -> None:
    print("3/6 stubs fail (nothing is pre-solved)")
    _, report = run_pytest({"ACADEMY_SOLUTIONS": "0"}, ["modules", "engagements"])
    results = list(testcases(report))
    passed = [name for name, status in results if status == "passed"]
    for name in passed[:30]:
        fail(f"passes with the unsolved stub (should fail until implemented): {name}")
    print(
        f"  {sum(s == 'failed' for _, s in results)} failing as expected, {len(passed)} unexpectedly passing"
    )


def check_lessons() -> None:
    print("4/6 lessons run offline")
    env = {**os.environ, "ACADEMY_MODE": "offline", "NO_COLOR": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    count = 0
    for base in LESSON_ROOTS:
        for script in sorted(base.rglob("lesson_*.py")):
            head = "\n".join(script.read_text().splitlines()[:10])
            if "academy: skip-verify" in head:
                print(f"  skip  {script.relative_to(ROOT)}")
                continue
            count += 1
            try:
                proc = subprocess.run(
                    [sys.executable, str(script)],
                    cwd=ROOT,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=120,
                    check=False,
                )
            except subprocess.TimeoutExpired:
                fail(f"{script.relative_to(ROOT)}: timed out after 120s")
                continue
            if proc.returncode != 0:
                tail = (proc.stderr or proc.stdout).strip().splitlines()[-3:]
                fail(f"{script.relative_to(ROOT)}: exit {proc.returncode}: {' | '.join(tail)}")
    print(f"  ran {count} lesson scripts")


LINK = re.compile(r"(!?)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^```.*?^```", re.S | re.M)
INLINE_CODE = re.compile(r"`[^`\n]+`")


def check_diagrams() -> None:
    print("5/6 diagrams are up to date")
    proc = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "build_diagrams.py"), "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    for line in proc.stdout.splitlines():
        if "FAIL" in line:
            fail(line.strip().removeprefix("FAIL").strip())
    if proc.returncode != 0 and "FAIL" not in proc.stdout:
        fail(f"build_diagrams.py --check crashed: {(proc.stderr or proc.stdout).strip()[-300:]}")
    print("  " + (proc.stdout.strip().splitlines() or ["(no output)"])[-1])


def check_lectures() -> None:
    print("6/6 lecture pages (links, images, visuals)")
    docs = [p for p in ROOT.rglob("*.md") if not {".venv", ".git", "node_modules"} & set(p.parts)]
    for md in docs:
        text = INLINE_CODE.sub("", FENCE.sub("", md.read_text()))  # ignore code samples
        for bang, target in LINK.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path = target.split("#")[0]
            if path and not (md.parent / path).exists():
                kind = "image" if bang else "link"
                fail(f"{md.relative_to(ROOT)}: broken {kind}: {target}")
    for module in sorted((ROOT / "modules").iterdir()):
        readme = module / "README.md"
        if not readme.exists():
            continue
        body = readme.read_text()
        if ".svg" not in body and "```mermaid" not in body:
            fail(f"{module.name}/README.md: no diagram -- add an animated SVG or a Mermaid block")
        if (module / "exercises.py").exists() and "Checkpoint" not in body:
            fail(f"{module.name}/README.md: missing a 'Checkpoint' section (quiz)")


def main() -> int:
    check_structure()
    check_solutions()
    check_stubs_fail()
    if "--quick" not in sys.argv:
        check_lessons()
    check_diagrams()
    check_lectures()
    print()
    if failures:
        print(f"{len(failures)} problem(s) found.")
        return 1
    print("All course checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
