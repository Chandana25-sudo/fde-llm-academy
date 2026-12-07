"""Tests for module 10. Run:  uv run academy test 10

Retrieval is plain Python, so most of these are ordinary unit tests. The model is a
``FakeAnthropic``: no network, no API key, no cost -- and no flaky answers.
"""

from __future__ import annotations

import math
import zlib

import pytest
from anthropic.types import Message, TextBlock, ThinkingBlock, Usage

from academy.fakes import FakeAnthropic, text_message


def chunks_of(ex, **texts: str):
    """Tiny corpus helper: chunks_of(ex, hotel="...", meals="...") -> list[Chunk]."""
    return [ex.Chunk(id=k, doc_id=k, text=v) for k, v in texts.items()]


def ids(hits) -> list[str]:
    return [h.chunk.id for h in hits]


# ---------------------------------------------------------------------------- exercise 1 ----
def test_tokenize_lowercases_and_splits_on_punctuation(ex):
    assert ex.tokenize("Hotel limit: $220/night!") == ["hotel", "limit", "220", "night"]


def test_tokenize_drops_stopwords(ex):
    assert ex.tokenize("What is the hotel limit?") == ["hotel", "limit"]


def test_tokenize_keeps_digits_and_does_not_stem(ex):
    assert ex.tokenize("Expenses within 30 days") == ["expenses", "within", "30", "days"]


def test_tokenize_nothing_to_keep(ex):
    assert ex.tokenize("") == []
    assert ex.tokenize("?!  ...") == []
    assert ex.tokenize("what is the") == []


# ---------------------------------------------------------------------------- exercise 2 ----
def test_chunk_text_without_overlap(ex):
    assert ex.chunk_text("abcdefghij", 4) == ["abcd", "efgh", "ij"]


def test_chunk_text_with_overlap(ex):
    assert ex.chunk_text("abcdefghij", 4, 2) == ["abcd", "cdef", "efgh", "ghij"]


def test_chunk_text_has_no_useless_tail(ex):
    # The window already reaches the end of the text: a second window would be pure overlap.
    assert ex.chunk_text("abcd", 4, 1) == ["abcd"]
    assert ex.chunk_text("abcdefg", 4, 3) == ["abcd", "bcde", "cdef", "defg"]


def test_chunk_text_short_and_empty_text(ex):
    assert ex.chunk_text("abc", 10, 2) == ["abc"]
    assert ex.chunk_text("", 10) == []


def test_chunk_text_overlap_keeps_a_fact_in_one_piece(ex):
    text = "aaaa $220 bbbb"
    assert not any("$220" in c for c in ex.chunk_text(text, 8, 0)), "this cut splits the number"
    assert any("$220" in c for c in ex.chunk_text(text, 8, 5)), "overlap should rescue it"


def test_chunk_text_chunks_stitch_back_into_the_original(ex):
    text = "The hotel limit is $220 per night in most cities."
    size, overlap = 12, 4
    chunks = ex.chunk_text(text, size, overlap)
    assert all(len(c) <= size for c in chunks)
    assert chunks[0] + "".join(c[overlap:] for c in chunks[1:]) == text


@pytest.mark.parametrize(("size", "overlap"), [(0, 0), (-3, 0), (5, 5), (5, 9), (5, -1)])
def test_chunk_text_rejects_nonsense_settings(ex, size, overlap):
    with pytest.raises(ValueError):
        ex.chunk_text("some text", size, overlap)


# ---------------------------------------------------------------------------- exercise 3 ----
def test_chunk_paragraphs_packs_whole_paragraphs(ex):
    assert ex.chunk_paragraphs("aaa\n\nbbb\n\nccc", max_chars=8) == ["aaa\n\nbbb", "ccc"]


def test_chunk_paragraphs_never_splits_inside_a_paragraph(ex):
    long_paragraph = "word " * 20
    assert ex.chunk_paragraphs(long_paragraph, max_chars=10) == [long_paragraph.strip()]


def test_chunk_paragraphs_blank_line_may_contain_spaces(ex):
    assert ex.chunk_paragraphs("one\n   \ntwo", max_chars=3) == ["one", "two"]


def test_chunk_paragraphs_empty(ex):
    assert ex.chunk_paragraphs("") == []
    assert ex.chunk_paragraphs("  \n\n  \n") == []


def test_chunk_paragraphs_heading_sticks_to_the_text_below_it(ex):
    text = "# Title\n\nintro text here\n\n## Section\n\nbody of the section"
    chunks = ex.chunk_paragraphs(text, max_chars=30)
    assert len(chunks) == 2
    assert chunks[0].startswith("# Title") and "intro text here" in chunks[0]
    assert chunks[1].startswith("## Section") and "body of the section" in chunks[1]


def test_chunk_paragraphs_keeps_a_trailing_heading(ex):
    chunks = ex.chunk_paragraphs("some text\n\n## The end", max_chars=500)
    assert "## The end" in "\n".join(chunks)


def test_chunk_paragraphs_loses_no_words(ex):
    text = "# A\n\nfirst para\n\nsecond para here\n\n## B\n\nthird\n\nfourth one"
    for limit in (5, 20, 60, 500):
        assert " ".join(ex.chunk_paragraphs(text, limit)).split() == text.split()


# ---------------------------------------------------------------------------- exercise 4 ----
def test_bm25_ranks_the_relevant_chunk_first(ex):
    index = ex.BM25Index(
        chunks_of(
            ex,
            hotel="The hotel limit is $220 per night.",
            meals="Meals are a flat $65 per day.",
            cars="Rent a mid-size car.",
        )
    )
    hits = index.search("What is the hotel limit per night?")
    assert ids(hits)[0] == "hotel"
    assert isinstance(hits[0], ex.Hit)
    assert hits[0].score > 0


def test_bm25_results_are_sorted_best_first(ex):
    index = ex.BM25Index(
        chunks_of(
            ex,
            a="hotel hotel hotel night",
            b="hotel night night night night limit",
            c="meals day",
        )
    )
    scores = [h.score for h in index.search("hotel night limit", k=5)]
    assert scores == sorted(scores, reverse=True)
    assert len(scores) == 2, "chunk c shares no word with the query, so it must not appear"


def test_bm25_returns_nothing_when_no_word_matches(ex):
    index = ex.BM25Index(chunks_of(ex, a="hotel night", b="meals day"))
    assert index.search("stock option vesting") == []
    assert index.search("") == []
    assert index.search("what is the") == []  # only stopwords


def test_bm25_respects_k(ex):
    index = ex.BM25Index(chunks_of(ex, a="hotel one", b="hotel two", c="hotel three"))
    assert len(index.search("hotel", k=2)) == 2
    assert len(index.search("hotel", k=10)) == 3


def test_bm25_score_matches_the_formula(ex):
    # Two chunks. "hotel" appears in only one, so df=1, N=2 and idf = ln(1 + (2-1+.5)/(1+.5)).
    index = ex.BM25Index(chunks_of(ex, a="hotel limit", b="meal allowance day"))
    k1, b = 1.5, 0.75
    avgdl = (2 + 3) / 2
    idf = math.log(1 + (2 - 1 + 0.5) / (1 + 0.5))
    expected = idf * 1 * (k1 + 1) / (1 + k1 * (1 - b + b * 2 / avgdl))
    (hit,) = index.search("hotel")
    assert hit.score == pytest.approx(expected)


def test_bm25_rare_words_count_more_than_common_words(ex):
    index = ex.BM25Index(
        chunks_of(
            ex,
            a="policy hotel",
            b="policy meals",
            c="policy cars",
            d="policy flights",
        )
    )
    hits = index.search("policy hotel")
    assert ids(hits)[0] == "a"
    assert hits[0].score > hits[1].score * 1.5, "idf should make 'hotel' worth more than 'policy'"


def test_bm25_prefers_the_shorter_chunk_when_counts_are_equal(ex):
    index = ex.BM25Index(
        chunks_of(
            ex,
            long="hotel plus many other unrelated filler words around it here today",
            short="hotel limit",
            other="meals",
        )
    )
    assert ids(index.search("hotel"))[0] == "short"


def test_bm25_term_frequency_saturates(ex):
    once = ex.BM25Index(chunks_of(ex, a="hotel night", b="meals day")).search("hotel")[0].score
    ten = ex.BM25Index(chunks_of(ex, a="hotel " * 10, b="meals day")).search("hotel")[0].score
    assert ten > once
    assert ten < once * 3, "ten mentions must not be worth ten times one mention"


def test_bm25_repeating_a_query_word_changes_nothing(ex):
    index = ex.BM25Index(chunks_of(ex, a="hotel night", b="hotel limit", c="meals"))
    one = [(h.chunk.id, h.score) for h in index.search("hotel")]
    two = [(h.chunk.id, h.score) for h in index.search("hotel hotel hotel")]
    assert one == two


def test_bm25_ties_keep_corpus_order_and_empty_index_is_fine(ex):
    index = ex.BM25Index(chunks_of(ex, first="hotel night", second="hotel night"))
    assert ids(index.search("hotel")) == ["first", "second"]
    assert ex.BM25Index([]).search("hotel") == []


# ---------------------------------------------------------------------------- exercise 5 ----
def test_embed_hash_has_the_requested_dimension(ex):
    assert len(ex.embed_hash("hotel limit", dim=64)) == 64
    assert len(ex.embed_hash("hotel limit")) == 1024


def test_embed_hash_is_unit_length(ex):
    vec = ex.embed_hash("hotel limit per night in most cities")
    assert math.sqrt(sum(v * v for v in vec)) == pytest.approx(1.0)


def test_embed_hash_of_nothing_is_the_zero_vector(ex):
    assert set(ex.embed_hash("", dim=32)) == {0.0}
    assert set(ex.embed_hash("what is the", dim=32)) == {0.0}


def test_embed_hash_is_a_bag_of_words(ex):
    assert ex.embed_hash("Night HOTEL limit") == ex.embed_hash("hotel limit night")


def test_embed_hash_is_stable_across_processes(ex):
    # Python's built-in hash() of a str changes with every interpreter start. crc32 does not.
    vec = ex.embed_hash("hotel", dim=8)
    assert vec[zlib.crc32(b"hotel") % 8] == pytest.approx(1.0)
    assert sum(1 for v in vec if v) == 1


def test_cosine_basics(ex):
    assert ex.cosine([1.0, 0.0], [1.0, 0.0]) == pytest.approx(1.0)
    assert ex.cosine([1.0, 0.0], [0.0, 1.0]) == pytest.approx(0.0)
    assert ex.cosine([1.0, 1.0], [2.0, 2.0]) == pytest.approx(1.0), "length must not matter"
    assert ex.cosine([1.0, 0.0], [-1.0, 0.0]) == pytest.approx(-1.0)


def test_cosine_with_a_zero_vector_is_zero_not_a_crash(ex):
    assert ex.cosine([0.0, 0.0], [1.0, 2.0]) == 0.0


def test_cosine_rejects_mismatched_dimensions(ex):
    with pytest.raises(ValueError, match="dimension"):
        ex.cosine([1.0, 2.0], [1.0, 2.0, 3.0])


def test_embedding_similarity_orders_texts_sensibly(ex):
    q = ex.embed_hash("hotel limit per night")
    same = ex.embed_hash("the hotel night limit")
    other = ex.embed_hash("laptop refresh cycle")
    assert ex.cosine(q, same) == pytest.approx(1.0)
    assert ex.cosine(q, other) == pytest.approx(0.0)


# ---------------------------------------------------------------------------- exercise 6 ----
def test_vector_index_finds_the_closest_chunk(ex):
    index = ex.VectorIndex(
        chunks_of(
            ex,
            hotel="hotel limit per night",
            meals="meals flat per diem",
            cars="mid-size rental car",
        )
    )
    hits = index.search("what is the hotel limit?")
    assert ids(hits)[0] == "hotel"
    assert isinstance(hits[0], ex.Hit)
    assert 0 < hits[0].score <= 1.0 + 1e-9


def test_vector_index_sorted_k_and_no_zero_scores(ex):
    index = ex.VectorIndex(
        chunks_of(ex, a="hotel night", b="hotel night limit", c="laptop refresh")
    )
    hits = index.search("hotel night limit", k=5)
    assert ids(hits) == ["b", "a"], "chunk c shares no word, so it must be left out"
    assert [h.score for h in hits] == sorted((h.score for h in hits), reverse=True)
    assert len(index.search("hotel night limit", k=1)) == 1


def test_vector_index_nothing_matches_and_empty_index(ex):
    index = ex.VectorIndex(chunks_of(ex, a="hotel night"))
    assert index.search("stock option") == []
    assert ex.VectorIndex([]).search("hotel") == []


def test_vector_index_uses_the_dimension_you_choose(ex):
    index = ex.VectorIndex(chunks_of(ex, a="hotel night", b="meals day"), dim=64)
    assert ids(index.search("hotel"))[0] == "a"


# ---------------------------------------------------------------------------- exercise 7 ----
def test_build_context_exact_shape_for_one_chunk(ex):
    chunk = ex.Chunk(id="travel#1", doc_id="travel", text="Hotel limit is $220.")
    assert (
        ex.build_context([chunk])
        == '<source id="S1" doc="travel">\nHotel limit is $220.\n</source>'
    )


def test_build_context_numbers_sources_in_order(ex):
    one = ex.Chunk(id="a#0", doc_id="a", text="first text")
    two = ex.Chunk(id="b#3", doc_id="b", text="second text")
    context = ex.build_context([one, two])
    assert context.index('id="S1"') < context.index("first text")
    assert context.index("first text") < context.index('id="S2"') < context.index("second text")
    assert 'doc="b"' in context
    assert "\n\n" in context, "separate the sources with a blank line"


def test_build_context_of_nothing_is_empty(ex):
    assert ex.build_context([]) == ""


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("The limit is $220 [S1].", ["S1"]),
        ("A [S1]. B [S3].", ["S1", "S3"]),
        ("B [S2]. A [S1]. Again [S2].", ["S2", "S1"]),
        ("Both apply [S1, S3].", ["S1", "S3"]),
        ("Stacked [S1][S2] cites.", ["S1", "S2"]),
        ("No citations at all.", []),
        ("Not ours: [1] [note] [Source 1] (S1) S1 [s1]", []),
        ("Big numbers work [S12].", ["S12"]),
    ],
)
def test_parse_citations(ex, text, expected):
    assert ex.parse_citations(text) == expected


# ---------------------------------------------------------------------------- exercise 8 ----
class FakeIndex:
    """Returns canned hits and remembers what it was asked."""

    def __init__(self, hits):
        self._hits = hits
        self.asked: list[tuple[str, int]] = []

    def search(self, query, k=3):
        self.asked.append((query, k))
        return self._hits[:k]


def two_hits(ex, scores=(5.0, 3.0)):
    hotel = ex.Chunk(id="travel#1", doc_id="travel", text="The hotel limit is $220 per night.")
    tier1 = ex.Chunk(id="travel#2", doc_id="travel", text="In Tier 1 cities it is $300.")
    return [ex.Hit(hotel, scores[0]), ex.Hit(tier1, scores[1])]


def test_answer_puts_sources_and_question_in_the_prompt(ex):
    client = FakeAnthropic(["Up to $220 per night [S1]."])
    index = FakeIndex(two_hits(ex))
    ex.answer_with_citations(client, "What is the hotel limit?", index, k=2)

    call = client.calls[0]
    assert call["system"] == ex.SYSTEM_PROMPT
    (message,) = call["messages"]
    assert message["role"] == "user"
    body = message["content"]
    assert 'id="S1"' in body and 'id="S2"' in body
    assert "The hotel limit is $220 per night." in body
    assert "What is the hotel limit?" in body
    assert index.asked == [("What is the hotel limit?", 2)]


def test_answer_maps_citation_labels_back_to_chunk_ids(ex):
    client = FakeAnthropic(["Up to $220 [S1]. In Tier 1 cities $300 [S2]. Again [S1]."])
    answer = ex.answer_with_citations(client, "Hotel limit?", FakeIndex(two_hits(ex)))
    assert answer.cited_ids == ("travel#1", "travel#2")
    assert answer.retrieved_ids == ("travel#1", "travel#2")
    assert answer.refused is False
    assert answer.bad_citations == ()
    assert "$220" in answer.text


def test_answer_flags_citations_to_sources_that_were_never_sent(ex):
    client = FakeAnthropic(["Up to $220 [S1] and also [S7]."])
    answer = ex.answer_with_citations(client, "Hotel limit?", FakeIndex(two_hits(ex)))
    assert answer.cited_ids == ("travel#1",)
    assert answer.bad_citations == ("S7",)


def test_answer_without_evidence_does_not_call_the_model(ex):
    client = FakeAnthropic([])  # any call would raise: the script is empty
    answer = ex.answer_with_citations(client, "Stock option vesting?", FakeIndex([]))
    assert client.calls == [], "no sources -> refuse locally; do not ask the model to guess"
    assert answer.refused is True
    assert answer.text == ex.NO_ANSWER
    assert answer.cited_ids == () and answer.retrieved_ids == ()


def test_answer_drops_weak_hits_below_min_score(ex):
    client = FakeAnthropic([])
    weak = two_hits(ex, scores=(0.9, 0.4))
    answer = ex.answer_with_citations(client, "Parking?", FakeIndex(weak), min_score=1.0)
    assert client.calls == []
    assert answer.refused is True


def test_answer_min_score_keeps_the_strong_hits_only(ex):
    client = FakeAnthropic(["Up to $220 [S1]."])
    mixed = two_hits(ex, scores=(5.0, 0.4))
    answer = ex.answer_with_citations(client, "Hotel limit?", FakeIndex(mixed), min_score=1.0)
    assert answer.retrieved_ids == ("travel#1",)
    assert 'id="S2"' not in client.calls[0]["messages"][0]["content"]


def test_answer_recognises_the_models_own_refusal(ex):
    client = FakeAnthropic([ex.NO_ANSWER + " [S1]"])
    answer = ex.answer_with_citations(client, "Parking?", FakeIndex(two_hits(ex)))
    assert answer.refused is True
    assert answer.cited_ids == (), "a refusal cites nothing"
    assert answer.retrieved_ids == ("travel#1", "travel#2")


def test_answer_reads_text_blocks_not_content_zero(ex):
    reply = Message(
        id="msg_1",
        type="message",
        role="assistant",
        model="m",
        content=[
            ThinkingBlock(type="thinking", thinking="hmm", signature="sig"),
            TextBlock(type="text", text="Up to $220 [S1].", citations=None),
        ],
        stop_reason="end_turn",
        stop_sequence=None,
        usage=Usage(input_tokens=1, output_tokens=1),
    )
    answer = ex.answer_with_citations(FakeAnthropic([reply]), "q", FakeIndex(two_hits(ex)))
    assert answer.text == "Up to $220 [S1]."
    assert answer.cited_ids == ("travel#1",)


def test_answer_passes_model_and_max_tokens_through(ex):
    client = FakeAnthropic([text_message("ok [S1]")])
    ex.answer_with_citations(
        client, "q", FakeIndex(two_hits(ex)), model="claude-haiku-5-5", max_tokens=77
    )
    assert client.calls[0]["model"] == "claude-haiku-5-5"
    assert client.calls[0]["max_tokens"] == 77


def test_answer_end_to_end_with_a_real_bm25_index(ex):
    docs = {
        "travel": "# Travel\n\nThe hotel limit is $220 per night.\n\nMeals are $65 per day.",
        "pto": "# Time off\n\nEmployees receive 20 days of paid time off per year.",
    }
    index = ex.BM25Index(ex.build_chunks(docs, max_chars=60))
    client = FakeAnthropic(["Employees get 20 days [S1]."])
    answer = ex.answer_with_citations(client, "How many days of paid time off?", index, k=2)
    assert answer.cited_ids == (answer.retrieved_ids[0],)
    assert answer.retrieved_ids[0].startswith("pto#")
