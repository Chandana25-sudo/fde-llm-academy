"""Tests for module 01. Run:  uv run academy test 1

Pure Python: no network, no API key, no sleeping. Failure messages say what to fix.
"""

from __future__ import annotations

import itertools

import pytest


# ---------------------------------------------------------------------------- exercise 1 ----
def test_dedupe_keeps_first_occurrence_and_order(ex):
    assert ex.dedupe_keep_order([3, 1, 3, 2, 1]) == [3, 1, 2]


def test_dedupe_empty_and_unique(ex):
    assert ex.dedupe_keep_order([]) == []
    assert ex.dedupe_keep_order("abc") == ["a", "b", "c"]


def test_dedupe_with_key(ex):
    assert ex.dedupe_keep_order(["a", "A", "b", "B", "a"], key=str.lower) == ["a", "b"]


def test_dedupe_accepts_any_iterable_and_returns_a_list(ex):
    result = ex.dedupe_keep_order(x % 3 for x in range(10))
    assert result == [0, 1, 2]
    assert isinstance(result, list)


# ---------------------------------------------------------------------------- exercise 2 ----
def test_group_by_first_letter(ex):
    result = ex.group_by(["apple", "avocado", "banana"], key=lambda s: s[0])
    assert result == {"a": ["apple", "avocado"], "b": ["banana"]}


def test_group_by_keeps_first_seen_key_order(ex):
    result = ex.group_by([5, 2, 4, 1], key=lambda n: n % 2)
    assert list(result) == [1, 0], "keys should appear in the order they were first seen"
    assert result == {1: [5, 1], 0: [2, 4]}


def test_group_by_returns_a_plain_dict(ex):
    result = ex.group_by([1, 2], key=lambda n: n)
    assert type(result) is dict, "convert a defaultdict back to dict before returning"
    with pytest.raises(KeyError):
        result[99]


def test_group_by_empty(ex):
    assert ex.group_by([], key=len) == {}


# ---------------------------------------------------------------------------- exercise 3 ----
def test_word_frequencies_basic(ex):
    text = "The cat. The dog! the END"
    assert ex.word_frequencies(text) == [("the", 3), ("cat", 1), ("dog", 1), ("end", 1)]


def test_word_frequencies_top(ex):
    assert ex.word_frequencies("The cat. The dog! the END", top=2) == [("the", 3), ("cat", 1)]


def test_word_frequencies_apostrophes_and_digits(ex):
    result = dict(ex.word_frequencies("Don't stop: 'don't' means DON'T, 2 or 2?"))
    assert result == {"don't": 3, "stop": 1, "means": 1, "2": 2, "or": 1}


def test_word_frequencies_ties_are_alphabetical(ex):
    assert ex.word_frequencies("pear apple fig") == [("apple", 1), ("fig", 1), ("pear", 1)]


def test_word_frequencies_empty(ex):
    assert ex.word_frequencies("") == []
    assert ex.word_frequencies("... !!!") == []


# ---------------------------------------------------------------------------- exercise 4 ----
def test_flatten_nested(ex):
    assert ex.flatten([1, [2, [3, (4, 5)]], "ab"]) == [1, 2, 3, 4, 5, "ab"]


def test_flatten_does_not_open_strings_or_dicts(ex):
    assert ex.flatten(["xyz", {"a": [1]}, {1, 2}]) == ["xyz", {"a": [1]}, {1, 2}]


def test_flatten_empty_and_deep(ex):
    assert ex.flatten([]) == []
    assert ex.flatten([[], [[]], ()]) == []
    deep: list = [0]
    for _ in range(50):
        deep = [deep]
    assert ex.flatten(deep) == [0]


def test_flatten_does_not_modify_input(ex):
    data = [1, [2, [3]]]
    ex.flatten(data)
    assert data == [1, [2, [3]]]


# ---------------------------------------------------------------------------- exercise 5 ----
def test_merge_later_wins(ex):
    assert ex.merge_dicts({"a": 1, "b": 1}, {"b": 2}, {"c": 3}) == {"a": 1, "b": 2, "c": 3}


def test_merge_is_deep(ex):
    defaults = {"a": 1, "net": {"host": "x", "port": 80}}
    overrides = {"net": {"port": 443}, "b": 2}
    assert ex.merge_dicts(defaults, overrides) == {
        "a": 1,
        "net": {"host": "x", "port": 443},
        "b": 2,
    }


def test_merge_replaces_when_types_differ_and_none_counts(ex):
    assert ex.merge_dicts({"a": {"x": 1}}, {"a": 5}) == {"a": 5}
    assert ex.merge_dicts({"a": 5}, {"a": {"x": 1}}) == {"a": {"x": 1}}
    assert ex.merge_dicts({"a": 5}, {"a": None}) == {"a": None}


def test_merge_does_not_mutate_or_alias_inputs(ex):
    first = {"net": {"host": "x"}, "tags": ["a"]}
    second = {"net": {"port": 1}}
    result = ex.merge_dicts(first, second)
    result["net"]["host"] = "CHANGED"
    result["tags"].append("b")
    assert first == {"net": {"host": "x"}, "tags": ["a"]}, "the input was modified or shared"
    assert second == {"net": {"port": 1}}


def test_merge_no_arguments(ex):
    assert ex.merge_dicts() == {}


# ---------------------------------------------------------------------------- exercise 6 ----
def test_parse_key_values_types(ex):
    text = 'Name=Acme, seats=25, ratio=0.5, active=true, owner=null, note="42", level=-3'
    assert ex.parse_key_values(text) == {
        "name": "Acme",
        "seats": 25,
        "ratio": 0.5,
        "active": True,
        "owner": None,
        "note": "42",
        "level": -3,
    }


def test_parse_key_values_newlines_blanks_and_whitespace(ex):
    text = "a = 1\n\n  B=FALSE ,, c = hello world \n"
    assert ex.parse_key_values(text) == {"a": 1, "b": False, "c": "hello world"}


def test_parse_key_values_splits_on_first_equals_and_last_duplicate_wins(ex):
    assert ex.parse_key_values("url=http://x?a=b, k=1, k=2") == {"url": "http://x?a=b", "k": 2}


def test_parse_key_values_empty_value_and_empty_text(ex):
    assert ex.parse_key_values("note=") == {"note": ""}
    assert ex.parse_key_values("") == {}


def test_parse_key_values_does_not_over_convert(ex):
    # int()/float() would turn these into numbers; they must stay strings.
    result = ex.parse_key_values("a=nan, b=inf, c=1_000, d=1e3, e=007x")
    assert result == {"a": "nan", "b": "inf", "c": "1_000", "d": "1e3", "e": "007x"}


def test_parse_key_values_errors(ex):
    with pytest.raises(ValueError, match="expected key=value"):
        ex.parse_key_values("a=1, oops")
    with pytest.raises(ValueError):
        ex.parse_key_values("=5")


# ---------------------------------------------------------------------------- exercise 7 ----
def test_chunked_basic(ex):
    assert list(ex.chunked(range(5), 2)) == [[0, 1], [2, 3], [4]]
    assert list(ex.chunked([1, 2, 3, 4], 2)) == [[1, 2], [3, 4]]
    assert list(ex.chunked([], 3)) == []


def test_chunked_size_larger_than_input(ex):
    assert list(ex.chunked("ab", 10)) == [["a", "b"]]


def test_chunked_is_lazy_and_works_on_infinite_input(ex):
    chunks = ex.chunked(itertools.count(), 3)
    assert next(chunks) == [0, 1, 2]
    assert next(chunks) == [3, 4, 5]


def test_chunked_reads_no_more_than_it_yields(ex):
    consumed: list[int] = []

    def source():
        for n in range(100):
            consumed.append(n)
            yield n

    chunks = ex.chunked(source(), 4)
    assert next(chunks) == [0, 1, 2, 3]
    assert consumed == [0, 1, 2, 3], "do not read the whole input before yielding the first chunk"


def test_chunked_rejects_bad_size(ex):
    with pytest.raises(ValueError):
        list(ex.chunked([1, 2, 3], 0))
    with pytest.raises(ValueError):
        list(ex.chunked([1, 2, 3], -2))


# ---------------------------------------------------------------------------- exercise 8 ----
class Flaky:
    """Fails ``failures`` times with ``error``, then returns "ok"."""

    def __init__(self, failures: int, error: type[BaseException] = ValueError) -> None:
        self.failures = failures
        self.error = error
        self.calls = 0

    def __call__(self, *args, **kwargs):
        self.calls += 1
        if self.calls <= self.failures:
            raise self.error(f"failure {self.calls}")
        return ("ok", args, kwargs)


def test_retry_succeeds_after_failures(ex):
    flaky = Flaky(failures=2)
    sleeps: list[float] = []
    wrapped = ex.retry(attempts=3, on=(ValueError,), delay=0.5, sleep=sleeps.append)(flaky)
    assert wrapped(1, key="v") == ("ok", (1,), {"key": "v"}), "args and result must pass through"
    assert flaky.calls == 3
    assert sleeps == [0.5, 0.5], "sleep(delay) between attempts"


def test_retry_gives_up_and_reraises_the_last_error(ex):
    flaky = Flaky(failures=10)
    sleeps: list[float] = []
    wrapped = ex.retry(attempts=3, on=(ValueError,), delay=1.0, sleep=sleeps.append)(flaky)
    with pytest.raises(ValueError, match="failure 3"):
        wrapped()
    assert flaky.calls == 3
    assert sleeps == [1.0, 1.0], "no sleep after the final attempt"


def test_retry_does_not_catch_other_exceptions(ex):
    flaky = Flaky(failures=5, error=KeyError)
    wrapped = ex.retry(attempts=4, on=(ValueError,), sleep=lambda _s: None)(flaky)
    with pytest.raises(KeyError):
        wrapped()
    assert flaky.calls == 1, "an exception outside `on` must not be retried"


def test_retry_works_as_a_decorator_and_keeps_metadata(ex):
    calls = []

    @ex.retry(attempts=2, sleep=lambda _s: None)
    def fetch(url: str) -> str:
        """Fetch something."""
        calls.append(url)
        if len(calls) < 2:
            raise ConnectionError("blip")
        return url.upper()

    assert fetch("a") == "A"
    assert fetch.__name__ == "fetch", "use functools.wraps"
    assert fetch.__doc__ == "Fetch something."


def test_retry_default_is_three_attempts(ex):
    flaky = Flaky(failures=2)
    assert ex.retry(sleep=lambda _s: None)(flaky)()[0] == "ok"
    flaky = Flaky(failures=3)
    with pytest.raises(ValueError):
        ex.retry(sleep=lambda _s: None)(flaky)()


def test_retry_rejects_zero_attempts(ex):
    with pytest.raises(ValueError):
        ex.retry(attempts=0)
