"""Discovery-call simulator: practise asking a fictional customer good questions.

    uv run academy roleplay                 # the default persona, acme-support
    uv run academy roleplay globex-logistics

Two modes, picked automatically (see ``academy.runner.is_live``):

* LIVE     an LLM plays the customer. It is told the hidden facts and instructed to reveal one
           only when your question is specific enough. Each reply ends with a hidden
           ``[[revealed: F1, F3]]`` tag (stripped before you see it) so the debrief is accurate.
* OFFLINE  a deterministic customer: each hidden fact has keywords; a question containing one
           unlocks it. No API, no randomness -- the same questions always give the same call.

Persona files live in ``fde/simulations/*.md``. The format is documented in
``fde/simulations/README.md``. This module keeps the *pure* logic (parsing, matching, scoring,
prompt building) in small functions so it can be tested without a terminal or a network:
``run_roleplay`` only wires them to ``input()`` / ``print()`` (both injectable).

TS analogy: ``parse_persona`` is a zod schema + parser for a Markdown file; ``run_roleplay`` is
the thin REPL on top of it.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from academy import config
from academy.llm import friendly_api_errors, get_client, text_of
from academy.runner import console, is_live

SIMULATIONS_DIR = config.FDE_DIR / "simulations"
DEFAULT_PERSONA = "acme-support"
MAX_FACTS_PER_ANSWER = 2
LIVE_MAX_TOKENS = 4000

DONE_WORDS = {"/done", "/quit", "/exit", "done", "quit", "exit"}

DEFAULT_DEFLECTIONS = (
    "Hmm, I am not sure how to answer that usefully. Can you be more specific?",
    "That is a broad question. Which part of the workflow, the data or the people do you mean?",
    "I would have to think about that. What would you do with the answer?",
)

HELP_TEXT = """\
Commands:  /hint  nudge toward an area you have not explored   /status  how many facts so far
           /briefing  show the briefing again                  /done  end the call and get the debrief
Tip: ask open, specific questions ("walk me through the last ticket that went wrong").
Vague questions get vague answers."""


class PersonaError(ValueError):
    """The persona file is missing something the simulator needs."""


# =========================================================================== data model ====
@dataclass(frozen=True)
class Fact:
    """Something the customer knows but will only say if you ask about it."""

    id: str
    title: str
    keywords: tuple[str, ...]
    reveal: str
    points: int
    ask: str = ""  # an example question that would find it (shown in the debrief)
    why: str = ""  # why it matters to the project


@dataclass(frozen=True)
class Landmine:
    """A bad habit: if the learner does this, the customer reacts and the score drops."""

    id: str
    title: str
    triggers: tuple[str, ...]
    reaction: str
    penalty: int
    lesson: str = ""


@dataclass(frozen=True)
class RubricArea:
    name: str
    fact_ids: tuple[str, ...]
    great: str


@dataclass(frozen=True)
class Persona:
    id: str
    title: str
    customer: str
    speaker: str
    role: str
    style: str
    briefing: str
    opening: str
    problem: str
    facts: tuple[Fact, ...]
    landmines: tuple[Landmine, ...] = ()
    constraints: tuple[str, ...] = ()
    deflections: tuple[str, ...] = DEFAULT_DEFLECTIONS
    rubric: tuple[RubricArea, ...] = ()
    habits: tuple[str, ...] = ()

    @property
    def max_points(self) -> int:
        return sum(f.points for f in self.facts)

    def fact(self, fact_id: str) -> Fact | None:
        return next((f for f in self.facts if f.id == fact_id), None)

    def area_of(self, fact_id: str) -> str:
        for area in self.rubric:
            if fact_id in area.fact_ids:
                return area.name
        return ""


# ============================================================================== parsing ====
_FENCE_RE = re.compile(r"^```.*?^```[ \t]*$", re.S | re.M)
_FIELD_RE = re.compile(r"^-\s+\*\*([^*:]+?)\s*:\*\*\s*(.*)$")
_ID_HEADING_RE = re.compile(r"^([A-Z]\d+)\s*(?:[·:.\-–—]\s*)?(.*)$")
_IMAGE_RE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_LINK_RE = re.compile(r"\[([^\]]*)\]\([^)]*\)")


def strip_fences(markdown: str) -> str:
    """Remove fenced code blocks (Mermaid diagrams are not useful in a terminal)."""
    return _FENCE_RE.sub("", markdown)


def split_sections(markdown: str, prefix: str = "## ") -> list[tuple[str, str]]:
    """Split on headings that start with ``prefix``, ignoring lines inside code fences.

    Returns ``[(heading_text, body), ...]`` in file order. Text before the first heading is
    dropped. ``prefix="### "`` splits sub-sections.
    """
    sections: list[tuple[str, list[str]]] = []
    in_fence = False
    for line in markdown.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if not in_fence and line.startswith(prefix):
            sections.append((line[len(prefix) :].strip(), []))
        elif sections:
            sections[-1][1].append(line)
    return [(heading, "\n".join(body).strip("\n")) for heading, body in sections]


def find_section(sections: Sequence[tuple[str, str]], *starts: str) -> str | None:
    """Body of the first section whose heading starts with one of ``starts`` (case-insensitive)."""
    for heading, body in sections:
        low = heading.lower()
        if any(low.startswith(s) for s in starts):
            return body
    return None


def parse_fields(body: str) -> dict[str, str]:
    """Read ``- **Key:** value`` bullets into ``{"key": "value"}``.

    A line indented by two or more spaces that follows a bullet continues its value.
    """
    fields: dict[str, str] = {}
    last: str | None = None
    for line in body.splitlines():
        m = _FIELD_RE.match(line.strip()) if not line.startswith(" ") else None
        if m:
            key = m.group(1).strip().lower()
            fields[key] = m.group(2).strip()
            last = key
        elif last and line.startswith("  ") and line.strip():
            fields[last] += " " + line.strip()
        elif not line.strip():
            last = None
    return fields


def parse_list(text: str) -> tuple[str, ...]:
    """Comma-separated values; trims whitespace/backticks/quotes and drops empties."""
    return tuple(p.strip().strip("`\"'").strip() for p in text.split(",") if p.strip("`\"' "))


def parse_bullets(body: str) -> tuple[str, ...]:
    """Plain ``- item`` bullets (not ``- **Key:**`` fields), with continuation lines joined."""
    items: list[str] = []
    for line in body.splitlines():
        stripped = line.strip()
        if line.startswith("- ") and not _FIELD_RE.match(stripped):
            items.append(stripped[2:].strip())
        elif items and line.startswith("  ") and stripped and not stripped.startswith("- "):
            items[-1] += " " + stripped
    return tuple(items)


def unquote(text: str) -> str:
    """Strip the blockquote markers and surrounding quotes from a ``> "..."`` block."""
    lines = [ln.lstrip("> ").rstrip() for ln in text.strip().splitlines()]
    return " ".join(ln for ln in lines if ln).strip().strip('"“”').strip()


def plain_text(markdown: str) -> str:
    """Rough Markdown -> terminal text: drop code fences, images, link targets, bold/backticks."""
    text = strip_fences(markdown)
    text = _IMAGE_RE.sub("", text)
    text = _LINK_RE.sub(r"\1", text)
    text = text.replace("**", "").replace("`", "")
    text = re.sub(r"^>\s?", "", text, flags=re.M)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _parse_id_heading(heading: str) -> tuple[str, str]:
    m = _ID_HEADING_RE.match(heading.strip())
    if not m:
        raise PersonaError(f"heading {heading!r} must look like 'F1 · Title'")
    return m.group(1), m.group(2).strip() or m.group(1)


def _parse_int(value: str, what: str) -> int:
    try:
        return int(value.strip())
    except ValueError:
        raise PersonaError(f"{what}: expected a whole number, got {value!r}") from None


def _parse_rubric(body: str) -> tuple[RubricArea, ...]:
    """Rows of ``| Area | F1, F2 | what a great call does |`` (header and divider are skipped)."""
    rows: list[RubricArea] = []
    for line in body.splitlines():
        line = line.strip()
        if not line.startswith("|") or re.fullmatch(r"[|\s:\-]+", line):
            continue
        cells = [c.strip() for c in line.strip("|").split("|")]
        if len(cells) < 3 or cells[0].lower() == "area":
            continue
        ids = tuple(re.findall(r"[A-Z]\d+", cells[1]))
        rows.append(RubricArea(name=cells[0], fact_ids=ids, great=cells[2]))
    return tuple(rows)


def parse_persona(text: str, default_id: str = "") -> Persona:
    """Turn a persona Markdown file into a validated ``Persona`` (raises ``PersonaError``)."""
    sections = split_sections(text)
    card = parse_fields(find_section(sections, "persona card") or "")
    title_match = re.search(r"^# (.+)$", text, re.M)
    persona_id = card.get("id", default_id).strip()
    if not persona_id:
        raise PersonaError("missing '- **id:** ...' in the 'Persona card' section")

    opening = unquote(find_section(sections, "opening") or "")
    if not opening:
        raise PersonaError("missing the 'Opening' section (what the customer says first)")

    facts: list[Fact] = []
    for heading, body in split_sections(find_section(sections, "hidden facts") or "", "### "):
        fid, title = _parse_id_heading(heading)
        f = parse_fields(body)
        keywords = parse_list(f.get("keywords", ""))
        if not keywords:
            raise PersonaError(f"fact {fid}: needs '- **Keywords:** a, b, c'")
        if not f.get("reveal"):
            raise PersonaError(f"fact {fid}: needs '- **Reveal:** ...'")
        facts.append(
            Fact(
                id=fid,
                title=title,
                keywords=keywords,
                reveal=f["reveal"],
                points=_parse_int(f.get("points", "0"), f"fact {fid} points"),
                ask=f.get("ask", "").strip('"“” '),
                why=f.get("why it matters", ""),
            )
        )
    if not facts:
        raise PersonaError("no hidden facts found under '## Hidden facts' (### F1 · Title ...)")
    ids = [f.id for f in facts]
    if len(set(ids)) != len(ids):
        raise PersonaError(f"duplicate fact ids: {ids}")

    landmines: list[Landmine] = []
    for heading, body in split_sections(find_section(sections, "landmines") or "", "### "):
        lid, title = _parse_id_heading(heading)
        f = parse_fields(body)
        triggers = parse_list(f.get("triggers", ""))
        if not triggers or not f.get("reaction"):
            raise PersonaError(f"landmine {lid}: needs Triggers and Reaction")
        landmines.append(
            Landmine(
                id=lid,
                title=title,
                triggers=triggers,
                reaction=f["reaction"],
                penalty=_parse_int(f.get("penalty", "5"), f"landmine {lid} penalty"),
                lesson=f.get("lesson", ""),
            )
        )

    rubric = _parse_rubric(find_section(sections, "scoring rubric") or "")
    for area in rubric:
        unknown = [i for i in area.fact_ids if i not in ids]
        if unknown:
            raise PersonaError(f"rubric area {area.name!r} refers to unknown facts {unknown}")

    deflections = parse_bullets(find_section(sections, "deflections") or "")
    return Persona(
        id=persona_id,
        title=title_match.group(1).strip() if title_match else persona_id,
        customer=card.get("customer", persona_id),
        speaker=card.get("speaker", "the customer"),
        role=card.get("role", ""),
        style=card.get("style", ""),
        briefing=plain_text(find_section(sections, "briefing") or ""),
        opening=opening,
        problem=plain_text(
            find_section(sections, "the business problem", "business problem") or ""
        ),
        facts=tuple(facts),
        landmines=tuple(landmines),
        constraints=parse_bullets(find_section(sections, "constraints") or ""),
        deflections=deflections or DEFAULT_DEFLECTIONS,
        rubric=rubric,
        habits=parse_bullets(find_section(sections, "what a great call also does") or ""),
    )


# ---------------------------------------------------------------- finding persona files ----
def list_personas(directory: Path | None = None) -> list[str]:
    """Persona ids available on disk (file stems), excluding the README."""
    directory = directory or SIMULATIONS_DIR
    if not directory.is_dir():
        return []
    return sorted(p.stem for p in directory.glob("*.md") if p.stem.lower() != "readme")


def resolve_persona_name(name: str, available: Sequence[str]) -> str | None:
    """Exact match first (case/underscore/.md insensitive), then a unique prefix match."""
    key = name.strip().lower().removesuffix(".md").replace("_", "-")
    if key in available:
        return key
    hits = [a for a in available if a.startswith(key)] if key else []
    return hits[0] if len(hits) == 1 else None


def load_persona(name: str, directory: Path | None = None) -> Persona:
    """Load and validate ``<directory>/<name>.md``. Raises ``FileNotFoundError``/``PersonaError``."""
    directory = directory or SIMULATIONS_DIR
    resolved = resolve_persona_name(name, list_personas(directory))
    if resolved is None:
        raise FileNotFoundError(name)
    return parse_persona((directory / f"{resolved}.md").read_text(), default_id=resolved)


# ============================================================================== matching ====
def normalize(text: str) -> str:
    """Lowercase, straighten apostrophes, collapse whitespace."""
    text = text.lower().replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", text).strip()


def keyword_matches(keyword: str, text: str) -> bool:
    """Does ``keyword`` (a word or phrase) occur in ``text`` as a whole word?

    Plural/inflected forms count ("invoice" matches "invoices"), but "sla" does not match
    "slack". Matching is case-insensitive.
    """
    kw = normalize(keyword)
    if not kw:
        return False
    pattern = r"(?<!\w)" + re.escape(kw) + r"(?:s|es|ed|ing|d)?(?!\w)"
    return re.search(pattern, normalize(text)) is not None


def matched_keywords(keywords: Sequence[str], text: str) -> list[str]:
    return [k for k in keywords if keyword_matches(k, text)]


def match_facts(persona: Persona, question: str, limit: int = MAX_FACTS_PER_ANSWER) -> list[Fact]:
    """Facts unlocked by this question: most keyword hits first, at most ``limit``."""
    scored = [
        (len(matched_keywords(f.keywords, question)), i, f) for i, f in enumerate(persona.facts)
    ]
    hits = [t for t in scored if t[0] > 0]
    hits.sort(key=lambda t: (-t[0], t[1]))
    return [f for _, _, f in hits[:limit]]


def match_landmines(persona: Persona, text: str) -> list[Landmine]:
    return [lm for lm in persona.landmines if matched_keywords(lm.triggers, text)]


# ================================================================================ session ====
@dataclass
class Session:
    """Everything that changes during one call."""

    persona: Persona
    live: bool = False
    revealed: set[str] = field(default_factory=set)
    landmines_hit: set[str] = field(default_factory=set)
    turns: int = 0
    misses: int = 0
    transcript: list[tuple[str, str]] = field(default_factory=list)


def landmine_reactions(session: Session, question: str) -> list[str]:
    """Record newly triggered landmines on the session and return the reactions to show."""
    reactions: list[str] = []
    for lm in match_landmines(session.persona, question):
        if lm.id not in session.landmines_hit:
            session.landmines_hit.add(lm.id)
            reactions.append(lm.reaction)
    return reactions


def offline_reply(session: Session, question: str) -> str:
    """The deterministic customer: answer from the hidden-fact keywords, deflect otherwise."""
    persona = session.persona
    session.turns += 1
    parts: list[str] = []
    for fact in match_facts(persona, question):
        prefix = "As I said earlier: " if fact.id in session.revealed else ""
        parts.append(prefix + fact.reveal)
        session.revealed.add(fact.id)
    if not parts:
        deflections = persona.deflections or DEFAULT_DEFLECTIONS
        parts.append(deflections[session.misses % len(deflections)])
        session.misses += 1
    parts.extend(landmine_reactions(session, question))
    reply = "\n".join(parts)
    session.transcript += [("you", question), ("customer", reply)]
    return reply


# ============================================================================ live prompt ====
REVEAL_TAG_RE = re.compile(r"\[\[\s*revealed\s*:\s*([^\]]*?)\s*\]\]", re.I)


def split_reveal_tag(text: str) -> tuple[str, list[str] | None]:
    """Separate the model's reply from its ``[[revealed: F1, F3]]`` bookkeeping tag.

    Returns ``(clean_text, ids)``. ``ids`` is ``None`` when the tag is missing (the caller
    then falls back to keyword matching) and ``[]`` for ``[[revealed: none]]``.
    """
    found = REVEAL_TAG_RE.findall(text)
    clean = REVEAL_TAG_RE.sub("", text).strip()
    if not found:
        return clean, None
    ids: list[str] = []
    for chunk in found:
        for token in re.split(r"[,\s]+", chunk.strip()):
            token = token.upper()
            if re.fullmatch(r"[A-Z]\d+", token) and token not in ids:
                ids.append(token)
    return clean, ids


def build_system_prompt(persona: Persona) -> str:
    """The instructions that turn an LLM into this customer (and keep the facts hidden)."""
    facts = "\n".join(
        f'- {f.id} "{f.title}". Say it like this: {f.reveal}\n'
        f"  Unlock it ONLY if the learner's question is about: {', '.join(f.keywords)}."
        for f in persona.facts
    )
    landmines = "\n".join(
        f"- If the learner does this ({', '.join(lm.triggers)}): {lm.reaction}"
        for lm in persona.landmines
    )
    constraints = "\n".join(f"- {c}" for c in persona.constraints)
    return f"""\
You are role-playing a customer on a discovery call, to train a Forward Deployed Engineer.
You are {persona.speaker}, {persona.role} at {persona.customer} (fictional). Speaking style: {persona.style}

The learner plays the FDE. They are trying to understand your problem well enough to scope a
project. You are busy, honest and helpful, but you do not volunteer things nobody asked about.

THE SITUATION (what you may say freely when asked about it)
{persona.problem}

You opened the call with: "{persona.opening}"

HIDDEN FACTS (you know these, but they stay hidden until the learner earns them)
{facts}

CONSTRAINTS YOU LIVE WITH (mention only when relevant)
{constraints or "- (none)"}

BEHAVIOURS TO REACT TO
{landmines or "- (none)"}

RULES
1. Stay in character at all times. Never mention that you are an AI, a simulation, a rubric,
   scores, or fact ids in your spoken reply.
2. Reveal a hidden fact only when the learner's latest message asks about its topic specifically
   enough. The keyword lists are hints, not magic words. Vague or generic questions ("tell me more",
   "anything else?", "what are the challenges?") get a short, honest, general answer that does NOT
   unlock any hidden fact. Reveal at most two facts per reply.
3. Never invent details that contradict the facts above. If asked something not covered, answer
   plausibly but briefly, or say you would need to check with a named colleague.
4. Talk like a real, busy person: one to four sentences, plain words, no bullet lists.
5. After your spoken reply, on a new line, write exactly [[revealed: F1, F3]] listing the ids of
   hidden facts whose substance you disclosed in THIS reply, or [[revealed: none]]. The learner
   never sees this line.
"""


def live_reply(client: Any, session: Session, question: str, history: list[dict[str, Any]]) -> str:
    """Ask the LLM-customer for one reply. ``history`` is the running Messages-API list.

    The user turn is rolled back if the call fails, so a retry never sends two user turns in a
    row (the same rule as module 07's Conversation).
    """
    session.turns += 1
    history.append({"role": "user", "content": question})
    try:
        response = client.messages.create(
            model=config.MODEL,
            max_tokens=LIVE_MAX_TOKENS,
            system=build_system_prompt(session.persona),
            output_config={"effort": "low"},
            messages=history,
        )
    except BaseException:
        history.pop()
        session.turns -= 1
        raise
    raw = text_of(response).strip()
    clean, tagged = split_reveal_tag(raw)
    if not clean:
        history.pop()
        session.turns -= 1
        return "(The customer pauses. Try rephrasing your question.)"
    history.append({"role": "assistant", "content": raw})
    if tagged is None:  # the model forgot the tag: fall back to keyword matching
        tagged = [f.id for f in match_facts(session.persona, question)]
    session.revealed.update(i for i in tagged if session.persona.fact(i))
    landmine_reactions(session, question)  # the LLM already reacted; this just records them
    session.transcript += [("you", question), ("customer", clean)]
    return clean


# ================================================================================ scoring ====
@dataclass(frozen=True)
class Score:
    points: int
    max_points: int
    penalty: int
    found: tuple[Fact, ...]
    missed: tuple[Fact, ...]
    landmines: tuple[Landmine, ...]

    @property
    def label(self) -> str:
        pct = 100 * self.points / self.max_points if self.max_points else 0
        if pct >= 85:
            return "Excellent: you would walk into the real call well prepared."
        if pct >= 65:
            return "Solid: you found the main risks. Read what you missed."
        if pct >= 40:
            return "Getting there: you asked about the workflow but skipped some big areas."
        return "Keep practising: slow down and ask open, specific questions."


def score_call(persona: Persona, revealed: set[str], landmines_hit: set[str]) -> Score:
    """Points = value of the facts you uncovered, minus landmine penalties (never below 0)."""
    found = tuple(f for f in persona.facts if f.id in revealed)
    missed = tuple(f for f in persona.facts if f.id not in revealed)
    hit = tuple(lm for lm in persona.landmines if lm.id in landmines_hit)
    penalty = sum(lm.penalty for lm in hit)
    points = max(0, sum(f.points for f in found) - penalty)
    return Score(points, persona.max_points, penalty, found, missed, hit)


def next_hint(persona: Persona, revealed: set[str]) -> str:
    """Name an area (not a fact) the learner has not explored yet."""
    for fact in persona.facts:
        if fact.id not in revealed:
            area = persona.area_of(fact.id) or fact.title
            return f"You have not really explored: {area}."
    return "You have found everything. Consider wrapping up with a summary and next steps."


def _questions(n: int) -> str:
    return f"{n} question" + ("" if n == 1 else "s")


def format_debrief(persona: Persona, session: Session) -> str:
    """The end-of-call report: score, facts found, facts missed (with the question that finds them)."""
    score = score_call(persona, session.revealed, session.landmines_hit)
    mode = "live LLM customer" if session.live else "offline keyword customer"
    lines = [
        "",
        "=" * 64,
        f"DEBRIEF  {persona.title}  ({mode}, {_questions(session.turns)})",
        "=" * 64,
        f"Score: {score.points}/{score.max_points}"
        + (f"  (includes -{score.penalty} for landmines)" if score.penalty else ""),
        score.label,
        "",
        f"Found ({len(score.found)}/{len(persona.facts)}):",
    ]
    lines += [f"  [x] {f.id} {f.title} (+{f.points})" for f in score.found] or ["  (none yet)"]
    if score.missed:
        lines += ["", "Missed, and the kind of question that finds it:"]
        for f in score.missed:
            lines.append(f"  [ ] {f.id} {f.title} (+{f.points})")
            if f.ask:
                lines.append(f'      ask: "{f.ask}"')
            lines.append(f"      the customer would have said: {f.reveal}")
            if f.why:
                lines.append(f"      why it matters: {f.why}")
    if score.landmines:
        lines += ["", "Landmines you stepped on:"]
        for lm in score.landmines:
            lines.append(f"  !! {lm.title} (-{lm.penalty})")
            if lm.lesson:
                lines.append(f"     {lm.lesson}")
    if persona.rubric:
        lines += ["", "Rubric, area by area:"]
        have = {f.id for f in score.found}
        for area in persona.rubric:
            got = sum(1 for i in area.fact_ids if i in have)
            lines.append(f"  {got}/{len(area.fact_ids)}  {area.name}: {area.great}")
    if persona.habits:
        lines += ["", "A great call also:"]
        lines += [f"  - {h}" for h in persona.habits]
    lines.append("")
    return "\n".join(lines)


# ================================================================================== runner ====
@dataclass(frozen=True)
class RoleplayResult:
    persona_id: str
    live: bool
    turns: int
    revealed: frozenset[str]
    missed: frozenset[str]
    landmines: frozenset[str]
    points: int
    max_points: int


def _default_output(text: str) -> None:
    console.print(text, markup=False, highlight=False, soft_wrap=True)


def run_roleplay(
    persona: str = DEFAULT_PERSONA,
    *,
    input_fn: Callable[[str], str] = input,
    output_fn: Callable[[str], None] | None = None,
    client: Any | None = None,
    live: bool | None = None,
    personas_dir: Path | None = None,
) -> RoleplayResult:
    """Run one discovery call in the terminal and print the debrief at the end.

    ``live=None`` picks the mode from the environment (``academy.runner.is_live``). Tests pass
    ``live=False``/``True`` plus fake ``input_fn``/``output_fn``/``client`` so nothing touches the
    network or the keyboard. Ending the input (Ctrl-D / EOF) also ends the call.
    """
    out = output_fn or _default_output
    directory = personas_dir or SIMULATIONS_DIR
    available = list_personas(directory)
    resolved = resolve_persona_name(persona, available)
    if resolved is None:
        out(f"No persona called {persona!r}. Available: {', '.join(available) or '(none)'}")
        raise SystemExit(2)
    try:
        spec = load_persona(resolved, directory)
    except PersonaError as exc:
        out(f"The persona file {resolved}.md is not valid: {exc}")
        raise SystemExit(2) from None

    use_live = is_live() if live is None else live
    session = Session(persona=spec, live=use_live)
    history: list[dict[str, Any]] = []
    if use_live:
        client = client if client is not None else get_client()
        # The Messages API wants the first turn to be `user`: a stage direction, then the opening.
        history += [
            {"role": "user", "content": "(The call connects. Open the conversation.)"},
            {"role": "assistant", "content": f"{spec.opening}\n[[revealed: none]]"},
        ]
        mode_line = "LIVE mode: an LLM plays the customer (costs a few cents)."
    else:
        mode_line = "OFFLINE mode: a keyword-matching customer. Specific questions unlock facts."

    out(f"Discovery call: {spec.title}")
    out(mode_line)
    out("")
    out(spec.briefing)
    out("")
    out(HELP_TEXT)
    out("")
    out(f"{spec.speaker} ({spec.role}): {spec.opening}")

    def converse() -> None:
        while True:
            try:
                raw = input_fn("\nyou> ")
            except (EOFError, KeyboardInterrupt):
                out("")
                return
            question = raw.strip()
            if not question:
                continue
            low = question.lower()
            if low in DONE_WORDS:
                return
            if low == "/help":
                out(HELP_TEXT)
            elif low == "/hint":
                out(f"hint: {next_hint(spec, session.revealed)}")
            elif low == "/status":
                out(
                    f"{len(session.revealed)} of {len(spec.facts)} hidden facts uncovered "
                    f"after {_questions(session.turns)}."
                )
            elif low == "/briefing":
                out(spec.briefing)
            elif use_live:
                reply = live_reply(client, session, question, history)
                out(f"\n{spec.speaker}: {reply}")
            else:
                out(f"\n{spec.speaker}: {offline_reply(session, question)}")

    try:
        if use_live:
            with friendly_api_errors():
                converse()
        else:
            converse()
    finally:  # even if the API fails mid-call, you still get the debrief for what you did
        out(format_debrief(spec, session))
    score = score_call(spec, session.revealed, session.landmines_hit)
    return RoleplayResult(
        persona_id=spec.id,
        live=use_live,
        turns=session.turns,
        revealed=frozenset(session.revealed),
        missed=frozenset(f.id for f in score.missed),
        landmines=frozenset(session.landmines_hit),
        points=score.points,
        max_points=score.max_points,
    )
