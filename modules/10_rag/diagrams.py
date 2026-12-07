"""Animated diagrams for module 10. Build with: uv run python scripts/build_diagrams.py --only 10_rag"""

from academy.diagrams import Chip, Chips, Flow, Go, Node, Pulse, Row

DIAGRAMS = [
    Flow(
        name="m10-rag-pipeline",
        title="The RAG pipeline",
        subtitle="Build the index once (top row). Then, for every question (bottom row): find, assemble, answer.",
        col_w=185,
        row_h=135,
        nodes=[
            Node("docs", "Documents", 0, 0, "teal", sub="handbook .md"),
            Node("chunk", "Chunker", 1, 0, "sky", sub="paragraphs"),
            Node("index", "Index", 2, 0, "teal", shape="db", sub="BM25 / vectors"),
            Node("ans", "Answer", 4, 0, "green", sub="with [S1] cites"),
            Node("q", "Question", 0, 1, "sky"),
            Node("ret", "Retriever", 2, 1, "sky", sub="top-k chunks"),
            Node("ctx", "Assemble", 3, 1, "sky", sub="[S1] [S2]"),
            Node("claude", "Claude", 4, 1, "violet", sub="messages.create"),
        ],
        steps=[
            Go(
                "docs",
                "chunk",
                "INGEST + CHUNK: split each document into passages small enough to find and to fit in a prompt.",
            ),
            Go(
                "chunk",
                "index",
                "INDEX: store every chunk with a search structure (keyword counts, vectors, or both).",
            ),
            Go(
                "q",
                "ret",
                "RETRIEVE: a question arrives and becomes a search query.",
                label="query",
            ),
            Go(
                "index",
                "ret",
                "The retriever scores every chunk and keeps the best k. Nothing has gone to Claude yet.",
                label="top-k",
                dashed=True,
            ),
            Go(
                "ret",
                "ctx",
                "ASSEMBLE: number the chunks [S1], [S2]... and put them in the prompt next to the question.",
            ),
            Go(
                "ctx",
                "claude",
                "GENERATE: Claude answers from those sources only, or says it cannot.",
            ),
            Go(
                "claude",
                "ans",
                "CITE: the answer carries [S1] markers; your code maps them to chunks and checks they exist.",
                dashed=True,
            ),
        ],
    ),
    Chips(
        name="m10-chunk-overlap",
        title="Chunking: where you cut decides what search can find",
        subtitle="Same text, three strategies. Watch what happens to the number $220.",
        rows=[
            Row(
                "the text",
                [Chip("Hotel limit: $220 per night.", "teal"), Chip("Meals: $65 per day.", "teal")],
                "Two short paragraphs. Both numbers only make sense when they stay whole.",
            ),
            Row(
                "fixed 16",
                [
                    Chip("'Hotel limit: $22'", "rose"),
                    Chip("'0 per night. Mea'", "rose"),
                    Chip("'ls: $65 per day.'", "amber"),
                ],
                "Fixed cuts ignore meaning: '$220' is split into '$22' and '0'. No chunk answers the question.",
            ),
            Row(
                "fixed 16 + overlap 6",
                [
                    Chip("'Hotel limit: $22'", "amber"),
                    Chip("'t: $220 per nigh'", "green"),
                    Chip("'r night. Meals: '", "amber"),
                    Chip("'eals: $65 per da'", "green"),
                    Chip("'per day.'", "amber"),
                ],
                "Overlap repeats the edge of each chunk, so '$220' and '$65' now appear whole. Cost: more chunks.",
            ),
            Row(
                "by paragraph",
                [
                    Chip("'Hotel limit: $220 per night.'", "green"),
                    Chip("'Meals: $65 per day.'", "green"),
                ],
                "Cutting between paragraphs keeps each rule intact, with no overlap needed. Prefer it when you can.",
            ),
        ],
    ),
    Chips(
        name="m10-query-to-prompt",
        title="From a question to the prompt",
        subtitle="Question: 'What is the hotel limit per night?'  Corpus: 28 chunks.",
        rows=[
            Row(
                "query words",
                [Chip("hotel", "sky"), Chip("limit", "sky"), Chip("night", "sky")],
                "Tokenize: lowercase, split, drop stopwords ('what', 'is', 'the', 'per'). Three words remain.",
            ),
            Row(
                "BM25 scores",
                [
                    Chip("travel_policy#1 = 11.5", "green"),
                    Chip("remote_work#3 = 2.4", "amber"),
                    Chip("26 others = 0", "slate"),
                ],
                "Every chunk gets a score. The hotel chunk has all three words; one other chunk mentions 'hotel'.",
            ),
            Row(
                "top k = 2",
                [Chip("S1  travel_policy#1", "green"), Chip("S2  remote_work#3", "amber")],
                "Keep the best k and number them. A weak runner-up still gets in unless you set a score threshold.",
            ),
            Row(
                "the prompt",
                [
                    Chip("system: rules + refusal line", "violet"),
                    Chip('<source id="S1">', "teal"),
                    Chip('<source id="S2">', "teal"),
                    Chip("Question: ...", "sky"),
                ],
                "Rules, numbered sources, then the question. Claude never sees the 26 chunks that scored zero.",
            ),
        ],
    ),
    Flow(
        name="m10-grounded-decision",
        title="Grounded answer, or a polite refusal?",
        subtitle="A RAG system is only as honest as its decision about 'do I have evidence?'",
        col_w=205,
        row_h=125,
        nodes=[
            Node("q", "Question", 0, 0.5, "sky"),
            Node("ret", "Retrieve", 1, 0.5, "sky", sub="top-k + scores"),
            Node(
                "gate", "Enough evidence?", 2, 0.5, "amber", shape="pill", sub="score > threshold"
            ),
            Node("claude", "Claude", 3.45, 0, "violet", sub="answer ONLY from sources"),
            Node("ans", "Answer + [S1]", 3.45, 1, "green", sub="cited, checkable"),
            Node("no", "Refuse", 2, 1.7, "rose", sub="no model call"),
        ],
        steps=[
            Go(
                "q",
                "ret",
                "A question comes in. Retrieval always runs first, because guessing is the thing we must prevent.",
            ),
            Go(
                "ret",
                "gate",
                "Check the evidence: are there hits, and does the best score clear your threshold?",
                label="hits",
            ),
            Go(
                "gate",
                "claude",
                "Yes: send the numbered sources and the rules. Claude may still reply 'not in the sources'.",
            ),
            Pulse(
                "claude",
                "The prompt forbids outside knowledge and gives Claude an exact refusal sentence to use.",
            ),
            Go(
                "claude",
                "ans",
                "A good answer cites [S1] for every claim. Your code verifies each citation is a real source.",
                dashed=True,
            ),
            Go(
                "gate",
                "no",
                "No evidence: return the refusal yourself. Cheaper, faster, and it cannot hallucinate.",
                label="no",
                dashed=True,
            ),
        ],
    ),
]
