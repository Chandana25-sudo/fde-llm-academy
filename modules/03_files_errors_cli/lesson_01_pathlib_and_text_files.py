"""Lesson 1 -- pathlib and text files: paths are objects, not strings.

    uv run python modules/03_files_errors_cli/lesson_01_pathlib_and_text_files.py

Everything happens inside a temporary folder that is deleted at the end.
"""

import tempfile
from pathlib import Path

from academy.runner import header, note, run, step


def main() -> None:
    header(
        "Lesson 1 - pathlib and text files",
        "Node: path.join + fs.readFileSync. Python: Path and its methods.",
    )

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)

        step("Build paths with / (no string concatenation, no os.sep worries)")
        report = root / "reports" / "2026" / "summary.txt"
        print("  name  :", report.name, "   stem:", report.stem, "   suffix:", report.suffix)
        print(
            "  parent:",
            report.parent.relative_to(root),
            "   parts:",
            report.relative_to(root).parts,
        )
        print(
            "  swap  :", report.with_suffix(".json").name, "   ", report.with_name("notes.md").name
        )
        note(
            "TS: path.join(root, 'reports', 'summary.txt'), path.basename, path.extname, path.dirname."
        )

        step("Create folders and write text (always say the encoding)")
        report.parent.mkdir(parents=True, exist_ok=True)  # mkdir -p
        written = report.write_text(
            "Acme renewals\nGlobex onboarding\n\nInitech churn risk\n", encoding="utf-8"
        )
        print("  wrote", written, "characters to", report.relative_to(root))
        print(
            "  exists:",
            report.exists(),
            "  is_file:",
            report.is_file(),
            "  size:",
            report.stat().st_size,
            "bytes",
        )
        note(
            "Without encoding=, Python uses the OS default (cp1252 on some Windows machines). Be explicit."
        )

        step("Read the whole file, or stream it line by line")
        text = report.read_text(encoding="utf-8")
        print("  read_text lines :", text.splitlines())
        with report.open(encoding="utf-8") as handle:  # lazy: one line at a time, constant memory
            for number, line in enumerate(handle, start=1):
                print(f"  {number}: {line.rstrip()!r}")
        note("`with` closes the file even if the loop raises. Use it for every open().")

        step("Find files: glob, rglob, iterdir")
        (root / "reports" / "notes.txt").write_text("hi", encoding="utf-8")
        (root / "data.csv").write_text("a,b\n", encoding="utf-8")
        found = sorted(p.relative_to(root).as_posix() for p in root.rglob("*.txt"))
        print("  rglob('*.txt') :", found)
        print("  top level      :", sorted(p.name for p in root.iterdir()))

        step("What goes wrong: missing files, folders, wrong encodings")
        accented = root / "accented.txt"
        accented.write_text("café", encoding="utf-8")
        mistakes = {
            "read a missing file": lambda: (root / "nope.txt").read_text(encoding="utf-8"),
            "read a folder": lambda: root.read_text(encoding="utf-8"),
            "read UTF-8 as ASCII": lambda: accented.read_text(encoding="ascii"),
        }
        for attempt, action in mistakes.items():
            try:
                action()
            except (OSError, UnicodeDecodeError) as exc:
                print(f"  {attempt:<22} -> {type(exc).__name__}")
        note("FileNotFoundError, IsADirectoryError and PermissionError are all OSError subclasses.")

    print("\n  temp folder is gone:", not root.exists())


if __name__ == "__main__":
    run(main)
