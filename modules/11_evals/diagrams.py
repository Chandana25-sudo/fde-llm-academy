"""Animated diagrams for module 11. Build with: uv run python scripts/build_diagrams.py --only 11_evals"""

from academy.diagrams import Flow, Go, Node, Pulse

DIAGRAMS = [
    Flow(
        name="m11-eval-loop",
        title="The eval loop: change, run, compare, decide",
        subtitle="Every prompt edit goes through the same four steps. The golden set never changes under you.",
        col_w=180,
        row_h=125,
        nodes=[
            Node("prompt", "Change ONE thing", 0, 1, "sky", sub="prompt v1 -> v2"),
            Node("golden", "Golden set", 1, 0, "teal", shape="db", sub="dev split"),
            Node("run", "Run eval", 1, 1, "sky", sub="every case"),
            Node("scores", "Scores", 2, 1, "teal", sub="acc, F1, cost"),
            Node("cmp", "Compare", 3, 1, "amber", shape="pill", sub="vs baseline"),
            Node("keep", "Keep", 4, 1, "green", sub="new baseline"),
            Node("revert", "Revert", 3, 2, "rose", sub="or fix the rule"),
        ],
        steps=[
            Pulse(
                "prompt",
                "Change one thing: a prompt edit, a model swap, a new retrieval step. Never three at once.",
            ),
            Go("prompt", "run", "Run the changed system..."),
            Go(
                "golden",
                "run",
                "...on the same golden cases as last time. The data is the fixed point.",
                dashed=True,
            ),
            Go("run", "scores", "GRADE: code graders and judges turn every output into numbers."),
            Go(
                "scores",
                "cmp",
                "COMPARE each metric with the committed baseline, with a tolerance.",
            ),
            Go(
                "cmp",
                "keep",
                "Nothing got worse beyond tolerance: KEEP it and commit the new baseline.",
            ),
            Go(
                "cmp",
                "revert",
                "A metric regressed: REVERT, or fix the rule that broke it.",
                dashed=True,
            ),
            Go(
                "revert",
                "prompt",
                "Back to step 1, armed with the failing cases (read them; do not only watch the score).",
                dashed=True,
                bend=-45,
            ),
        ],
    ),
    Flow(
        name="m11-confusion-matrix",
        title="A confusion matrix, explained with one class",
        subtitle="Class: billing. 26 dev tickets, 9 of them really billing. Prompt v1.",
        col_w=200,
        row_h=105,
        nodes=[
            Node("h_pos", "Predicted: billing", 1, 0, "slate", shape="pill"),
            Node("h_neg", "Predicted: other", 2, 0, "slate", shape="pill"),
            Node("r_pos", "Actually billing", 0, 1, "slate", shape="pill"),
            Node("r_neg", "Actually not", 0, 2, "slate", shape="pill"),
            Node("tp", "TP = 6", 1, 1, "green", sub="found it"),
            Node("fn", "FN = 3", 2, 1, "rose", sub="missed it"),
            Node("fp", "FP = 0", 1, 2, "amber", sub="false alarm"),
            Node("tn", "TN = 17", 2, 2, "teal", sub="rightly ignored"),
            Node("recall", "Recall", 3.4, 1, "sky", sub="TP / (TP+FN)"),
            Node("prec", "Precision", 3.4, 2, "sky", sub="TP / (TP+FP)"),
        ],
        steps=[
            Pulse(
                "tp",
                "True positive: a real billing ticket that the system called billing. The goal.",
            ),
            Pulse(
                "fn",
                "False negative: a real billing ticket labelled something else. A refund request nobody sees.",
            ),
            Pulse(
                "fp",
                "False positive: called billing but it was not. The billing team wastes time. None here.",
            ),
            Pulse(
                "tn",
                "True negative: not billing, and not labelled billing. Easy to forget, and usually the biggest cell.",
            ),
            Pulse(
                "recall",
                "Recall = 6 / (6 + 3) = 0.67. Of the real billing tickets, how many did we find?",
            ),
            Pulse(
                "prec",
                "Precision = 6 / (6 + 0) = 1.00. When we say billing, how often are we right?",
            ),
        ],
    ),
    Flow(
        name="m11-regression-gate",
        title="The CI regression gate",
        subtitle="A prompt change cannot merge until its eval is no worse than the committed baseline.",
        col_w=185,
        row_h=120,
        nodes=[
            Node("dev", "Developer", 0, 0, "sky", sub="edits a prompt"),
            Node("pr", "Pull request", 1, 0, "sky"),
            Node("ci", "CI job", 2, 0, "amber", sub="make eval"),
            Node("run", "Eval runner", 3, 0, "sky", sub="golden dev set"),
            Node("merge", "Merge", 2, 1, "green", sub="check passes"),
            Node("gate", "Gate", 3, 1, "amber", shape="pill", sub="metric by metric"),
            Node("base", "baseline.json", 4, 1, "teal", shape="db", sub="in git"),
            Node("block", "Blocked", 3, 2, "rose", sub="names the metric"),
        ],
        steps=[
            Go("dev", "pr", "A developer changes a prompt and opens a pull request."),
            Go("pr", "ci", "The pull request triggers CI, exactly as for a code change."),
            Go(
                "ci",
                "run",
                "CI runs the eval on the golden dev set (a cheap model, a fixed seed of cases).",
            ),
            Go(
                "run",
                "gate",
                "The metrics arrive: accuracy, per-class recall, cost, p95 latency, error rate.",
            ),
            Go(
                "base",
                "gate",
                "The gate loads the baseline that is committed next to the code.",
                dashed=True,
            ),
            Go(
                "gate",
                "merge",
                "Every metric is within its tolerance: the check turns green and the PR can merge.",
            ),
            Go(
                "gate",
                "block",
                "A metric regressed: the check fails and the message names it (recall_billing: 0.67 -> 0.56).",
                dashed=True,
            ),
        ],
    ),
    Flow(
        name="m11-judge-vs-human",
        title="Calibrating an LLM judge against humans",
        subtitle="A judge is a measuring instrument. Check it against a ruler before you measure with it.",
        col_w=180,
        row_h=120,
        nodes=[
            Node("sample", "Sample of answers", 0, 0.5, "teal", shape="db", sub="12 to 50+"),
            Node("human", "Human labels", 1.4, 0, "teal", sub="pass / fail"),
            Node("judge", "LLM judge", 1.4, 1, "violet", sub="rubric v1"),
            Node("cmp", "Compare", 2.8, 0.5, "amber", shape="pill", sub="agreement, kappa"),
            Node("trust", "Use at scale", 3.9, 0, "green", sub="spot-check later"),
            Node("tune", "Fix the rubric", 2.8, 1.7, "sky", sub="then re-judge"),
        ],
        steps=[
            Go(
                "sample",
                "human",
                "People label a sample once, carefully: pass or fail against the policy.",
            ),
            Go("sample", "judge", "The judge grades the SAME answers from a written rubric."),
            Go("human", "cmp", "Line the two columns up."),
            Go("judge", "cmp", "Count the agreements, and read every disagreement."),
            Pulse(
                "cmp",
                "83% agreement, kappa 0.67. Both misses are the longest answers: verbosity bias.",
            ),
            Go(
                "cmp",
                "tune",
                "Too low: make the rubric specific ('ignore length'), then try again.",
                dashed=True,
            ),
            Go(
                "tune",
                "judge",
                "Re-judge the same sample with the new rubric. Compare again.",
                dashed=True,
            ),
            Go(
                "cmp",
                "trust",
                "High enough (about 85% or better): run the judge on the full set, and re-check now and then.",
            ),
        ],
    ),
]
