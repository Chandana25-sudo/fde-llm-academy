# Module 05 · Testing with pytest

> **Phase:** Python  ·  **Time:** ~5 h  ·  **Needs:** modules 01–04 (Python basics, types, files and errors, HTTP and async)  ·  **API key:** not required (offline mode)
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline. ✅ The tests are your progress bar — and this time they are also the subject.

## 🎯 By the end of this module you can

- write, run, select and read pytest tests, and find the cause of a failure from the report alone
- replace a pile of copy-pasted tests with one `@pytest.mark.parametrize` table
- build fixtures (with teardown) and use `tmp_path`, `monkeypatch`, `capsys` and marks
- make code testable by **injecting** the clock, the HTTP client and the Claude client
- test HTTP code with `httpx.MockTransport` and Claude code with `FakeAnthropic` / `mock_api`
- write a golden-file test and read a coverage report without being fooled by it
- explain the **test pyramid for LLM apps**: what unit tests prove, and what only evals can

> [!NOTE]
> **Why an FDE cares:** you are about to leave a system running inside a customer's company, and
> you will not be there when it breaks. "It worked on my laptop" is not a hand-off; a suite that
> goes green in ten seconds *without an API key* is. Tests are also how you change a prompt on
> Friday afternoon without a knot in your stomach, and how you prove to a sceptical customer
> engineer that the retry logic does what you say it does. And an LLM app has one thing a normal
> app does not: a component that gives a *different answer every run*. Knowing which tests that
> component may appear in (almost none) is the skill this module teaches.

---

## 1. Why test an LLM app at all?

"The model is unpredictable, so tests are pointless" is the most expensive wrong idea in this
field. The model is a small part of the system. **Everything around it is ordinary code**: building
the prompt, parsing the reply, caching, retries, routing on `stop_reason`, cleaning the customer's
data. That code breaks in ordinary ways, and ordinary tests catch it. The model's *quality* is a
different question, answered by a different, much smaller set of tests (evals, module 11).

![The test pyramid for an LLM app](assets/m05-test-pyramid.svg)

1. **Pure functions** — parse, clean, validate, format. No I/O. Thousands of cases, milliseconds.
2. **Unit tests with fakes** — your logic with the clock, HTTP and Claude replaced by doubles.
3. **Wire tests** — the real SDK over a fake network, for "what exactly do we send, and how does
   the SDK react to a 429?".
4. **Evals** — a small, separate, scheduled set that grades what the *real model* does.

The rule of thumb: push every test as far *down* as it can go. A bug you can catch with a pure
function should never need a fake; a bug you can catch with a fake should never need the API.

## 2. pytest in five minutes

pytest finds files named `test_*.py` and functions named `test_*`. A test is a plain function; the
check is the plain Python keyword `assert`.

```python
# test_cart.py
import pytest
from cart import apply_discount, total_cents


def test_total_multiplies_price_by_quantity():
    assert total_cents([("pen", 150, 2), ("ink", 999, 1)]) == 1299


def test_discount_rejects_nonsense():
    with pytest.raises(ValueError, match="between 0 and 100"):
        apply_discount(1000, 101)
```

> [!TIP]
> **TypeScript analogy.** There is no `expect(...).toBe(...)` to learn. pytest *rewrites* your
> `assert` statements at import time so a failure shows both evaluated sides. `assert a == b` is
> the entire matcher library.

| Jest / Vitest | pytest |
|---|---|
| `describe` / `it` / `test` | a `def test_...()` in a `test_*.py` file |
| `expect(a).toEqual(b)` | `assert a == b` |
| `expect(fn).toThrow(/msg/)` | `with pytest.raises(Err, match="msg"):` |
| `it.each([...])` | `@pytest.mark.parametrize(...)` |
| `beforeEach` / `afterEach` | a **fixture** with `yield` |
| `vi.fn()` / `jest.fn()` | a hand-written fake (`FakeAnthropic`) |
| `vi.useFakeTimers()` | pass the clock in (`FakeClock`) |
| `msw` | `httpx.MockTransport` |
| `vi.stubEnv` | `monkeypatch.setenv` |
| `toMatchSnapshot` | a golden file (section 10) |
| `test.skip` / `test.fails` | `mark.skip` / `mark.xfail` |
| `--coverage` | `pytest --cov` |

The commands you will use daily:

```bash
uv run pytest                          # everything
uv run pytest modules/05_testing -q    # one folder, quiet
uv run pytest -k discount              # tests whose name contains "discount"
uv run pytest test_cart.py::test_total_multiplies_price_by_quantity   # exactly one
uv run pytest -x                       # stop at the first failure
uv run pytest --lf                     # re-run only what failed last time
uv run pytest -v --setup-show          # who set up what, in which order
```

Every test goes through the same phases. The one-letter result you see tells you *where* it broke:

```mermaid
flowchart LR
    A["collect<br/>find test files and functions"] --> B["setup<br/>fixtures, up to yield"]
    B --> C["call<br/>your test body"]
    C --> D["teardown<br/>fixtures, after yield"]
    D --> E{"outcome"}
    E -->|assert fails or raises| F["F = the test found a problem"]
    E -->|error in setup| G["E = the test could not even start"]
    E -->|all fine| H[". = passed"]
```

`F` means the *code* (or the expectation) is wrong; `E` means the *test's own plumbing* is wrong
(a fixture blew up). Different bug, different place to look.

## 3. Reading a failure

A red test is a report, and it has a fixed layout. Learn it once:

![Anatomy of a pytest failure](assets/m05-failure-anatomy.svg)

1. The banner `____ test_name ____` says **which** test failed.
2. The `>` arrow marks the **line** that raised, with its source and `file:line`.
3. If the failure is inside your code, pytest prints that function's **arguments**.
4. The `E` lines say **why**; the last line of the report is the real cause.

Then decide: does the traceback end in **your code** (a bug) or in **the test file** (a wrong
expectation or setup)? Never fix both blindly — decide which one is wrong first.
**Lesson 2 runs this on four real failures**, including a dict diff and an error of the wrong type.

Useful flags when a run is red: `--tb=short` (compact), `--tb=line` (one line per failure),
`-vv` (full diffs of big structures), `-x` (stop at the first), `-l` (print local variables).

## 4. parametrize: one test, many cases

Copy-pasting a test five times to cover five inputs is the testing equivalent of a `switch`
statement. A table is shorter, and a new case is one line:

```python
@pytest.mark.parametrize(
    ("raw", "expected"),
    [("1", True), ("TRUE", True), ("yes", True), ("0", False), ("", False)],
)
def test_dry_run_flag(raw, expected):
    assert parse_flag(raw) is expected
```

Each row is its own test (`test_dry_run_flag[TRUE-True]`), so one bad row does not hide the others.
Put the *boundaries* in the table: empty, zero, one, exactly-at-the-limit, one past it.

## 5. Fixtures: setup and teardown by argument name

A **fixture** is a function pytest runs *for* a test. Name it in the test's parameters and pytest
builds it and passes it in. Code after `yield` is teardown, and it runs even when the test failed.

![A fixture's life](assets/m05-fixture-lifecycle.svg)

1. A test asks for a parameter named `db`; pytest runs the fixture `db()` first.
2. Code before `yield` is **setup**.
3. `yield` hands the value over and pauses the fixture.
4. pytest passes the value in as the test argument.
5. The test runs, passes or fails.
6. pytest resumes the fixture afterwards, always.
7. Code after the `yield` is **teardown**.

```python
@pytest.fixture
def db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (id INTEGER)")
    yield conn  # the test runs now
    conn.close()  # teardown


def test_save(db):
    db.execute("INSERT INTO t VALUES (1)")
    assert db.execute("SELECT COUNT(*) FROM t").fetchone() == (1,)
```

Fixtures can use other fixtures, and have a **scope**: `function` (default, rebuilt per test),
`module`, `session`. Wider scope is faster but shared — never share something a test can mutate.
Fixtures in a file called `conftest.py` are visible to every test beside and below it (that is how
this repo's `ex` fixture works); do not import from `conftest.py`, just use the fixture by name.
**Lesson 3** runs `--setup-show` so you can watch the order.

## 6. The built-ins you will use every day

| Fixture | Gives you | Replaces |
|---|---|---|
| `tmp_path` | a fresh empty folder (a `pathlib.Path`) per test | hand-made temp dirs and cleanup |
| `monkeypatch` | `setenv`, `delenv`, `setattr`, `chdir`, all **undone automatically** | `try/finally` around global changes |
| `capsys` | what the code `print()`ed (`capsys.readouterr().out`) | redirecting stdout by hand |
| `caplog` | the log records emitted (`caplog.text`) | a custom log handler |

**Marks** label tests: `@pytest.mark.skip(reason=...)`, `@pytest.mark.xfail(strict=True)` (a known
bug that turns red the day it is fixed, so you remember to remove the mark), and your own, such as
`@pytest.mark.slow`, selected with `-m "not slow"`. Register custom marks in `pytest.ini`.
This repo ships one: `@pytest.mark.live` tests call the real API and are skipped unless you pass
`--run-live`. That single mark is what keeps the main suite free.

## 7. Making code testable: dependency injection

Here is the whole module in one comparison. The first version works and cannot be tested without
the network, a real key, and a ten-minute wait:

```python
def triage(ticket_id):  # ❌ reaches out to the world
    ticket = httpx.get(f"https://helpdesk.example.test/tickets/{ticket_id}").json()  # real network
    if time.time() - saved_at.get(ticket_id, 0) < 600:  # real clock: to test expiry, you wait
        return summaries[ticket_id]
    reply = anthropic.Anthropic().messages.create(...)  # real client, real money
    ...
```

The second takes everything it needs as arguments. Same logic; now it has *seams*:

```python
def triage_ticket(http, claude, ticket_id, cache):  # ✅ the world comes IN
    ...


triage_ticket(real_http, real_claude, 5, TTLCache(600))  # production
triage_ticket(fake_http, FakeAnthropic(["Double billed."]), 5, cache)  # test
```

![Dependency injection](assets/m05-inject-dependency.svg)

1. In production, `main()` builds the real clients once and passes them in.
2. The function talks to the real network: slow, billed, sometimes flaky.
3. A test passes fakes in instead; the function cannot tell the difference.
4. The fakes are instant and free, and can fail on command (429, 503, timeout).
5. Afterwards the test asserts on what the fakes recorded.

> [!IMPORTANT]
> The recipe is always the same: **find what the function reaches for** (the clock, the network,
> the environment, the filesystem, a random number) **and make it a parameter** — usually with a
> sensible default so production callers do not care. You already did this in module 07: every
> exercise there took `client` as its first argument. This is *why*.

It is the same idea as passing a `fetch` or a `now()` into a function in TypeScript instead of
importing the global. Python has `unittest.mock.patch` for when you cannot, but injection beats it:
nothing to undo, nothing hidden, and the test reads like the code.

## 8. Faking the outside world

Use the cheapest double that proves what you need:

```mermaid
flowchart LR
    X["What do I need to control?"] --> T["time, sleep, expiry"]
    X --> H["another HTTP API"]
    X --> L["Claude: my own logic"]
    X --> W["Claude: SDK retries, errors, wire format"]
    X --> V["env vars, module attributes"]
    X --> F["files"]
    X --> O["printed output, logs"]
    X --> Q["is the answer GOOD?"]
    T --> T1["inject a clock: FakeClock"]
    H --> H1["httpx.MockTransport"]
    L --> L1["FakeAnthropic: assert on .calls"]
    W --> W1["mock_api: real SDK, fake network"]
    V --> V1["monkeypatch"]
    F --> F1["tmp_path"]
    O --> O1["capsys, caplog"]
    Q --> Q1["not a unit test: an eval, module 11"]
```

**HTTP.** `httpx.MockTransport` takes a function `request -> response`. Your HTTP code runs for
real; only the wire is fake. This is `msw` for Python:

```python
def handler(request: httpx.Request) -> httpx.Response:
    assert request.url.path == "/tickets/42"
    return httpx.Response(200, json={"id": 42, "subject": "Printer on fire"})


http = httpx.Client(
    base_url="https://helpdesk.example.test", transport=httpx.MockTransport(handler)
)
assert fetch_ticket(http, 42)["subject"] == "Printer on fire"
```

Script the failures that are hard to cause for real: `httpx.Response(503)`, or raise
`httpx.ConnectError("refused", request=request)` / `httpx.ReadTimeout(...)` from the handler.
(For async code, the same transport works with `httpx.AsyncClient`; with `asyncio_mode = "auto"`
an async test is just `async def test_...` — see lesson 3.)

**Claude.** `FakeAnthropic(["reply 1", api_error(429), ...])` returns each scripted item in order
(strings become messages, exceptions are raised) and records every request in `.calls`, so a test
can assert on the *prompt* you built. An exhausted script raises, which catches runaway loops.
`mock_api(...)` is the *real* SDK over a fake network: use it when the SDK's own behaviour matters.
Both are described in [`src/academy/fakes.py`](../../src/academy/fakes.py) and used in module 07.

```python
claude = FakeAnthropic(["Customer was double billed."])
assert summarize_ticket(claude, ticket) == "Customer was double billed."
assert "We were billed twice" in claude.calls[0]["messages"][0]["content"]
```

> [!WARNING]
> **A test that mocks everything tests the mock.** Assert on *outcomes* (the summary returned, the
> number of API calls, the request sent) rather than "method X was called with Y". If you refactor
> and the behaviour is unchanged, the tests should not turn red.

## 9. Determinism: tests you can trust

A flaky test is worse than no test: people stop believing red. The usual suspects, and the cure:

| Source of flakiness | Cure |
|---|---|
| `time.time()`, `datetime.now()`, `sleep` | inject a clock; advance it by hand; **never** sleep in a test |
| `random` | inject a `random.Random(seed)` (or the value itself) |
| network | `MockTransport`, `FakeAnthropic` |
| set / dict-order assumptions | `sorted()` before comparing |
| shared files, env vars, module state | `tmp_path`, `monkeypatch`; no test depends on another |
| the LLM | **never in a unit test**; use a fake, or an eval |

A useful habit: a test should pass when run alone, in any order, twice in a row.

## 10. Golden-file tests

When the output is big (a rendered report, a generated prompt, a JSON export), asserting on every
field is tedious. Save a known-good copy once — the *golden file* — and compare against it. When it
changes, the failure shows a **diff**, and a human decides whether the change is intended.

```python
check_golden(render_report(rows), Path("tests/golden/report.txt"))
```

Two rules that make it trustworthy: a **missing** golden must *fail* (a golden created silently on
the first run makes the test pass forever), and regenerating one is a deliberate, reviewed act, not
a reflex. **Exercise 8** builds the helper; **lesson 5** shows the diff.

## 11. Coverage: a metal detector, not a certificate

```bash
ACADEMY_SOLUTIONS=1 uv run pytest modules/05_testing --cov=modules/05_testing --cov-report=term-missing
```

The `Missing` column lists lines no test executed. Read it for *holes* ("we never test the
timeout branch"), not for a percentage to brag about. 100% means every line **ran**, not that
anything was **checked**: a test with no `assert` gives full coverage and zero protection.
(Try the command above: the two lines missed in `solutions.py` are the body of the given `FakeClock.sleep`, a helper no test uses yet. Exactly the kind of hole this report exists to show.)
**Exercise 7** makes the point sharply: you write test cases, and the grader plants bugs to see if
they get caught. That is called *mutation testing*, and it measures what coverage cannot.

## 12. The test pyramid for LLM apps (and where evals fit)

Unit tests prove your *code* is right; they say nothing about whether the *model* is good. Keep the
two apart, and give each its own place in the pipeline:

```mermaid
flowchart LR
    P["git push"] --> L["ruff + pytest<br/>fakes only, seconds"]
    L -->|green| M["merge"]
    L -->|red| X["fix first"]
    M --> N["nightly or before a release"]
    N --> E["evals<br/>real model, graded cases"]
    E --> R["score report<br/>compared with the last release"]
    R -->|regression| B["block the release"]
```

- The left half runs on every commit, needs **no key**, and finishes in seconds. It should be
  boringly green. Everything in this module lives here.
- The right half runs on a schedule, costs money, and answers "did the prompt change make it
  better or worse?". A *small* eval set (tens of cases) beats none; module 11 builds one.
- A test that must call the real API is marked `@pytest.mark.live` so it is skipped by default.

When you change a prompt, the unit tests tell you whether you broke the *plumbing*; the evals tell
you whether you broke the *behaviour*. You need both, and you must never confuse them.

## 13. Common traps

> [!WARNING]
> Many tutorials predate these or skip them.

| Trap | What happens | Do this |
|---|---|---|
| `assert (x == 1, "msg")` | a non-empty tuple is always true: the test **never fails** (pytest warns) | `assert x == 1, "msg"` |
| `pytest.raises(E, match="a.b")` | `match` is a **regex** searched in `str(exc)`; `.` matches anything | `re.escape(...)` for literal text |
| `env or os.environ` | an empty dict is falsy, so `{}` silently means "the real environment" | `os.environ if env is None else env` |
| reading config at import time | `monkeypatch.setenv` after import changes nothing | read it inside the function |
| `monkeypatch.setattr(module_a, "f", ...)` | patches where `f` is *defined*, but code calls its own imported copy | patch where it is **used** (or inject it) |
| comparing floats with `==` | `0.1 + 0.2 != 0.3` | `pytest.approx(0.3)` |
| module-scope fixture returning a list | test A's mutation leaks into test B | function scope, or return something immutable |
| the old `event_loop` fixture | gone in pytest-asyncio 1.x | `async def test_...` with `asyncio_mode = "auto"` |
| `time.sleep(2)` "to be safe" | slow *and* still flaky | inject the clock; await the event |

---

## 🧪 Run the lessons

Lessons 1, 2, 3 and 5 write a tiny project into a throwaway folder and run the **real pytest** on
it, so you see genuine output. Everything is offline; nothing is left on disk.

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python modules/05_testing/lesson_01_first_tests.py` | a project, its tests, `-v` output, `-k` selection, parametrize ids |
| 2 | `uv run python modules/05_testing/lesson_02_reading_a_failure.py` | four deliberate failures, read like a pro: `>`, `E`, dict diff, `-x` |
| 3 | `uv run python modules/05_testing/lesson_03_fixtures_and_builtins.py` | `--setup-show`, `tmp_path` / `monkeypatch` / `capsys` / `caplog`, marks, an async test |
| 4 | `uv run python modules/05_testing/lesson_04_test_doubles.py` | a fake clock, `MockTransport`, `FakeAnthropic` and `mock_api` in action |
| 5 | `uv run python modules/05_testing/lesson_05_determinism_golden_coverage.py` | seeded vs unseeded, a golden diff, a coverage table |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Each function is a stub that raises `NotImplementedError`.
Implement them top to bottom, running the tests as you go:

```bash
uv run academy test 5        # stops at the first failure, with a readable message
```

| # | Function | The seam / skill it teaches |
|---|---|---|
| 1 | `load_settings(env=None)` | the **environment** as a parameter; `monkeypatch`; the `is None` trap |
| 2 | `TTLCache` | the **clock** as a parameter; expiry tested without waiting |
| 3 | `fetch_ticket(http, id)` | the **HTTP client** as a parameter; 404 vs 5xx vs network failure |
| 4 | `summarize_ticket(claude, ticket)` | the **Claude client** as a parameter; skipping a paid call; a cost guard |
| 5 | `make_mock_client(routes)` | writing a reusable **test double** (and making it fail loudly) |
| 6 | `triage_ticket(http, claude, id, cache)` | all three seams in one function; testing cache behaviour |
| 7 | `price_cases()` | writing the **test cases**, against planted bugs (mutation testing) |
| 8 | `check_golden(actual, path)` | **golden files** with `tmp_path`; a missing golden must fail |

> [!TIP]
> Open `test_exercises.py` *before* you implement anything. It is the best pytest reference in
> this module: `parametrize`, `monkeypatch`, `tmp_path`, `pytest.raises(match=...)`, a fixture,
> `MockTransport`, `FakeAnthropic`, and a `FakeClock` in a few hundred readable lines.

When you are done (or truly stuck), compare with [`solutions.py`](solutions.py).
`make solutions` proves the reference answers pass every test.

## ✅ Checkpoint — can you answer these without looking?

<details>
<summary><b>1.</b> A pytest run shows <code>E</code> next to a test, not <code>F</code>. What does that tell you?</summary>

The error happened outside the test body: usually in a **fixture** (setup or teardown), or while
collecting. `F` means an assertion failed or the body raised. So an `E` sends you to the fixture,
not to the code under test.
</details>

<details>
<summary><b>2.</b> Why is <code>def load(env=None): env = env or os.environ</code> a bug?</summary>

An empty dict is falsy, so `load({})` ("no variables at all") quietly reads the real environment.
A test that passes `{}` to prove the defaults would then pass or fail depending on the developer's
shell. Use `os.environ if env is None else env`.
</details>

<details>
<summary><b>3.</b> Your retry code sleeps 1, 2, 4 and 8 seconds. How do you test it in milliseconds?</summary>

Inject `sleep` (and the clock) as parameters. The test passes a fake whose `sleep` just records the
requested delays and advances a fake clock, then asserts `sleeps == [1, 2, 4, 8]`. Never
`time.sleep` in a test.
</details>

<details>
<summary><b>4.</b> When do you reach for <code>mock_api</code> instead of <code>FakeAnthropic</code>?</summary>

`FakeAnthropic` is enough to test **your** logic: prompts, parsing, loops. Use `mock_api` (the real
SDK over a fake network) when the SDK's own behaviour matters: its retries on 429, the exact JSON
on the wire, how it turns a status code into an exception class.
</details>

<details>
<summary><b>5.</b> Coverage says 100%. Can the code still be wrong? How would you find out?</summary>

Yes. Coverage only says every line **ran**. A test with no assertion covers everything and checks
nothing. Plant bugs (mutation testing) or review whether the assertions would fail if the line were
wrong; for the model's behaviour, you need evals, not unit tests.
</details>

<details>
<summary><b>6.</b> Where does a test of "does Claude summarize tickets well?" belong?</summary>

Not in the unit suite. Unit tests check your code with a fake model. Quality needs real model output
graded on a dataset: an **eval** (module 11), run on a schedule, marked or kept apart so the main
suite stays free, fast and deterministic.
</details>

## 🧭 FDE field notes

- **Leave the customer a green button.** `make test` (or one command in the README) that runs in
  seconds with no secrets is the difference between "we can maintain this" and "we are afraid to
  touch it". It is the most valuable hand-off artefact after the docs.
- **Turn every production bug into a test first.** Reproduce it with a fake (the 429 that lasted
  forty seconds, the ticket with an empty body), watch it fail, then fix. The suite becomes the
  customer's incident history.
- **Their data is the best fixture.** Paste a (scrubbed, fictional-ised) ugly real example into a
  test. Synthetic data only contains the problems you already thought of.
- **Keep the fast suite fast.** If `pytest` takes minutes people stop running it. Mark slow and live
  tests, and keep them out of the default run.
- **Do not demo with a live model you cannot reproduce.** Record or script the replies for the
  demo path (the same fakes!) and keep one clearly labelled live example on the side.
- **Say what a green suite does NOT prove.** "The plumbing is tested; the quality is measured by the
  eval set" is a sentence that builds trust with a sceptical customer.

## ➡ Next

[Module 06 · Messy customer data & SQL](../06_data_and_sql/README.md) — customer data is never
clean. You will normalise dates, phone numbers and money, validate rows, and load them idempotently
into SQLite — with the habits from this module doing the testing.
