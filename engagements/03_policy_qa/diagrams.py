"""Animated diagrams for engagement 03. Build with: uv run python scripts/build_diagrams.py --only 03_policy_qa"""

from academy.diagrams import Actor, Chip, Chips, Flow, Go, Msg, Node, Note, Row, Sequence

DIAGRAMS = [
    Flow(
        name="e03-architecture",
        title="Policy Q&A: find the clause, answer from it, or say so",
        subtitle="Code decides what the model sees and whether its answer is allowed out. The default is a refusal.",
        col_w=190,
        row_h=125,
        nodes=[
            Node("question", "Question", 0, 0, "sky", sub="untrusted"),
            Node("search", "BM25 search", 1, 0, "teal", sub="your code", shape="db"),
            Node("prompt", "Build prompt", 2, 0, "sky", sub="escaped, numbered"),
            Node("claude", "Claude", 3, 0, "violet", sub="answer + quotes"),
            Node("verify", "Verify", 4, 0, "sky", sub="your code"),
            Node("refuse", "Honest refusal", 2, 1, "rose", sub="never a guess"),
            Node("answer", "Cited answer", 4, 1, "green", sub="TRV-2.3"),
        ],
        steps=[
            Go(
                "question",
                "search",
                "The employee's question is matched against the policy chunks by keyword.",
                label="words",
            ),
            Go(
                "search",
                "prompt",
                "The best few chunks that score high enough become numbered sources.",
            ),
            Go(
                "prompt",
                "claude",
                "Sources, question, then our reminder last. Everything is escaped as data.",
            ),
            Go(
                "claude",
                "verify",
                "Claude answers in a schema: an answer with [S1] labels, plus an exact quote per source.",
                label="JSON",
            ),
            Go(
                "verify",
                "answer",
                "Every label exists and every quote is really in its source: the answer may go out.",
                label="passed",
            ),
            Go(
                "search",
                "refuse",
                "Nothing scored high enough: no model call at all, and no cost.",
                label="nothing",
                dashed=True,
            ),
            Go(
                "claude",
                "refuse",
                "The model itself says the sources do not answer it.",
                label="declined",
                dashed=True,
            ),
            Go(
                "verify",
                "refuse",
                "A made-up label or a paraphrased quote: the answer is paid for, then thrown away.",
                label="failed",
                dashed=True,
            ),
        ],
    ),
    Sequence(
        name="e03-citation-check",
        title="Checking a citation without asking the model",
        subtitle="The model may say anything. Only words that really exist in a source can back a claim.",
        gap=235,
        actors=[
            Actor("claude", "Claude", "violet", sub="answer + quotes"),
            Actor("code", "Your verifier", "sky", sub="plain code"),
            Actor("src", "Retrieved chunks", "teal", sub="S1, S2"),
            Actor("emp", "Employee", "green"),
        ],
        steps=[
            Msg(
                "claude",
                "code",
                "answer with [S1] [S9]",
                "The reply cites two labels and brings a quote for each source it cites.",
            ),
            Note(
                "code",
                "parse_citations",
                "A bracket group counts only if every item looks like S plus digits.",
            ),
            Msg(
                "code",
                "src",
                "is S9 one of ours?",
                "Only S1 and S2 were ever offered to the model.",
            ),
            Msg(
                "src",
                "code",
                "no such source",
                "S9 was invented: the answer cannot be trusted.",
                dashed=True,
            ),
            Msg(
                "code",
                "src",
                "is the quote in S1?",
                "Whitespace and case are ignored, the words must be exact.",
            ),
            Msg(
                "src",
                "code",
                "verbatim: yes",
                "The quote really is a sentence of clause TRV-2.3.",
                dashed=True,
            ),
            Note(
                "code",
                "reject: unknown_citation:S9",
                "One failed check is enough. The model is never asked to grade itself.",
            ),
            Msg(
                "code",
                "emp",
                "honest refusal",
                "The employee sees 'I could not find this' and who to ask. Never the unverified text.",
            ),
        ],
    ),
    Chips(
        name="e03-ways-to-answer",
        title="Five ways a question can end",
        subtitle="Only one of them shows the model's words, and only after code has checked them.",
        rows=[
            Row(
                "no_sources",
                [
                    Chip("nothing scored", "teal"),
                    Chip("no API call", "green"),
                    Chip("cost 0", "green"),
                ],
                "The library has nothing about it: the cheapest and safest refusal, decided before any model call.",
            ),
            Row(
                "declined",
                [Chip("answerable = false", "violet"), Chip("model was paid", "amber")],
                "The sources were shown and the model said they do not answer it. We keep the cost, show the refusal.",
            ),
            Row(
                "rejected",
                [
                    Chip("unknown citation", "rose"),
                    Chip("quote not found", "rose"),
                    Chip("no citation", "rose"),
                ],
                "The model answered, but code could not verify it. Paid for, thrown away, replaced by a refusal.",
            ),
            Row(
                "error",
                [Chip("schema mismatch", "rose"), Chip("cut off at max_tokens", "rose")],
                "The reply was unusable. The employee still gets an honest refusal, and the problem is logged.",
            ),
            Row(
                "answered",
                [
                    Chip("cited", "green"),
                    Chip("quoted verbatim", "green"),
                    Chip("verified", "green"),
                ],
                "The only path that shows the model's words, with clause ids the employee can look up.",
            ),
        ],
    ),
    Flow(
        name="e03-embeddings-decision",
        title="Do we need embeddings yet? Let the misses decide",
        subtitle="Diagnose each retrieval miss before buying a more complicated search.",
        col_w=225,
        row_h=115,
        nodes=[
            Node("eval", "Retrieval eval", 0, 1, "teal", sub="recall, MRR, misses"),
            Node("diag", "Diagnose misses", 1, 1, "sky", sub="shared words?"),
            Node("gap", "Vocabulary gap", 2, 0, "violet", sub="'passed away' vs 'death'"),
            Node("rank", "Ranking miss", 2, 2, "sky", sub="words match"),
            Node("emb", "Add embeddings", 3, 0, "green", sub="semantic search"),
            Node("tune", "Tune the search", 3, 2, "amber", sub="chunks, k, threshold"),
        ],
        steps=[
            Go(
                "eval",
                "diag",
                "Every answerable question whose evidence was not retrieved becomes a miss to explain.",
            ),
            Go(
                "diag",
                "gap",
                "No word in common with the clause: keyword search can never find it.",
                label="no overlap",
            ),
            Go(
                "diag",
                "rank",
                "Some words match but other chunks scored higher: the search can still be fixed.",
                label="overlap",
            ),
            Go(
                "gap",
                "emb",
                "When gaps are a real share of real questions, or users switch language, embeddings pay for themselves.",
            ),
            Go(
                "rank",
                "tune",
                "Smaller chunks, a stemmer, a different k or threshold: cheap, and measured by the same eval.",
            ),
        ],
    ),
]
