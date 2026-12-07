# Module 02 · Types, dataclasses & Pydantic

> **Phase:** Python  ·  **Time:** ~6 h  ·  **Needs:** module 01 (Python for TS devs)  ·  **API key:** not required
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline. ✅ The tests are your progress bar.

## 🎯 By the end of this module you can

- annotate Python with modern (3.11+) type hints and explain why they are **not** checked at runtime
- choose between a `dict`, `TypedDict`, `dataclass`, `Protocol` and Pydantic `BaseModel` for a given job
- model a closed set of values with `Enum` / `StrEnum` / `Literal`
- write a Pydantic v2 model with `Field` constraints, `field_validator` and `model_validator`
- use `model_validate`, `model_validate_json` and `model_dump`, and turn a `ValidationError` into a message a human can act on
- explain lax coercion vs `strict`, and parse a **discriminated union**
- export a model as JSON Schema with `model_json_schema()` and say how it becomes a Claude tool definition

> [!NOTE]
> **Why an FDE cares:** every customer integration is a boundary where data lies. The CSV export has
> `"seats": "N/A"`, the webhook adds a field on Tuesday, and an LLM returns `"priority": "Urgent!!"`.
> Pydantic is where you say *what a valid thing looks like*, once, and get clear errors back instead
> of a `KeyError` three layers down. It is also how you describe tools to Claude (module 09) and
> parse its structured answers (module 08). This is the most reused library in the whole course.

---

## 1. Type hints, modern edition

Python type hints are **annotations**: the interpreter stores them and ignores them. A checker
(`uv run pyright`, already a dev dependency here) reads them *before* you run the code.

| TypeScript | Python 3.11+ |
|---|---|
| `string`, `number`, `boolean` | `str`, `int` or `float`, `bool` |
| `string[]` | `list[str]` |
| `Record<string, number>` | `dict[str, int]` |
| `[string, number]` | `tuple[str, int]` (`tuple[int, ...]` for any length) |
| `string \| null` | `str \| None` |
| `"asc" \| "desc"` | `Literal["asc", "desc"]` |
| `any` / `unknown` | `Any` / `object` |
| `(x: number) => string` | `Callable[[int], str]` |
| `readonly` / `as const` | `frozen=True` (dataclass), `Final` |
| `enum Color { Red = "red" }` | `class Color(StrEnum): RED = "red"` |
| `function first<T>(xs: T[]): T` | `def first[T](xs: list[T]) -> T` (3.12) or `TypeVar` |
| `Promise<T>` | `Awaitable[T]` / `Coroutine` (module 04) |

```python
from __future__ import annotations  # lets hints refer to classes defined later


def total(prices: list[float], tax: float | None = None) -> float:
    return sum(prices) * (1 + (tax or 0))
```

> [!WARNING]
> `double("ab")` with `def double(x: int) -> int: return x * 2` happily returns `"abab"`. Hints
> never raise. If you need **runtime** checking of outside data, that is Pydantic's job (section 6).
> Old tutorials use `List`, `Dict`, `Optional[X]` from `typing`: on 3.11+ write `list`, `dict`, `X | None`.

## 2. How much does each tool guarantee?

![How much does each tool guarantee?](assets/m02-guarantee-ladder.svg)

1. A bare `dict` accepts anything: this is where most "KeyError at 2am" bugs start.
2. Type hints (`TypedDict`, `Protocol`) describe the shape for the type checker only; nothing is checked at runtime.
3. A `dataclass` gives you a real class with generated methods, but still trusts what you pass in.
4. Pydantic checks untrusted data at **runtime**, converts it, and can export a JSON Schema.

```mermaid
flowchart TD
    Q["I have some structured data"] --> U{"Does it come from outside?<br/>user, API, file, LLM"}
    U -->|yes| P["Pydantic BaseModel<br/>validate and convert"]
    U -->|no| N{"Do I need methods<br/>or immutability?"}
    N -->|yes| DC["dataclass<br/>frozen=True if read-only"]
    N -->|no| J{"Is it a dict whose shape<br/>I only want to document?"}
    J -->|yes| TD["TypedDict"]
    J -->|no| NT["NamedTuple or plain tuple"]
```

## 3. Dataclasses

`@dataclass` writes `__init__`, `__repr__` and `__eq__` from the field annotations. It is the
Python spelling of "a plain data class" for **trusted, internal** data.

```python
from dataclasses import dataclass, field


@dataclass(frozen=True)  # frozen: immutable and hashable, like `readonly`
class LineItem:
    description: str
    quantity: int = 1
    tags: tuple[str, ...] = ()  # immutable default is fine


@dataclass
class Invoice:
    customer: str
    # NEVER `items: list[LineItem] = []` (a ValueError, thank goodness)
    items: list[LineItem] = field(default_factory=list)
```

| Option | Effect |
|---|---|
| `frozen=True` | assignment raises `FrozenInstanceError`; instances are hashable |
| `order=True` | adds `<`, `>`: dataclasses sort by their fields in order |
| `slots=True` | smaller and faster; no accidental new attributes |
| `field(default_factory=...)` | a fresh default per instance (module 01's mutable-default trap) |
| `__post_init__` | runs after `__init__`; the place for hand-written checks |
| `replace(obj, x=1)` / `asdict(obj)` | copy-with-changes / convert to a dict |

A dataclass does **not** check types or convert: `Version(major="two")` is accepted. That gap is
exactly what Pydantic fills.

## 4. Enum and Literal: a closed set of values

```python
from enum import StrEnum
from typing import Literal


class Priority(StrEnum):  # members ARE strings
    LOW = "low"
    HIGH = "high"


Priority("high")  # <Priority.HIGH: 'high'>
Priority("critical")  # ValueError: 'critical' is not a valid Priority
Priority.HIGH == "high"  # True, and it JSON-encodes as "high"

Direction = Literal["asc", "desc"]  # the exact TS literal union, for the type checker
```

Use an `Enum` when the set deserves a name and iteration (`list(Priority)`); use `Literal` for a
small inline set (and as the **tag field** in a discriminated union, section 8).

## 5. Protocol, TypedDict, NamedTuple

| Tool | TypeScript analogue | Checked at runtime? | Use it for |
|---|---|---|---|
| `Protocol` | `interface` (structural) | only with `@runtime_checkable`, and only method *presence* | "anything with a `send()` method" |
| `TypedDict` | `{ name: string; age?: number }` | **no**: it is a plain `dict` | documenting JSON-shaped dicts you do not control |
| `NamedTuple` | `readonly [x: number, y: number]` | no | tiny immutable records, unpackable |

```python
from typing import Protocol, runtime_checkable


@runtime_checkable
class Notifier(Protocol):
    def send(self, to: str, message: str) -> bool: ...  # no `implements` anywhere


class SlackNotifier:  # matches by SHAPE
    def send(self, to: str, message: str) -> bool: ...


isinstance(SlackNotifier(), Notifier)  # True
```

Protocols are how you keep LLM code testable: depend on "something with `.create()`", and tests
hand in a fake (module 07's `FakeAnthropic` works this way).

## 6. Pydantic v2: the zod of Python

A `BaseModel` is a class whose annotations are **enforced and converted at runtime**.

![Raw data in, clean object or a precise error out](assets/m02-validation-pipeline.svg)

1. Untrusted data arrives from an API, a CSV or an LLM.
2. Pydantic converts types (`'5'` becomes `5`), checks constraints and runs your validators.
3. Every field passes: you get a typed object with the right Python types.
4. Any failure: **one** `ValidationError` listing **every** bad field with its path and a reason.
5. Catch it, log `.errors()`, and tell the sender (or the LLM) exactly what to fix.

```python
from pydantic import BaseModel, Field, ValidationError


class Ticket(BaseModel):
    id: str = Field(pattern=r"^T-\d+$")
    title: str = Field(min_length=3, max_length=80)
    priority: Priority = Priority.LOW
    seats: int = Field(default=1, ge=1, le=500)


ticket = Ticket.model_validate({"id": "T-1042", "title": "Printer on fire", "seats": "5"})
ticket.seats  # 5  (the str '5' was converted)
ticket.model_dump(mode="json")  # plain dict, enums as strings
Ticket.model_validate_json('{"id": "T-7", "title": "Login broken"}')  # parse + validate in one call
```

| zod | Pydantic v2 |
|---|---|
| `z.object({ … })` | `class T(BaseModel): …` |
| `T.parse(x)` | `T.model_validate(x)` raises `ValidationError` |
| `T.safeParse(x)` | `try: … except ValidationError` |
| `T.parse(JSON.parse(s))` | `T.model_validate_json(s)` |
| `z.infer<typeof T>` | the class **is** the type |
| `z.string().min(3).max(80)` | `Field(min_length=3, max_length=80)` |
| `z.number().int().gte(1)` | `int` plus `Field(ge=1)` |
| `.optional()` / `.nullable()` | `X \| None = None` (without `= None` it is still **required**) |
| `.default(x)` | `= x`, or `Field(default_factory=list)` |
| `.transform(fn)` / `.refine(fn)` | `@field_validator` / `@model_validator` |
| `.strict()` (reject extra keys) | `ConfigDict(extra="forbid")` |
| `z.discriminatedUnion("kind", […])` | `Field(discriminator="kind")` |
| `zodToJsonSchema(T)` | `T.model_json_schema()`, built in |

By default Pydantic **ignores** unknown keys (like zod's default). Use `extra="forbid"` for config
you write, where a typo should be loud.

## 7. Constraints and validators

**Constraints** cover most rules declaratively: `min_length`, `max_length`, `pattern`, `ge`, `gt`,
`le`, `lt`, `multiple_of`. For anything else write a validator; a plain `ValueError` inside one
becomes a clean `ValidationError` entry.

```python
from typing import Self
from pydantic import ConfigDict, field_validator, model_validator


class Signup(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    email: str
    starts_on: date
    ends_on: date | None = None

    @field_validator("email")
    @classmethod
    def normalise(cls, value: str) -> str:  # one field in, one field out
        if "@" not in value:
            raise ValueError("must contain '@'")
        return value.lower()

    @model_validator(mode="after")
    def check_dates(self) -> Self:  # sees the finished object: cross-field rules
        if self.ends_on and self.ends_on < self.starts_on:
            raise ValueError("ends_on must not be before starts_on")
        return self
```

The order matters when validators interact (lesson 4 prints it):

```mermaid
flowchart TD
    A["raw input"] --> B["model_validator before<br/>sees the raw data"]
    B --> C["field_validator before<br/>the raw value of one field"]
    C --> D["type check and coercion<br/>plus Field constraints"]
    D --> E["field_validator after<br/>the typed value"]
    E --> F{"every field ok?"}
    F -->|yes| G["model_validator after<br/>sees the finished object"]
    F -->|no| H["ValidationError<br/>with all field errors"]
    G -->|ok| I["valid model instance"]
    G -->|raises| H
```

Reading errors: `exc.errors()` is a list of dicts with `loc` (a path, e.g. `("lines", 2, "sku")`),
`type` (a stable code such as `string_too_short`), `msg` and `input`. A model-level failure has an
empty `loc`. **Exercise 5** turns that list into the one-line summaries a support engineer can read.

## 8. Coercion vs strict, nested models and unions

**Lax mode (the default)** converts what is safe. **Strict mode** refuses every conversion.

![Lax mode converts, strict mode refuses](assets/m02-lax-vs-strict.svg)

1. Data from the outside world is often the right *value* in the wrong *type*.
2. Lax mode converts what is safe; `5.5` would lose information, so it is still rejected.
3. `strict=True` refuses every conversion: only an actual `int` passes as an `int`.

| Input → target | Lax | Strict |
|---|---|---|
| `"42"` → `int` | `42` | error |
| `"yes"`, `"true"`, `"1"`, `1` → `bool` | `True` | error |
| `3.0` → `int` | `3` | error |
| `5.5` → `int` | error (`int_from_float`) | error |
| `"2026-01-02"` → `date` | a `date` | error in Python mode, allowed from JSON |
| `1042` → `str` | **error** (`string_type`) | error |

> [!WARNING]
> A `str` field rejects a number even in lax mode. LLMs and spreadsheets often give you `1042` where
> your model says `id: str`. Decide on purpose: declare `str | int` and convert in a validator, or
> fix the prompt. And `model_copy(update=...)` and defaults are **not** validated.

**Nested models** validate recursively and errors carry the full path (`customer.address.country`):

```mermaid
classDiagram
    class Order {
        +Customer customer
        +list~LineItem~ lines
        +Priority priority
    }
    class Customer {
        +str name
        +Address address
    }
    class Address {
        +str city
        +Country country
    }
    class LineItem {
        +str sku
        +int quantity
    }
    class Priority {
        <<enumeration>>
        low
        high
    }
    Order *-- Customer
    Order *-- LineItem
    Customer *-- Address
    Order --> Priority
```

**Discriminated unions** model "one of several shapes, told apart by a tag field". With
`Field(discriminator="kind")` Pydantic reads the tag first and validates **only** that member, so
errors are short and point into the right model:

```python
Event = Annotated[EmailEvent | SmsEvent | WebhookEvent, Field(discriminator="kind")]
TypeAdapter(Event).validate_python({"kind": "sms", "to": "+1 555 0100", "body": "Ready"})
```

```mermaid
flowchart LR
    R["raw dict<br/>kind = sms"] --> D{"read the<br/>kind field"}
    D -->|email| E["EmailEvent<br/>to, subject"]
    D -->|sms| S["SmsEvent<br/>to, body"]
    D -->|webhook| W["WebhookEvent<br/>url, payload"]
    D -->|anything else| X["ValidationError<br/>union_tag_invalid"]
    S --> OK["SmsEvent object"]
    S -->|bad field| ERR["ValidationError<br/>loc = sms, body"]
```

`TypeAdapter(SomeType)` gives you the same validation for types that are not models (`list[int]`,
a union, a `dict`): the zod schema for a primitive.

## 9. JSON Schema: the bridge to tool use

Every model can describe itself:

```python
class RefundArgs(BaseModel):
    """Issue a refund for one order. Amounts are in US cents."""

    order_id: str = Field(pattern=r"^ORD-\d{4,}$", description="The order to refund")
    amount_cents: int = Field(gt=0, le=50_000, description="Refund amount in US cents")


RefundArgs.model_json_schema()
# {'description': 'Issue a refund ...', 'properties': {'order_id': {'pattern': ..., ...}, ...},
#  'required': ['order_id', 'amount_cents'], 'title': 'RefundArgs', 'type': 'object'}
```

> [!IMPORTANT]
> **This is exactly what a Claude tool definition is made of.** A tool is
> `{"name": ..., "description": ..., "input_schema": <JSON Schema>}`. In **module 09** you will
> generate `input_schema` with `model_json_schema()`, and validate Claude's `tool_use.input` with
> `model_validate()`: the same class describes the tool *and* checks the call.

![One model, two jobs](assets/m02-model-to-tool-schema.svg)

1. You describe the tool's input once, as a Pydantic model with constraints.
2. `model_json_schema()` turns the class into a JSON Schema dict.
3. You send it as the tool's `input_schema`, so Claude knows the exact shape.
4. Claude replies with a `tool_use` block whose `input` *should* match.
5. The **same** model validates it: a typed object, or a `ValidationError` to report back.

Descriptions and constraints in the schema are *instructions to the model*: `description=` text
and the class docstring are read by Claude, so write them for it. Pydantic also adds a `title` to
every field; it is noise you can strip (**exercise 7**). Beware: a model with a field *named*
`title` has a `"title"` key under `properties` that must survive.

## 10. Things that changed (so old tutorials will mislead you)

> [!WARNING]
> Most blog posts and Stack Overflow answers are Pydantic **v1**. The old names still work in v2 but
> raise `PydanticDeprecatedSince20` warnings, and will be removed.

| Pydantic v1 (old) | Pydantic v2 (now) |
|---|---|
| `Model.parse_obj(d)` | `Model.model_validate(d)` |
| `Model.parse_raw(s)` | `Model.model_validate_json(s)` |
| `m.dict()` / `m.json()` | `m.model_dump()` / `m.model_dump_json()` |
| `Model.schema()` | `Model.model_json_schema()` |
| `@validator("x")` | `@field_validator("x")` with `@classmethod` |
| `@root_validator` | `@model_validator(mode="before" \| "after")` |
| `class Config: extra = "forbid"` | `model_config = ConfigDict(extra="forbid")` |
| `orm_mode = True` | `from_attributes=True` |
| `Optional[int]` meant "optional" | `int \| None` is **required** unless it has `= None` |
| `constr(min_length=3)` | `Annotated[str, StringConstraints(min_length=3)]` or `Field(...)` |

Check which one a customer has with `uv pip list | grep pydantic` before you paste code.

---

## 🧪 Run the lessons

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python modules/02_types_and_pydantic/lesson_01_type_hints_and_dataclasses.py` | hints ignored at runtime, dataclass features, the `default_factory` fix |
| 2 | `uv run python modules/02_types_and_pydantic/lesson_02_enums_protocols_typeddicts.py` | `StrEnum`, `Literal`, structural `Protocol`, a `TypedDict` that checks nothing |
| 3 | `uv run python modules/02_types_and_pydantic/lesson_03_pydantic_basics.py` | `model_validate`, `model_dump`, a `ValidationError` taken apart |
| 4 | `uv run python modules/02_types_and_pydantic/lesson_04_validators_and_strictness.py` | validator order, lax vs strict, the `str` ≠ `int` surprise |
| 5 | `uv run python modules/02_types_and_pydantic/lesson_05_nested_unions_and_schema.py` | nested error paths, a discriminated union, a real tool schema |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Each item is a stub that raises `NotImplementedError` (or a
class whose body you replace). Implement them top to bottom:

```bash
uv run academy test 2        # stops at the first failure, with a readable message
```

| # | Item | Teaches |
|---|---|---|
| 1 | `LineItem`, `Invoice` | frozen dataclass, `__post_init__`, `default_factory`, integer cents |
| 2 | `parse_priority` | `StrEnum`, aliases, a helpful `ValueError` |
| 3 | `Notifier`, `broadcast` | `Protocol` + `@runtime_checkable`, failing early |
| 4 | `Ticket` | a real Pydantic model: constraints, two field validators, one model validator |
| 5 | `summarize_errors`, `parse_tickets` | reading `ValidationError.errors()`, per-row reports that never stop the batch |
| 6 | `parse_event`, `describe_event` | `TypeAdapter`, discriminated unions, `match` / `case` |
| 7 | `strip_titles` | recursing over JSON Schema; the field-named-`title` trap |
| 8 | `tool_definition` | model → Claude tool definition (the module 09 building block) |

When you are done (or truly stuck), compare with [`solutions.py`](solutions.py).
`make solutions` proves the reference answers pass every test.

## ✅ Checkpoint — can you answer these without looking?

<details>
<summary><b>1.</b> <code>def double(x: int) -> int</code> is called with <code>"ab"</code>. What happens, and what would have caught it?</summary>

It returns `"abab"`: hints are not enforced at runtime. A type checker (`uv run pyright`) flags the
call before you run it; Pydantic would reject it if the value came from outside and was validated.
</details>

<details>
<summary><b>2.</b> Why is a <code>dataclass</code> the wrong tool for parsing a customer's JSON payload?</summary>

It generates methods but performs no validation or conversion: `Item(quantity="lots")` is accepted
and fails later, somewhere unrelated. Use a `BaseModel` at the boundary; dataclasses are fine for
trusted internal data.
</details>

<details>
<summary><b>3.</b> A model has <code>priority: int | None</code> with no default. Is a payload without <code>priority</code> valid?</summary>

No. In Pydantic v2 a field is optional only if it has a **default** (`= None`). `int | None` just
allows an explicit `null`. This differs from TypeScript's `priority?: number`.
</details>

<details>
<summary><b>4.</b> Claude returns <code>{"order_id": 10042}</code> and your model says <code>order_id: str</code>. What happens?</summary>

A `string_type` ValidationError: even lax mode does not turn a number into a `str`. Fix the prompt or schema, or accept `str | int` and convert deliberately in a validator.
</details>

<details>
<summary><b>5.</b> Why use <code>Field(discriminator="kind")</code> instead of a plain <code>A | B | C</code> union?</summary>

Pydantic reads the tag and validates only that member, so errors are short, point into the right
model (`sms.body`), and the JSON Schema says which tag selects which shape. A plain union tries each
member in turn and reports a failure from every one.
</details>

<details>
<summary><b>6.</b> Where does <code>tool_use.input</code> from Claude get validated, and with what?</summary>

In your code, with the same Pydantic model whose `model_json_schema()` you sent as the tool's
`input_schema` (module 09). The schema *guides* the model; `model_validate` is what actually
*guarantees* the shape before you act on it.
</details>

## 🧭 FDE field notes

- **Validate at the boundary, trust inside.** Parse customer files, webhooks and LLM output into
  models at the edge; everything behind that edge can assume clean types.
- **Report all the problems at once, with row numbers.** "Row 14: seats: not a number; row 31:
  email: missing @" is a deliverable the customer's ops team can fix in an afternoon. A bare
  traceback is a support ticket.
- **`extra="forbid"` for config you control, default (ignore) for third-party payloads** that add
  fields over time. Pick deliberately and write it in the model.
- **Never feed untrusted data through `model_construct` or `model_copy(update=...)`**: both skip validation.
- **Treat a schema as a contract.** Keep the models in the repo, version them, and review changes
  like API changes: renaming a field breaks the customer's integration and your prompts.
- **Check the Pydantic major version first** on a customer machine (`uv pip list | grep pydantic`).
  v1 code and v2 code look similar and fail differently.

## ➡ Next

[Module 03 · Files, errors, logging, config & CLIs](../03_files_errors_cli/README.md) — pathlib,
JSON / JSONL / CSV, custom exceptions, structured logs, `pydantic-settings` and a Typer CLI.
