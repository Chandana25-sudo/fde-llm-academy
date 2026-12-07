"""Tests for the discovery-call simulator (src/academy/roleplay.py).

All offline: no network, no real keyboard, no API key. ``run_roleplay`` takes injectable
``input_fn`` / ``output_fn`` / ``client`` so a whole call can be scripted.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import pytest

from academy import roleplay
from academy.fakes import FakeAnthropic, api_error
from academy.roleplay import (
    Persona,
    PersonaError,
    Session,
    build_system_prompt,
    format_debrief,
    keyword_matches,
    list_personas,
    load_persona,
    match_facts,
    match_landmines,
    next_hint,
    offline_reply,
    parse_fields,
    parse_list,
    parse_persona,
    resolve_persona_name,
    run_roleplay,
    score_call,
    split_reveal_tag,
    split_sections,
)

MINI = """\
# Mini Co: demo

## Briefing

Hello **there**. See [the guide](../04.md).

```mermaid
flowchart LR
    A["x"] --> B["y"]
```

## Persona card

- **id:** mini
- **customer:** Mini Co
- **speaker:** Sam Rivers
- **role:** Ops lead
- **style:** brisk

## Opening

> "Hi, thanks for coming. We have a problem."

## The business problem

Things are slow.

## Hidden facts

### F1 · Volume
- **Points:** 60
- **Keywords:** volume, per day, how many orders
- **Ask:** "How many orders per day do you get?"
- **Reveal:** About 500 orders a day.
- **Why it matters:** sizing.

### F2 · Budget
- **Points:** 40
- **Keywords:** budget, how much money, spend
- **Reveal:** Around ten thousand a month.

## Constraints

- No weekends.

## Landmines

### L1 · Over-promising
- **Triggers:** guarantee, 100%
- **Penalty:** 10
- **Reaction:** Great, I will tell my boss it is guaranteed.
- **Lesson:** never promise accuracy.

## Deflections

- Be more specific, please.
- Could you narrow that down?

## Scoring rubric

| Area | Facts | What a great call does |
|---|---|---|
| Sizing | F1 | Asks about volume |
| Money | F2 | Asks about budget |

## What a great call also does

- Says the problem back.
"""


@pytest.fixture
def mini() -> Persona:
    return parse_persona(MINI)


def scripted(*lines: str):
    """An input() stand-in that returns each line, then raises EOFError (like Ctrl-D)."""
    queue = list(lines)

    def _input(_prompt: str = "") -> str:
        if not queue:
            raise EOFError
        return queue.pop(0)

    return _input


class Out:
    """An output callable that remembers everything it was asked to print."""

    def __init__(self) -> None:
        self.lines: list[str] = []

    def __call__(self, text: str) -> None:
        self.lines.append(text)

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


# ============================================================================ parsing ====
def test_split_sections_ignores_headings_inside_code_fences() -> None:
    md = "## One\nbody\n```\n## not a heading\n```\n## Two\nmore"
    assert [h for h, _ in split_sections(md)] == ["One", "Two"]
    assert "not a heading" in split_sections(md)[0][1]


def test_parse_fields_and_continuations() -> None:
    body = "- **Points:** 12\n- **Reveal:** one\n  and two\n- **Keywords:** a, b"
    assert parse_fields(body) == {"points": "12", "reveal": "one and two", "keywords": "a, b"}


def test_parse_list_trims_quotes_and_empties() -> None:
    assert parse_list("alpha, `beta` ,  ,'gamma'") == ("alpha", "beta", "gamma")


def test_parse_persona_reads_everything(mini: Persona) -> None:
    assert mini.id == "mini"
    assert mini.speaker == "Sam Rivers"
    assert mini.opening == "Hi, thanks for coming. We have a problem."
    assert [f.id for f in mini.facts] == ["F1", "F2"]
    assert mini.facts[0].keywords == ("volume", "per day", "how many orders")
    assert mini.facts[0].ask == "How many orders per day do you get?"
    assert mini.max_points == 100
    assert mini.landmines[0].penalty == 10
    assert mini.deflections == ("Be more specific, please.", "Could you narrow that down?")
    assert [(a.name, a.fact_ids) for a in mini.rubric] == [("Sizing", ("F1",)), ("Money", ("F2",))]
    assert mini.constraints == ("No weekends.",)
    assert mini.habits == ("Says the problem back.",)
    assert mini.area_of("F2") == "Money"


def test_briefing_is_terminal_friendly(mini: Persona) -> None:
    assert "mermaid" not in mini.briefing
    assert "flowchart" not in mini.briefing
    assert "**" not in mini.briefing
    assert "[the guide]" not in mini.briefing
    assert "See the guide." in mini.briefing


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ("- **Keywords:** volume, per day, how many orders\n", "", "Keywords"),
        ("### F2 · Budget", "### F1 · Budget", "duplicate"),
        ("| Money | F2 |", "| Money | F9 |", "unknown facts"),
        ("- **id:** mini\n", "", "id"),
        ("## Opening", "## Something else", "Opening"),
    ],
)
def test_parse_persona_rejects_broken_files(old: str, new: str, message: str) -> None:
    with pytest.raises(PersonaError, match=message):
        parse_persona(MINI.replace(old, new))


def test_parse_persona_needs_hidden_facts() -> None:
    text = MINI.split("## Hidden facts")[0] + "## Hidden facts\n"
    with pytest.raises(PersonaError, match="no hidden facts"):
        parse_persona(text)


def test_default_id_comes_from_the_file_name() -> None:
    text = MINI.replace("- **id:** mini\n", "")
    assert parse_persona(text, default_id="from-file").id == "from-file"


# ============================================================================ matching ====
@pytest.mark.parametrize(
    ("keyword", "text", "expected"),
    [
        ("invoice", "How many invoices do you get?", True),
        ("per day", "tickets PER DAY?", True),
        ("sla", "we talk on slack", False),
        ("sla", "what is the SLA?", True),
        ("100%", "I can promise 100% accuracy", True),
        ("it's safe", "It’s safe, trust me", True),
        ("api", "the capital of france", False),
        ("", "anything", False),
    ],
)
def test_keyword_matches(keyword: str, text: str, expected: bool) -> None:
    assert keyword_matches(keyword, text) is expected


def test_match_facts_orders_by_hits_and_caps_at_two() -> None:
    p = parse_persona(MINI)
    both = match_facts(p, "What is the volume per day, and the budget, how much money?")
    assert [f.id for f in both] == ["F1", "F2"]  # F1: 2 hits, F2: 2 hits -> file order
    assert [f.id for f in match_facts(p, "volume per day and budget", limit=1)] == ["F1"]
    assert match_facts(p, "Tell me about your business") == []


def test_match_landmines(mini: Persona) -> None:
    assert [lm.id for lm in match_landmines(mini, "I guarantee it")] == ["L1"]
    assert match_landmines(mini, "I will try my best") == []


# ================================================================================ offline ====
def test_offline_reply_reveals_and_records(mini: Persona) -> None:
    s = Session(persona=mini)
    reply = offline_reply(s, "How many orders per day?")
    assert "500 orders" in reply
    assert s.revealed == {"F1"}
    assert s.turns == 1


def test_offline_reply_repeats_with_a_reminder(mini: Persona) -> None:
    s = Session(persona=mini)
    offline_reply(s, "volume?")
    again = offline_reply(s, "what was the volume again?")
    assert again.startswith("As I said earlier:")


def test_offline_deflections_cycle_and_do_not_reveal(mini: Persona) -> None:
    s = Session(persona=mini)
    replies = [offline_reply(s, "Tell me more") for _ in range(3)]
    assert replies == [
        "Be more specific, please.",
        "Could you narrow that down?",
        "Be more specific, please.",
    ]
    assert s.revealed == set()


def test_offline_landmine_reacts_once_and_is_recorded(mini: Persona) -> None:
    s = Session(persona=mini)
    first = offline_reply(s, "We guarantee results")
    second = offline_reply(s, "I guarantee it again")
    assert "guaranteed" in first
    assert "guaranteed" not in second
    assert s.landmines_hit == {"L1"}


def test_offline_is_deterministic(mini: Persona) -> None:
    qs = ["hello", "volume per day", "budget", "guarantee", "anything else"]
    a, b = Session(persona=mini), Session(persona=mini)
    assert [offline_reply(a, q) for q in qs] == [offline_reply(b, q) for q in qs]


# ================================================================================ scoring ====
def test_score_call_adds_facts_and_subtracts_landmines(mini: Persona) -> None:
    sc = score_call(mini, {"F1"}, set())
    assert (sc.points, sc.max_points, sc.penalty) == (60, 100, 0)
    sc2 = score_call(mini, {"F1"}, {"L1"})
    assert sc2.points == 50
    assert [lm.id for lm in sc2.landmines] == ["L1"]
    assert score_call(mini, set(), {"L1"}).points == 0  # never negative


def test_next_hint_names_an_area_not_the_fact(mini: Persona) -> None:
    assert next_hint(mini, set()) == "You have not really explored: Sizing."
    assert "Money" in next_hint(mini, {"F1"})
    assert "found everything" in next_hint(mini, {"F1", "F2"})


def test_debrief_lists_found_missed_and_how_to_find_them(mini: Persona) -> None:
    s = Session(persona=mini, turns=3)
    s.revealed.add("F1")
    s.landmines_hit.add("L1")
    text = format_debrief(mini, s)
    assert "Score: 50/100" in text
    assert "[x] F1 Volume" in text
    assert "[ ] F2 Budget" in text
    assert "Around ten thousand a month." in text  # what they would have said
    assert "Over-promising" in text
    assert "1/1  Sizing" in text
    assert "0/1  Money" in text
    assert "Says the problem back." in text


# ================================================================================ live ====
@pytest.mark.parametrize(
    ("raw", "clean", "ids"),
    [
        ("Hi there.\n[[revealed: F1, F3]]", "Hi there.", ["F1", "F3"]),
        ("Hi there.\n[[revealed: none]]", "Hi there.", []),
        ("Hi there. [[ Revealed : f2 ]]", "Hi there.", ["F2"]),
        ("Just text", "Just text", None),
        ("[[revealed: F1]] a [[revealed: F2, F1]]", "a", ["F1", "F2"]),
    ],
)
def test_split_reveal_tag(raw: str, clean: str, ids: list[str] | None) -> None:
    assert split_reveal_tag(raw) == (clean, ids)


def test_system_prompt_contains_persona_facts_and_rules(mini: Persona) -> None:
    prompt = build_system_prompt(mini)
    assert "Sam Rivers" in prompt
    assert "About 500 orders a day." in prompt
    assert "volume, per day, how many orders" in prompt
    assert "Great, I will tell my boss it is guaranteed." in prompt
    assert "[[revealed:" in prompt
    assert "at most two facts" in prompt
    assert "No weekends." in prompt


@pytest.fixture(scope="module")
def mini_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A directory holding just mini.md, so tests never depend on the shipped personas."""
    directory = tmp_path_factory.mktemp("personas")
    (directory / "mini.md").write_text(MINI)
    return directory


@pytest.fixture
def live_call(mini_dir: Path):
    """Run a scripted LIVE call against the mini persona and return what was printed."""

    def call(client: FakeAnthropic, *lines: str, out: Out | None = None) -> Out:
        out = out or Out()
        run_roleplay(
            "mini",
            input_fn=scripted(*lines),
            output_fn=out,
            client=client,
            live=True,
            personas_dir=mini_dir,
        )
        return out

    return call


def test_live_call_sends_system_prompt_and_alternating_history_and_strips_the_tag(
    live_call: Callable[..., Out],
) -> None:
    client = FakeAnthropic(
        [
            "We handle about 500 a day.\n[[revealed: F1]]",
            "Roughly ten thousand a month.\n[[revealed: F2]]",
        ]
    )
    out = live_call(client, "How many orders per day?", "And the budget?", "/done")
    assert [c["messages"][-1]["content"] for c in client.calls] == [
        "How many orders per day?",
        "And the budget?",
    ]
    first = client.calls[0]
    assert "Sam Rivers" in first["system"]
    roles = [m["role"] for m in first["messages"]]
    assert roles == ["user", "assistant", "user"]  # starts with user, strictly alternating
    assert "temperature" not in first
    assert "[[revealed" not in out.text.split("DEBRIEF")[0]  # tag never shown to the learner
    assert "We handle about 500 a day." in out.text
    assert "Score: 100/100" in out.text


def test_live_history_grows_each_turn_and_keeps_the_tag_for_the_model(
    live_call: Callable[..., Out],
) -> None:
    client = FakeAnthropic(["One.\n[[revealed: none]]", "Two.\n[[revealed: none]]"])
    live_call(client, "q1", "q2")
    second_messages = client.calls[1]["messages"]
    assert [m["role"] for m in second_messages] == [
        "user",
        "assistant",
        "user",
        "assistant",
        "user",
    ]
    assert second_messages[3]["content"] == "One.\n[[revealed: none]]"


def test_live_falls_back_to_keywords_when_the_model_forgets_the_tag(
    live_call: Callable[..., Out],
) -> None:
    client = FakeAnthropic(["About 500 orders a day."])
    out = live_call(client, "What is your volume per day?", "/done")
    assert "Score: 60/100" in out.text


def test_live_ignores_made_up_fact_ids(live_call: Callable[..., Out]) -> None:
    client = FakeAnthropic(["Sure.\n[[revealed: F1, F99]]"])
    out = live_call(client, "hello there", "/done")
    assert "Score: 60/100" in out.text


def test_live_reply_rolls_back_the_user_turn_when_the_api_fails(mini: Persona) -> None:
    client = FakeAnthropic([api_error(500, "boom")])
    history: list[dict] = []
    s = Session(persona=mini, live=True)
    with pytest.raises(Exception, match="boom"):
        roleplay.live_reply(client, s, "hello", history)
    assert history == []
    assert s.turns == 0


def test_live_api_failure_still_prints_the_debrief(live_call: Callable[..., Out]) -> None:
    client = FakeAnthropic([api_error(500, "boom")])
    out = Out()
    with pytest.raises(Exception, match="boom"):
        live_call(client, "hello", out=out)
    assert "DEBRIEF" in out.text


def test_live_empty_reply_is_handled_gracefully(mini: Persona) -> None:
    client = FakeAnthropic(["[[revealed: none]]"])
    history: list[dict] = []
    s = Session(persona=mini, live=True)
    assert "rephras" in roleplay.live_reply(client, s, "hmm", history)
    assert history == []


# ============================================================================ the runner ====
def test_run_offline_call_end_to_end(mini_dir: Path) -> None:
    out = Out()
    result = run_roleplay(
        "mini",
        input_fn=scripted(
            "",  # blank lines are ignored
            "How many orders per day?",
            "/status",
            "/hint",
            "We guarantee it",
            "/done",
        ),
        output_fn=out,
        live=False,
        personas_dir=mini_dir,
    )
    assert "OFFLINE" in out.text
    assert "Sam Rivers (Ops lead): Hi, thanks for coming." in out.text
    assert "About 500 orders a day." in out.text
    assert "1 of 2 hidden facts uncovered" in out.text
    assert "hint: You have not really explored: Money." in out.text
    assert result.revealed == {"F1"}
    assert result.missed == {"F2"}
    assert result.landmines == {"L1"}
    assert (result.points, result.max_points) == (50, 100)
    assert result.turns == 2
    assert not result.live
    assert "Score: 50/100" in out.text


def test_eof_ends_the_call_with_a_debrief(mini_dir: Path) -> None:
    out = Out()
    result = run_roleplay(
        "mini", input_fn=scripted(), output_fn=out, live=False, personas_dir=mini_dir
    )
    assert result.turns == 0
    assert "DEBRIEF" in out.text


def test_keyboard_interrupt_ends_the_call_with_a_debrief(mini_dir: Path) -> None:
    def interrupted(_prompt: str = "") -> str:
        raise KeyboardInterrupt

    out = Out()
    run_roleplay("mini", input_fn=interrupted, output_fn=out, live=False, personas_dir=mini_dir)
    assert "DEBRIEF" in out.text


def test_unknown_persona_lists_the_available_ones(mini_dir: Path) -> None:
    out = Out()
    with pytest.raises(SystemExit) as exc:
        run_roleplay("nope", output_fn=out, live=False, personas_dir=mini_dir)
    assert exc.value.code == 2
    assert "Available: mini" in out.text


def test_resolve_persona_name() -> None:
    names = ["acme-support", "globex-logistics", "initech-insurance"]
    assert resolve_persona_name("acme-support", names) == "acme-support"
    assert resolve_persona_name("Acme_Support.md", names) == "acme-support"
    assert resolve_persona_name("glob", names) == "globex-logistics"
    assert resolve_persona_name("i", names) == "initech-insurance"
    assert resolve_persona_name("zzz", names) is None
    assert resolve_persona_name("", names) is None


def test_no_secrets_are_printed_or_sent(
    monkeypatch: pytest.MonkeyPatch, live_call: Callable[..., Out], mini_dir: Path
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-super-secret-value")
    client = FakeAnthropic(["Fine.\n[[revealed: none]]"])
    out = live_call(client, "hello", "/done")
    seen = out.text + repr(client.calls)
    assert "super-secret" not in seen
    offline = Out()
    run_roleplay(
        "mini", input_fn=scripted("hi"), output_fn=offline, live=False, personas_dir=mini_dir
    )
    assert "super-secret" not in offline.text


# ==================================================================== the shipped personas ====
SHIPPED = list_personas()


def test_the_three_course_personas_ship_with_the_default_first_class_citizen() -> None:
    assert {"acme-support", "globex-logistics", "initech-insurance"} <= set(SHIPPED)
    assert roleplay.DEFAULT_PERSONA in SHIPPED  # `academy roleplay` with no argument must work
    assert "readme" not in {s.lower() for s in SHIPPED}


@pytest.mark.parametrize("name", SHIPPED)
class TestShippedPersona:
    def test_parses_and_is_worth_exactly_100_points(self, name: str) -> None:
        p = load_persona(name)
        assert p.id == name
        assert p.max_points == 100
        assert len(p.facts) >= 8
        assert p.opening and p.briefing and p.problem

    def test_every_fact_is_fully_specified(self, name: str) -> None:
        for f in load_persona(name).facts:
            assert len(f.keywords) >= 4, f"{name} {f.id}: add more keywords"
            assert f.points > 0, f"{name} {f.id}: points"
            assert f.ask, f"{name} {f.id}: needs an Ask example"
            assert f.why, f"{name} {f.id}: needs 'Why it matters'"
            assert len(f.reveal) > 40, f"{name} {f.id}: reveal is too short"

    def test_every_fact_belongs_to_a_rubric_area(self, name: str) -> None:
        p = load_persona(name)
        in_rubric = {i for a in p.rubric for i in a.fact_ids}
        assert in_rubric == {f.id for f in p.facts}, f"{name}: rubric must cover every fact"

    def test_the_example_question_really_unlocks_its_own_fact(self, name: str) -> None:
        p = load_persona(name)
        for f in p.facts:
            unlocked = [m.id for m in match_facts(p, f.ask)]
            assert f.id in unlocked, f"{name} {f.id}: Ask {f.ask!r} unlocks {unlocked}"

    def test_vague_questions_unlock_nothing(self, name: str) -> None:
        p = load_persona(name)
        for q in (
            "Tell me more",
            "What are your challenges?",
            "Anything else I should know?",
            "Hello, thanks for your time",
            "Can you give me an overview?",
        ):
            assert match_facts(p, q) == [], f"{name}: {q!r} should not unlock a fact"

    def test_the_customers_deflections_never_contain_fact_keywords(self, name: str) -> None:
        """A deflection that hands out a fact's keywords would teach the wrong lesson."""
        p = load_persona(name)
        for line in p.deflections:
            assert match_facts(p, line) == [], f"{name}: {line!r} contains fact keywords"

    def test_landmines_are_triggerable_and_do_not_unlock_facts_by_accident(self, name: str) -> None:
        p = load_persona(name)
        assert p.landmines, f"{name}: needs at least one landmine"
        for lm in p.landmines:
            assert lm.penalty > 0 and lm.reaction and lm.lesson
            assert lm in match_landmines(p, f"well, {lm.triggers[0]} indeed")

    def test_a_perfect_call_scores_full_marks_and_a_silent_one_zero(self, name: str) -> None:
        p = load_persona(name)
        assert score_call(p, {f.id for f in p.facts}, set()).points == 100
        assert score_call(p, set(), set()).points == 0

    def test_asking_every_example_question_in_order_finds_everything_offline(
        self, name: str
    ) -> None:
        p = load_persona(name)
        out = Out()
        result = run_roleplay(
            name,
            input_fn=scripted(*[f.ask for f in p.facts], "/done"),
            output_fn=out,
            live=False,
        )
        assert result.points == 100
        assert result.missed == frozenset()
        assert result.landmines == frozenset()

    def test_system_prompt_builds_for_live_mode(self, name: str) -> None:
        p = load_persona(name)
        prompt = build_system_prompt(p)
        assert all(f.reveal in prompt for f in p.facts)
        assert p.speaker in prompt


# =================================================================================== the CLI ====
def test_cli_roleplay_runs_offline_with_piped_input(monkeypatch: pytest.MonkeyPatch) -> None:
    """`academy roleplay` with scripted stdin: the same path a learner takes, minus the keyboard."""
    from typer.testing import CliRunner

    from academy.cli import app

    monkeypatch.setattr(roleplay, "is_live", lambda: False)
    result = CliRunner().invoke(
        app,
        ["roleplay"],
        input="How many tickets do you get, and when are the peaks?\n/done\n",
    )
    assert result.exit_code == 0, result.output
    assert "OFFLINE" in result.output
    assert "18,000 tickets a month" in result.output  # the fact the question unlocked
    assert "DEBRIEF" in result.output


def test_cli_roleplay_unknown_persona_exits_nonzero(monkeypatch: pytest.MonkeyPatch) -> None:
    from typer.testing import CliRunner

    from academy.cli import app

    monkeypatch.setattr(roleplay, "is_live", lambda: False)
    result = CliRunner().invoke(app, ["roleplay", "does-not-exist"])
    assert result.exit_code == 2
    assert "acme-support" in result.output
