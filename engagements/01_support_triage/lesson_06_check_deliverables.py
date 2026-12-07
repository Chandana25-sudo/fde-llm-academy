"""Lesson 6 -- stage 7: how finished are your deliverables?

    uv run python engagements/01_support_triage/lesson_06_check_deliverables.py

Runs exercise 16 (``deliverable_gaps``) from ``solutions.py`` over the four Markdown files in
``deliverables/``. Run it again as you fill them in, until every file says READY TO HAND OVER.
Offline and free: it only reads files.
"""

from pathlib import Path

import solutions as impl

from academy.runner import header, note, step

DELIVERABLES = Path(__file__).resolve().parent / "deliverables"
REQUIRED = {
    "scope-one-pager.md": [
        "Problem",
        "Users and workflow",
        "In scope",
        "Out of scope",
        "Success metrics",
        "Assumptions and dependencies",
        "Risks",
        "Timeline and sign-off",
    ],
    "runbook.md": [
        "Overview",
        "Architecture",
        "Configuration and secrets",
        "Deploy and rollback",
        "Monitoring and alerts",
        "Common failures",
        "Changing the prompt or the model",
        "Data handling",
        "Contacts and escalation",
    ],
    "handoff-checklist.md": [
        "Code and repository",
        "Evals and quality",
        "Operations",
        "Security and data",
        "People",
        "Sign-off",
    ],
    "journal.md": [
        "Discovery",
        "Scope decisions",
        "Model and prompt decisions",
        "Evaluation decisions",
        "Guardrail decisions",
        "Cost and latency decisions",
        "Rollout decisions",
        "What I would do differently",
    ],
}


def main() -> None:
    header("Lesson 6 - Deliverables check", "Which parts of your deliverables are still open?")
    ready = 0
    for name, headings in REQUIRED.items():
        step(name)
        gaps = impl.deliverable_gaps((DELIVERABLES / name).read_text(encoding="utf-8"), headings)
        if not gaps:
            print("  READY TO HAND OVER")
            ready += 1
            continue
        print(f"  {len(gaps)} open item(s); the first few:")
        for gap in gaps[:4]:
            print(f"    - {gap}")
    print(f"\n{ready} of {len(REQUIRED)} deliverables are ready.")
    note("The shipped files are templates, so 0 of 4 is correct today. Fill them in as you build.")


if __name__ == "__main__":
    main()
