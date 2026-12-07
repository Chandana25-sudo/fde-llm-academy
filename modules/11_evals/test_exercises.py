"""Tests for module 11. Run:  uv run academy test 11

Evals are ordinary code with one extra rule: they must never lie. Most tests are plain unit tests;
the two judges talk to a ``FakeAnthropic`` (no network, no key, no cost, no flaky verdicts).
"""

from __future__ import annotations

import json
import re

import anthropic
import pytest

from academy.fakes import FakeAnthropic, api_error
from academy.llm import text_of


def case(ex, cid: str, text: str, expected: str, tags: tuple[str, ...] = ()):
    return ex.Case(id=cid, input=text, expected=expected, tags=tags)


# ---------------------------------------------------------------------------- exercise 1 ----
@pytest.mark.parametrize(
    ("output", "expected"),
    [
        ("billing", "billing"),
        ("Billing.", "billing"),
        ("  BILLING \n", "billing"),
        ('"billing"', "billing"),
        ("how   to", "how to"),
    ],
)
def test_exact_match_ignores_cosmetics(ex, output, expected):
    assert ex.exact_match(output, expected) is True


@pytest.mark.parametrize(
    ("output", "expected"),
    [
        ("not billing", "billing"),
        ("billing please", "billing"),
        ("bug", "billing"),
        ("", "billing"),
    ],
)
def test_exact_match_still_rejects_different_answers(ex, output, expected):
    assert ex.exact_match(output, expected) is False


def test_contains_is_case_and_whitespace_insensitive(ex):
    assert ex.contains("We will  REFUND\nyou within 5 days.", "refund you") is True
    assert ex.contains("We will replace it.", "refund") is False


def test_contains_is_lenient_about_negation_which_is_why_it_is_risky(ex):
    # A substring check cannot tell "billing" from "this is NOT billing". Know the trap.
    assert ex.contains("This is not billing", "billing") is True


def test_contains_rejects_an_empty_expectation(ex):
    # '' is "in" every string, so an empty gold answer would silently pass every output.
    with pytest.raises(ValueError):
        ex.contains("anything", "")


# ---------------------------------------------------------------------------- exercise 2 ----
@pytest.mark.parametrize(
    ("output", "expected", "ok"),
    [
        ("The total is $1,250.50.", 1250.5, True),
        ("about 1,262 dollars", 1250, True),  # 0.96% off: inside the default 1%
        ("about 1,300 dollars", 1250, False),  # 4% off
        ("Change: -3.5%", -3.5, True),
        ("no figures here", 10, False),
        ("In 2024 it was 1250", 1250, False),  # the FIRST number is 2024: know this limitation
    ],
)
def test_numeric_match_default_tolerance(ex, output, expected, ok):
    assert ex.numeric_match(output, expected) is ok


def test_numeric_match_tolerances_are_adjustable(ex):
    assert ex.numeric_match("1300", 1250, rel_tol=0.05) is True
    assert ex.numeric_match("1251", 1250, rel_tol=0.0) is False
    assert ex.numeric_match("0.004", 0, rel_tol=0.01) is False, "relative tolerance of 0 is 0"
    assert ex.numeric_match("0.004", 0, abs_tol=0.01) is True


def test_json_has_fields_accepts_plain_and_fenced_json(ex):
    required = {"label": str, "confidence": float}
    assert ex.json_has_fields('{"label": "bug", "confidence": 0.9, "extra": 1}', required) is True
    fenced = '```json\n{"label": "bug", "confidence": 0.9}\n```'
    assert ex.json_has_fields(fenced, required) is True


@pytest.mark.parametrize(
    "output",
    [
        '{"label": "bug"}',  # missing key
        '{"label": 3, "confidence": 0.9}',  # wrong type
        'Sure! {"label": "bug", "confidence": 0.9}',  # prose around it: strict means strict
        "not json at all",
        '["label", "confidence"]',  # JSON, but not an object
        "",
    ],
)
def test_json_has_fields_rejects_bad_output(ex, output):
    assert ex.json_has_fields(output, {"label": str, "confidence": float}) is False


def test_json_has_fields_does_not_let_a_bool_pass_as_an_int(ex):
    assert ex.json_has_fields('{"count": true}', {"count": int}) is False
    assert ex.json_has_fields('{"count": 3}', {"count": int}) is True
    assert ex.json_has_fields('{"ok": true}', {"ok": bool}) is True


# ---------------------------------------------------------------------------- exercise 3 ----
Y_TRUE = ["a", "a", "a", "b", "b", "c"]
Y_PRED = ["a", "a", "b", "b", "c", "c"]


def test_precision_recall_f1(ex):
    a = ex.precision_recall_f1(Y_TRUE, Y_PRED, "a")
    assert (a.precision, a.recall, a.support) == (pytest.approx(1.0), pytest.approx(2 / 3), 3)
    assert a.f1 == pytest.approx(0.8)
    b = ex.precision_recall_f1(Y_TRUE, Y_PRED, "b")
    assert (b.precision, b.recall, b.f1, b.support) == (0.5, 0.5, 0.5, 2)


def test_precision_recall_f1_never_divides_by_zero(ex):
    never_predicted = ex.precision_recall_f1(["a", "a"], ["b", "b"], "a")
    assert (never_predicted.precision, never_predicted.recall, never_predicted.f1) == (0, 0, 0)
    never_present = ex.precision_recall_f1(["b", "b"], ["a", "b"], "a")
    assert never_present.recall == 0.0 and never_present.support == 0
    assert never_present.precision == 0.0


def test_precision_recall_f1_rejects_mismatched_lengths(ex):
    with pytest.raises(ValueError):
        ex.precision_recall_f1(["a"], ["a", "b"], "a")


def test_confusion_matrix_rows_are_actual_columns_are_predicted(ex):
    m = ex.confusion_matrix(Y_TRUE, Y_PRED, ["a", "b", "c"])
    assert m["a"] == {"a": 2, "b": 1, "c": 0, ex.OTHER: 0}
    assert m["b"] == {"a": 0, "b": 1, "c": 1, ex.OTHER: 0}
    assert m["c"] == {"a": 0, "b": 0, "c": 1, ex.OTHER: 0}


def test_confusion_matrix_counts_unknown_predictions_in_the_other_column(ex):
    # A model that answers "Billing." or "I'm not sure" has still given an answer. Count it.
    m = ex.confusion_matrix(["a", "a"], ["a", "I'm not sure"], ["a", "b"])
    assert m["a"][ex.OTHER] == 1
    assert m["b"] == {"a": 0, "b": 0, ex.OTHER: 0}, "every row has every column, even all zeros"


def test_confusion_matrix_validates_its_input(ex):
    with pytest.raises(ValueError):
        ex.confusion_matrix(["zzz"], ["a"], ["a", "b"])  # a gold label that is not a label
    with pytest.raises(ValueError):
        ex.confusion_matrix(["a"], ["a", "a"], ["a"])


# ---------------------------------------------------------------------------- exercise 4 ----
def lookup_system(answers: dict[str, str]):
    return lambda text: answers[text]


def test_run_eval_grades_every_case_in_order(ex):
    cases = [
        case(ex, "1", "q1", "billing"),
        case(ex, "2", "q2", "bug"),
        case(ex, "3", "q3", "other"),
    ]
    report = ex.run_eval(cases, lookup_system({"q1": "billing", "q2": "billing", "q3": "other"}))
    assert [r.case.id for r in report.results] == ["1", "2", "3"]
    assert [r.passed for r in report.results] == [True, False, True]
    assert [r.output for r in report.results] == ["billing", "billing", "other"]
    assert report.n_passed == 2 and report.n_scored == 3
    assert report.accuracy == pytest.approx(2 / 3)


def test_run_eval_default_grader_is_exact_match_and_a_grader_can_be_swapped(ex):
    cases = [case(ex, "1", "q", "refund")]
    assert ex.run_eval(cases, lookup_system({"q": "Refund."})).accuracy == 1.0
    sentence = lookup_system({"q": "We will refund you."})
    assert ex.run_eval(cases, sentence).accuracy == 0.0
    assert ex.run_eval(cases, sentence, ex.contains).accuracy == 1.0


def test_run_eval_measures_latency_with_the_injected_timer(ex):
    class Clock:
        now = 100.0

        def __call__(self) -> float:
            return self.now

    clock = Clock()

    def slow_system(text: str) -> str:
        clock.now += {"a": 0.5, "b": 2.0}[text]
        return "x"

    report = ex.run_eval(
        [case(ex, "1", "a", "x"), case(ex, "2", "b", "x")], slow_system, timer=clock
    )
    assert [r.latency_s for r in report.results] == [pytest.approx(0.5), pytest.approx(2.0)]
    assert report.latency_p95_s == pytest.approx(2.0)


def test_run_eval_records_api_failures_instead_of_scoring_them_as_wrong(ex):
    def flaky(text: str) -> str:
        if text == "boom":
            raise api_error(500, "upstream exploded")
        return "bug"

    cases = [case(ex, "1", "ok", "bug"), case(ex, "2", "boom", "bug")]
    report = ex.run_eval(cases, flaky)
    failed = report.results[1]
    assert failed.output is None and failed.passed is False
    assert failed.error and "InternalServerError" in failed.error
    assert report.n_errors == 1 and report.n_scored == 1
    assert report.accuracy == 1.0, "an outage is not a wrong answer: leave it out of the accuracy"
    assert report.error_rate == pytest.approx(0.5)


def test_run_eval_does_not_hide_bugs_in_your_own_code(ex):
    def buggy(text: str) -> str:
        return {}["missing"]  # a KeyError is OUR bug, not an API outage

    with pytest.raises(KeyError):
        ex.run_eval([case(ex, "1", "q", "x")], buggy)


def test_run_eval_with_no_cases(ex):
    report = ex.run_eval([], lookup_system({}))
    assert report.results == [] and report.accuracy == 0.0


def test_run_eval_works_with_a_real_client_shaped_system(ex):
    client = FakeAnthropic(["billing", "bug"])

    def system(text: str) -> str:
        reply = client.messages.create(
            model="m", max_tokens=10, messages=[{"role": "user", "content": text}]
        )
        return text_of(reply)

    report = ex.run_eval([case(ex, "1", "a", "billing"), case(ex, "2", "b", "bug")], system)
    assert report.accuracy == 1.0 and len(client.calls) == 2


def test_accuracy_by_slice(ex):
    cases = [
        case(ex, "1", "a", "x", ("typo",)),
        case(ex, "2", "b", "x", ("typo", "short")),
        case(ex, "3", "c", "x", ("short",)),
        case(ex, "4", "d", "x"),
    ]
    out = {"a": "x", "b": "WRONG", "c": "x", "d": "WRONG"}
    report = ex.run_eval(cases, lookup_system(out))
    slices = ex.accuracy_by_slice(report)
    assert slices == {"short": pytest.approx(0.5), "typo": pytest.approx(0.5)}
    assert list(slices) == sorted(slices), "report slices in alphabetical order"


def test_accuracy_by_slice_skips_api_errors(ex):
    def system(text: str) -> str:
        if text == "boom":
            raise api_error(529, "overloaded")
        return "x"

    cases = [case(ex, "1", "a", "x", ("t",)), case(ex, "2", "boom", "x", ("t",))]
    assert ex.accuracy_by_slice(ex.run_eval(cases, system)) == {"t": 1.0}


# ---------------------------------------------------------------------------- exercise 5 ----
def test_wilson_matches_the_textbook_value(ex):
    low, high = ex.wilson_interval(8, 10)
    assert low == pytest.approx(0.4902, abs=1e-3)
    assert high == pytest.approx(0.9433, abs=1e-3)


def test_wilson_no_data_means_anything_is_possible(ex):
    assert ex.wilson_interval(0, 0) == (0.0, 1.0)


def test_wilson_stays_inside_zero_and_one_at_the_extremes(ex):
    low, high = ex.wilson_interval(0, 10)
    assert low == 0.0 and 0.2 < high < 0.4
    low, high = ex.wilson_interval(10, 10)
    assert high == 1.0 and 0.6 < low < 0.8, "even 10/10 does not prove 100%"


def test_wilson_more_data_means_a_tighter_interval(ex):
    small = ex.wilson_interval(8, 10)
    large = ex.wilson_interval(800, 1000)
    assert (large[1] - large[0]) < (small[1] - small[0]) / 5
    assert large[0] < 0.8 < large[1]


def test_wilson_contains_the_observed_rate(ex):
    for successes, n in [(1, 7), (13, 26), (24, 25)]:
        low, high = ex.wilson_interval(successes, n)
        assert low <= successes / n <= high


def test_wilson_rejects_impossible_counts(ex):
    for successes, n in [(11, 10), (-1, 10), (1, -2)]:
        with pytest.raises(ValueError):
            ex.wilson_interval(successes, n)


# ---------------------------------------------------------------------------- exercise 6 ----
def judge_reply(score: object, reasoning: str = "ok") -> str:
    return json.dumps({"reasoning": reasoning, "score": score})


def test_llm_judge_builds_a_clear_request(ex):
    client = FakeAnthropic([judge_reply(5)])
    ex.llm_judge(client, "What is 2+2?", "It is 4.", "Must state the number 4.")
    call = client.calls[0]
    assert call["system"] == ex.JUDGE_SYSTEM
    (message,) = call["messages"]
    body = message["content"]
    assert "<question>What is 2+2?</question>" in body
    assert "<answer>It is 4.</answer>" in body
    assert "<rubric>Must state the number 4.</rubric>" in body
    assert "<reference>" not in body, "no reference given, so do not send an empty tag"


def test_llm_judge_includes_the_reference_when_given(ex):
    client = FakeAnthropic([judge_reply(5)])
    ex.llm_judge(client, "q", "a", "r", reference="gold answer")
    assert "<reference>gold answer</reference>" in client.calls[0]["messages"][0]["content"]


def test_llm_judge_turns_a_score_into_a_verdict(ex):
    verdict = ex.llm_judge(FakeAnthropic([judge_reply(5, "Correct and complete.")]), "q", "a", "r")
    assert verdict == ex.Verdict(score=5, passed=True, reason="Correct and complete.", error=None)
    low = ex.llm_judge(FakeAnthropic([judge_reply(3)]), "q", "a", "r")
    assert low.score == 3 and low.passed is False, "the default pass mark is 4"
    lenient = ex.llm_judge(FakeAnthropic([judge_reply(3)]), "q", "a", "r", pass_score=3)
    assert lenient.passed is True


@pytest.mark.parametrize(
    "reply",
    [
        '```json\n{"reasoning": "fine", "score": 4}\n```',
        'Here is my verdict: {"reasoning": "fine", "score": 4} Hope that helps!',
    ],
)
def test_llm_judge_copes_with_chatty_replies(ex, reply):
    verdict = ex.llm_judge(FakeAnthropic([reply]), "q", "a", "r")
    assert verdict.score == 4 and verdict.passed is True


def test_llm_judge_unparseable_reply_is_an_error_not_a_fail(ex):
    verdict = ex.llm_judge(FakeAnthropic(["I think it is pretty good."]), "q", "a", "r")
    assert verdict.score is None and verdict.passed is None
    assert verdict.error and verdict.error.startswith("unparseable")


@pytest.mark.parametrize("bad_score", [7, 0, "4", True, 4.5, None])
def test_llm_judge_rejects_scores_outside_the_scale(ex, bad_score):
    verdict = ex.llm_judge(FakeAnthropic([judge_reply(bad_score)]), "q", "a", "r")
    assert verdict.score is None and verdict.passed is None
    assert verdict.error and "invalid score" in verdict.error


def test_llm_judge_does_not_swallow_api_errors(ex):
    client = FakeAnthropic([api_error(500, "down")])
    with pytest.raises(anthropic.InternalServerError):
        ex.llm_judge(client, "q", "a", "r")


def test_llm_judge_passes_model_and_max_tokens_through(ex):
    client = FakeAnthropic([judge_reply(4)])
    ex.llm_judge(client, "q", "a", "r", model="claude-haiku-5-5", max_tokens=99)
    assert client.calls[0]["model"] == "claude-haiku-5-5"
    assert client.calls[0]["max_tokens"] == 99


# ---------------------------------------------------------------------------- exercise 7 ----
def pair_reply(winner: str, reasoning: str = "because") -> str:
    return json.dumps({"reasoning": reasoning, "winner": winner})


def test_pairwise_asks_twice_with_the_positions_swapped(ex):
    client = FakeAnthropic([pair_reply("A"), pair_reply("B")])
    ex.pairwise_judge(client, "q", "FIRST answer", "SECOND answer", "be correct")
    assert len(client.calls) == 2
    for call in client.calls:
        assert call["system"] == ex.PAIR_SYSTEM
    first = client.calls[0]["messages"][0]["content"]
    second = client.calls[1]["messages"][0]["content"]
    assert re.search(r"<answer_a>FIRST answer</answer_a>", first)
    assert re.search(r"<answer_b>SECOND answer</answer_b>", first)
    assert re.search(r"<answer_a>SECOND answer</answer_a>", second)
    assert re.search(r"<answer_b>FIRST answer</answer_b>", second)
    assert "<rubric>be correct</rubric>" in first and "<question>q</question>" in second


def test_pairwise_a_consistent_winner_is_reported(ex):
    # Round 1: the judge prefers the answer shown first (our A).
    # Round 2 (swapped): it prefers the answer shown SECOND, which is again our A.
    verdict = ex.pairwise_judge(
        FakeAnthropic([pair_reply("A"), pair_reply("B")]), "q", "a", "b", "r"
    )
    assert verdict.winner == "A" and verdict.consistent is True
    verdict = ex.pairwise_judge(
        FakeAnthropic([pair_reply("B"), pair_reply("A")]), "q", "a", "b", "r"
    )
    assert verdict.winner == "B" and verdict.consistent is True


def test_pairwise_a_judge_that_always_says_a_is_position_biased(ex):
    verdict = ex.pairwise_judge(
        FakeAnthropic([pair_reply("A"), pair_reply("A")]), "q", "a", "b", "r"
    )
    assert verdict.winner == "tie" and verdict.consistent is False


def test_pairwise_agreeing_on_a_tie_is_consistent(ex):
    verdict = ex.pairwise_judge(
        FakeAnthropic([pair_reply("tie"), pair_reply("tie")]), "q", "a", "b", "r"
    )
    assert verdict.winner == "tie" and verdict.consistent is True


def test_pairwise_an_unusable_reply_is_never_a_win(ex):
    client = FakeAnthropic([pair_reply("A"), "no idea, sorry"])
    verdict = ex.pairwise_judge(client, "q", "a", "b", "r")
    assert verdict.winner == "tie" and verdict.consistent is False
    both_bad = ex.pairwise_judge(FakeAnthropic(["?", "?"]), "q", "a", "b", "r")
    assert both_bad.winner == "tie" and both_bad.consistent is False


def test_pairwise_keeps_both_reasons(ex):
    client = FakeAnthropic([pair_reply("A", "first reason"), pair_reply("B", "second reason")])
    verdict = ex.pairwise_judge(client, "q", "a", "b", "r")
    assert verdict.reasons == ("first reason", "second reason")


# ---------------------------------------------------------------------------- exercise 8 ----
BASE = {"accuracy": 0.90, "f1": 0.85, "latency_p95_s": 2.0, "error_rate": 0.01}


def test_gate_passes_when_nothing_changed(ex):
    result = ex.regression_gate(BASE, dict(BASE))
    assert result.passed is True and result.failures == ()
    assert all(d == pytest.approx(0) for d in result.deltas.values())


def test_gate_passes_on_improvement_and_on_small_dips_within_tolerance(ex):
    better = {"accuracy": 0.95, "f1": 0.90, "latency_p95_s": 1.0, "error_rate": 0.0}
    assert ex.regression_gate(BASE, better).passed is True
    dip = {**BASE, "accuracy": 0.89}  # -0.01 with the default tolerance of 0.02
    assert ex.regression_gate(BASE, dip).passed is True


def test_gate_allows_a_drop_of_exactly_the_tolerance(ex):
    # 0.90 - 0.88 is 0.020000000000000018 in floating point. That must not flip the verdict.
    assert ex.regression_gate({"accuracy": 0.90}, {"accuracy": 0.88}, 0.02).passed is True


def test_gate_fails_when_a_metric_drops_more_than_the_tolerance(ex):
    result = ex.regression_gate(BASE, {**BASE, "accuracy": 0.85})
    assert result.passed is False
    assert len(result.failures) == 1 and "accuracy" in result.failures[0]
    assert result.deltas["accuracy"] == pytest.approx(-0.05)


def test_gate_knows_which_metrics_are_lower_is_better(ex):
    slower = ex.regression_gate(BASE, {**BASE, "latency_p95_s": 2.5}, 0.1)
    assert slower.passed is False and "latency_p95_s" in slower.failures[0]
    faster = ex.regression_gate(BASE, {**BASE, "latency_p95_s": 0.5}, 0.1)
    assert faster.passed is True
    more_errors = ex.regression_gate(BASE, {**BASE, "error_rate": 0.10})
    assert more_errors.passed is False and "error_rate" in more_errors.failures[0]


def test_gate_lists_every_regression(ex):
    worse = {"accuracy": 0.5, "f1": 0.5, "latency_p95_s": 9.0, "error_rate": 0.5}
    assert len(ex.regression_gate(BASE, worse).failures) == 4


def test_gate_treats_a_missing_metric_as_a_failure(ex):
    current = {k: v for k, v in BASE.items() if k != "f1"}
    result = ex.regression_gate(BASE, current)
    assert result.passed is False
    assert "f1" in result.failures[0] and "missing" in result.failures[0]


def test_gate_ignores_new_metrics_that_have_no_baseline_yet(ex):
    result = ex.regression_gate(BASE, {**BASE, "brand_new_metric": 0.0})
    assert result.passed is True and "brand_new_metric" not in result.deltas


def test_gate_accepts_a_tolerance_per_metric(ex):
    tolerance = {"accuracy": 0.05}  # everything else: zero tolerance
    ok = ex.regression_gate(BASE, {**BASE, "accuracy": 0.86}, tolerance)
    assert ok.passed is True
    strict = ex.regression_gate(BASE, {**BASE, "f1": 0.84}, tolerance)
    assert strict.passed is False and "f1" in strict.failures[0]


def test_gate_rejects_a_negative_tolerance(ex):
    with pytest.raises(ValueError):
        ex.regression_gate(BASE, BASE, -0.1)
