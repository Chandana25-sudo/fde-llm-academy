"""Lesson 4 -- the artefacts around the code: the Dockerfile, sticky canaries, a rollout decision.

    uv run python modules/14_serving_and_deploy/lesson_04_deploy_and_rollout.py

Nothing here builds an image or starts a server (docker is never run in this course). We READ
the Dockerfile like a reviewer would, then see why rollouts need hashing instead of dice.
"""

import hashlib
import random
from pathlib import Path

from academy.runner import console, header, note, run, show, step

DOCKERFILE = Path(__file__).parent / "deploy" / "Dockerfile"

WHY = {
    "FROM": "base image; a pinned tag, and a throw-away 'builder' stage plus a small 'runtime' stage",
    "COPY": "copy files in; dependency manifests first so the install layer caches",
    "ENV": "environment for the build or the process (never secrets)",
    "WORKDIR": "where the following instructions run",
    "RUN": "execute at build time and bake the result into a layer",
    "USER": "drop root: from here on the container runs unprivileged",
    "EXPOSE": "documentation only: the port the app listens on",
    "HEALTHCHECK": "how the platform asks 'are you alive?'",
    "CMD": "what the container runs when it starts",
}

BAD_DOCKERFILE = """\
FROM python
ENV ANTHROPIC_API_KEY=sk-ant-this-is-baked-into-every-layer
COPY . .
RUN pip install -r requirements.txt
CMD uvicorn app:app --reload --host 0.0.0.0
"""


def bucket(user_id: str, salt: str = "") -> int:
    """A stable number 0..99 for this user (the idea behind exercise 8)."""
    return int(hashlib.sha256(f"{salt}:{user_id}".encode()).hexdigest()[:8], 16) % 100


def main() -> None:
    header(
        "Lesson 4 - Deploy and rollout",
        "Read a Dockerfile, bucket users, decide whether to promote.",
    )

    step("Read deploy/Dockerfile: one line of 'why' per instruction")
    seen: set[str] = set()
    for line in DOCKERFILE.read_text().splitlines():
        word = line.split(" ", 1)[0]
        if word in WHY and word not in seen and not line.startswith(" "):
            seen.add(word)
            console.print(f"  [bold cyan]{word:<12}[/] {WHY[word]}")
    note(
        "README section 9 explains every single line. The multi-stage build keeps compilers out of production."
    )

    step("Spot the problems in this Dockerfile (a customer sent it to you)")
    console.print(BAD_DOCKERFILE)
    note(
        "Unpinned base, a key baked into the image, COPY . . before installing, root user, --reload,"
    )
    note("no HEALTHCHECK. Exercise 7 builds lint_dockerfile() to find all of these automatically.")

    step("Why canaries need hashing: dice give one user two different versions")
    dice = random.Random(7)
    flips = ["new" if dice.random() < 0.5 else "old" for _ in range(10)]
    show("one user, 10 requests, random.random() < 0.5", flips)
    stable = ["new" if bucket("user-42") < 50 else "old" for _ in range(10)]
    show("same user, hashed bucket < 50", stable)
    note(
        "With dice the user flips between versions on each refresh, and you cannot interpret the metrics."
    )

    step("Hashing is uniform, and widening the canary keeps the first cohort")
    users = [f"user-{i}" for i in range(2000)]
    five = {u for u in users if bucket(u) < 5}
    twenty_five = {u for u in users if bucket(u) < 25}
    show("users in the 5% canary (of 2000)", len(five))
    show("users in the 25% canary", len(twenty_five))
    show("everyone in the 5% is still in the 25%", five <= twenty_five)
    different = {u for u in users if bucket(u, salt="new-prompt") < 5}
    show("a different salt picks a different 5%", different != five)

    step("The rollout decision, from numbers")
    baseline = (10_000, 100)  # requests, errors
    for label, canary in (("healthy", (500, 6)), ("sick", (500, 25)), ("too early", (40, 3))):
        rate_b, rate_c = baseline[1] / baseline[0], canary[1] / canary[0]
        if canary[0] < 200:
            verdict = "hold"
        elif rate_c > max(rate_b * 2, rate_b + 0.01):
            verdict = "rollback"
        else:
            verdict = "promote"
        console.print(
            f"  {label:<10} baseline {rate_b:.1%}  canary {rate_c:.1%}  ->  [bold]{verdict}[/]"
        )
    note(
        "Exercise 8 turns this into canary_verdict(). Real pipelines add latency and cost per request."
    )


if __name__ == "__main__":
    run(main)
