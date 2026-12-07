"""Animated diagrams for module 00. Build: uv run python scripts/build_diagrams.py --only 00_setup"""

from academy.diagrams import Flow, Go, Node, Pulse

DIAGRAMS = [
    Flow(
        name="m00-learning-loop",
        title="How every module works",
        subtitle="Read it, watch it run, build it, prove it. Then move on.",
        col_w=225,
        row_h=125,
        nodes=[
            Node("read", "1 · Read the lecture", 0, 0, "sky", sub="README.md"),
            Node("run", "2 · Run the lessons", 1, 0, "violet", sub="lesson_*.py"),
            Node("build", "3 · Implement", 2, 0, "amber", sub="exercises.py"),
            Node("test", "4 · Run the tests", 2, 1, "teal", sub="academy test N"),
            Node("peek", "5 · Compare", 1, 1, "green", sub="solutions.py"),
            Node("next", "Next module", 0, 1, "slate", shape="pill"),
        ],
        steps=[
            Go("read", "run", "Start with the lecture: diagrams first, then the words."),
            Go(
                "run",
                "build",
                "Run each lesson script and read its output. It shows the idea working.",
            ),
            Go("build", "test", "Now YOU write the code in exercises.py. Each function is a stub."),
            Pulse(
                "test", "Tests fail until you are right. That red-to-green loop is the learning."
            ),
            Go(
                "test",
                "build",
                "Red? Fix the first failure and run again.",
                label="red",
                dashed=True,
            ),
            Go(
                "test",
                "peek",
                "Green? Compare your answer with the reference solution.",
                label="green",
            ),
            Go("peek", "next", "Read the checkpoint quiz, then move on to the next module."),
        ],
    ),
    Flow(
        name="m00-offline-vs-live",
        title="Offline or live: you choose, the code is the same",
        subtitle="Every lesson picks its client at run time. You never edit code to switch.",
        col_w=235,
        row_h=105,
        nodes=[
            Node("lesson", "Your lesson", 0, 1, "sky", sub="lesson_client()"),
            Node("check", "Credentials?", 1, 1, "amber", shape="pill"),
            Node("fake", "FakeAnthropic", 2, 0, "teal", sub="canned replies"),
            Node("real", "Real Claude API", 2, 2, "violet", sub="costs money"),
        ],
        steps=[
            Go("lesson", "check", "A lesson asks: is there an API key or a browser sign-in?"),
            Go(
                "check",
                "fake",
                "No credentials (or ACADEMY_MODE=offline): replay hand-written responses.",
                label="no",
            ),
            Pulse("fake", "Free, instant, identical every run. The response SHAPE is real."),
            Go(
                "check",
                "real",
                "Credentials found (or ACADEMY_MODE=live): call the real API.",
                label="yes",
            ),
            Pulse("real", "Real answers that vary run to run, and a small cost per call."),
        ],
    ),
]
