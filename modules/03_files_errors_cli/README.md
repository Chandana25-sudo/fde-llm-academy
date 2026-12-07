# Module 03 · Files, errors, logging, config & CLIs

> **Phase:** Python  ·  **Time:** ~6 h  ·  **Needs:** modules 01–02 (Python basics, Pydantic)  ·  **API key:** not required
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline. ✅ The tests are your progress bar.

## 🎯 By the end of this module you can

- read and write text, JSON, JSONL and CSV with `pathlib`, with explicit encodings, without loading huge files whole
- design a small exception hierarchy, translate low-level errors with `raise … from`, and use `with` for cleanup
- configure `logging` (levels, handlers, JSON lines) and say what must **never** appear in a log
- load layered configuration from the environment with `pydantic-settings`, keeping secrets out of logs
- build a command-line tool with Typer (arguments, options, exit codes, stderr) and test it without a terminal

> [!NOTE]
> **Why an FDE cares:** the tool you leave behind is judged by what happens when something goes
> wrong. The customer's export has one corrupt line in 40,000. The config file has a trailing
> comma. The key is missing on the production box. A tool that crashes with a stack trace, logs the
> API key, or silently skips data is a tool the customer's team cannot own. This module is the
> difference between a demo and a handoff.

---

## 1. Files and paths with `pathlib`

A `Path` is an object, not a string. It joins with `/`, knows its own parts, and reads and writes
itself.

| Node.js | Python `pathlib` |
|---|---|
| `path.join(a, "b")` | `Path(a) / "b"` |
| `path.basename(p)`, `extname`, `dirname` | `p.name` (`p.stem`), `p.suffix`, `p.parent` |
| `fs.existsSync(p)` | `p.exists()`, `p.is_file()`, `p.is_dir()` |
| `fs.readFileSync(p, "utf8")` | `p.read_text(encoding="utf-8")` |
| `fs.writeFileSync(p, s)` | `p.write_text(s, encoding="utf-8")` |
| `fs.mkdirSync(p, { recursive: true })` | `p.mkdir(parents=True, exist_ok=True)` |
| `fs.readdirSync(p)` | `p.iterdir()` |
| `glob("**/*.txt")` | `p.rglob("*.txt")` |
| `fs.createReadStream` line by line | `with p.open(encoding="utf-8") as f: for line in f:` |
| `fs.rmSync(p)` | `p.unlink()` (`shutil.rmtree` for folders) |
| `__dirname`, `process.cwd()` | `Path(__file__).parent`, `Path.cwd()` |

```python
from pathlib import Path

report = Path("reports") / "2026" / "summary.txt"
report.parent.mkdir(parents=True, exist_ok=True)
report.write_text("Acme renewals\n", encoding="utf-8")  # ALWAYS pass encoding=
with report.open(encoding="utf-8") as handle:  # lazy: one line at a time
    for number, line in enumerate(handle, start=1):
        ...
```

> [!WARNING]
> **Always pass `encoding="utf-8"`.** Without it Python uses the operating system's default, which
> is not UTF-8 on some Windows machines, so a script that works on your laptop raises
> `UnicodeDecodeError` (or silently garbles text) on the customer's. Use `with` for every file so
> it is closed even when the loop raises. File problems are all `OSError` subclasses:
> `FileNotFoundError`, `PermissionError`, `IsADirectoryError`.

## 2. JSON, JSONL and CSV

```mermaid
flowchart TD
    Q["What are you storing<br/>or receiving?"] --> A{"Nested document<br/>or many records?"}
    A -->|one nested document| J["JSON<br/>config, API payloads"]
    A -->|many records, append or stream| L["JSONL<br/>logs, exports, LLM batch files"]
    A -->|flat rows from a spreadsheet| C["CSV<br/>every value is a string"]
```

| Task | TypeScript | Python |
|---|---|---|
| object → text | `JSON.stringify(x, null, 2)` | `json.dumps(x, indent=2, ensure_ascii=False)` |
| text → object | `JSON.parse(s)` | `json.loads(s)` (raises `json.JSONDecodeError`) |
| to / from a file | `fs` + the above | `json.dump(x, f)` / `json.load(f)`, or `read_text` + `loads` |
| Dates, sets, Decimals | `toJSON` | not serialisable: `TypeError`; use `default=str` or a model |

**JSONL** (one JSON object per line) is the format of logs, data exports and LLM batch files. Its
superpower is that you can process it a line at a time, and one bad line does not poison the rest:

![Reading JSONL: one bad line must not sink the file](assets/m03-jsonl-error-report.svg)

1. A JSONL file is one JSON document per line, so you can process it one line at a time.
2. Good lines become records, in order. Blank lines are skipped.
3. Bad lines become errors **with their line number**, and the loop keeps going.

```python
import csv

with open("orders.csv", encoding="utf-8", newline="") as handle:  # newline="" is required by csv
    for row in csv.DictReader(handle):  # every value is a str
        total = float(row["total"]) if row["total"] else None  # blanks are "", not None
```

CSV gotchas worth knowing: values are always strings; Excel exports start with a hidden BOM
character (open with `encoding="utf-8-sig"` or your first header becomes `'﻿order_id'`);
commas and quotes inside values are handled by the `csv` module, so never `line.split(",")`.
`json.dumps(float("nan"))` happily writes `NaN`, which is **not** valid JSON for most parsers.

**Writing safely.** A crash halfway through `path.write_text(...)` leaves a half-written, corrupt
file. The fix is to write a temporary file in the same folder and `os.replace` it over the target:
the swap is atomic. **Exercise 4** does exactly this.

## 3. Exceptions

Python code raises exceptions where JavaScript would return `undefined` (`{}["x"]` is fine in JS
and a `KeyError` in Python). The skill is catching the *right* ones, in the *right* place.

```mermaid
flowchart TD
    T["try block runs"] --> Q{"exception raised?"}
    Q -->|no| E["else block runs"]
    Q -->|yes| M{"matching except?"}
    M -->|yes| H["that except block runs"]
    M -->|no| P["exception propagates up<br/>to the caller"]
    E --> F["finally block always runs"]
    H --> F
    P --> F
```

| Rule | Why |
|---|---|
| Catch the **narrowest** type you can handle | `except Exception` and bare `except:` hide your own bugs |
| Put only the risky line in `try`; use `else` for the success path | so an unrelated error is not caught by accident |
| List subclasses **before** parents | the first matching `except` wins |
| Use `finally` (or `with`) for cleanup | it runs on success, on error and on `return` |
| Never `except Exception: pass` | a silent failure is the hardest bug to find |

### A hierarchy of your own

Give your app one base class so callers can catch "problems we know how to explain" without
catching genuine bugs:

```mermaid
classDiagram
    BaseException <|-- KeyboardInterrupt
    BaseException <|-- Exception
    Exception <|-- OSError
    OSError <|-- FileNotFoundError
    OSError <|-- PermissionError
    Exception <|-- ValueError
    ValueError <|-- JSONDecodeError
    Exception <|-- LookupError
    LookupError <|-- KeyError
    Exception <|-- AppError
    AppError <|-- DataFileError
    AppError <|-- ConfigError
```

### Propagation and `raise … from`

![An exception travels UP the call stack](assets/m03-exception-propagation.svg)

1. `main()` calls `load_config()`.
2. `load_config()` hands the file's text to `json.loads()`.
3. Bad JSON: `json.loads()` **raises** `JSONDecodeError`. Nothing in there catches it.
4. The exception unwinds the stack: the rest of `json.loads()` is skipped.
5. `load_config()` catches it and raises `ConfigError … from exc`, keeping the cause.
6. `ConfigError` keeps the original as `__cause__`; the traceback shows both.
7. `main()` has the one `except ConfigError`: print a clean message and exit with code 2.

```python
def load_config(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"config is not valid JSON (line {exc.lineno})") from exc
```

`raise X from e` records `e` as `X.__cause__`: the friendly message for the user, the original for
whoever debugs. A plain `raise X` inside an `except` shows "During handling of the above exception…"
instead. `exc.add_note("while reading row 14")` (3.11+) adds context without changing the type.

### Context managers: `with` is `try/finally`

![`with` ALWAYS cleans up, even on an exception](assets/m03-with-block.svg)

1. `with` calls `__enter__`: the file is opened for you.
2. You receive the file object as `f`.
3. Halfway through the block, your code raises an exception.
4. Python **always** calls `__exit__`, even when the block failed.
5. The file is closed. A leaked file handle cannot happen.
6. Unless `__exit__` swallows it, the exception keeps travelling up.

You rarely write the class; you write a generator with `@contextmanager`: code before `yield` is
`__enter__`, code after is `__exit__`. `contextlib.suppress(FileNotFoundError)` says "ignore exactly
this error" in one line.

## 4. Logging

`print()` is for the user. **`logging`** is for the engineer debugging at 2 am: it has levels,
destinations, and a format you can search.

![The logging pipeline](assets/m03-logging-pipeline.svg)

1. Your code calls `logger.info('payment ok')`: that makes an INFO record.
2. The logger compares the record's level with its threshold. INFO ≥ INFO, so it passes.
3. The record goes to every handler attached to the logger.
4. The handler's `Formatter` turns the record into a text line or a JSON object.
5. The line is written to the stream: stderr, a file, or a log collector.
6. A `logger.debug(...)` call is cheap: the gate drops it before any formatting happens.

| Level | Number | Use it for |
|---|---|---|
| `DEBUG` | 10 | details for developers (off in production) |
| `INFO` | 20 | normal milestones: "imported 120 rows" |
| `WARNING` | 30 | odd but handled: "row 14 has no email" |
| `ERROR` | 40 | an operation failed |
| `CRITICAL` | 50 | the app cannot continue |

```python
log = logging.getLogger("acme.import")  # one logger per module: __name__
log.info("imported %d rows", count)  # pass arguments; do NOT build an f-string
try:
    ...
except OSError:
    log.exception("could not read %s", path)  # ERROR + the traceback, for free
```

**Structured (JSON) logs** turn each line into an object (`{"level": "INFO", "message": "ticket
classified", "ticket_id": "T-1042", "latency_ms": 840}`), so a log platform can answer "show me
`latency_ms > 2000` for `label=billing`". Attach fields with `extra={...}`; **Exercise 5** builds
the formatter.

> [!WARNING]
> **Never log secrets or personal data.** That means API keys and tokens, passwords, `Authorization`
> headers, full request bodies from customers, and complete prompts that contain personal
> information. Logs are copied to wikis, tickets and vendors. Log *whether* a key is set, or its
> last four characters, never the key. **Exercise 6** (`redact_secrets`) is your seatbelt, not your plan.

Common traps: a library's `logging.basicConfig()` configures the *root* logger once and ignores
later calls; set `propagate = False` and replace handlers (don't stack them) when you configure your
own, or each line prints twice.

## 5. Configuration from the environment

The rule (the *twelve-factor app*): **configuration lives in the environment, not in the code.** The
same container runs in dev, staging and the customer's cluster; only the variables change.
`pydantic-settings` reads them into a validated model, so a bad value stops the app at startup
with a message that names the variable.

![Where does a setting's value come from?](assets/m03-config-precedence.svg)

1. **Defaults in code** are the bottom layer: used only when nothing above sets the value.
2. A **`.env` file** is convenient on a laptop. Real env vars override it.
3. **Environment variables** are how production and Docker configure apps.
4. **Arguments you pass in code** (or CLI flags) win over everything below.

```python
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ACME_", extra="ignore")

    max_retries: int = Field(default=3, ge=0, le=10)  # ACME_MAX_RETRIES=5  ->  5
    debug: bool = False  # ACME_DEBUG=true     ->  True
    api_key: SecretStr | None = None  # shows as SecretStr('**********')


settings = Settings()  # fails fast if ACME_MAX_RETRIES=99
settings.api_key.get_secret_value()  # the only way to see the real value
```

| TypeScript | Python |
|---|---|
| `process.env.X` (`string \| undefined`) | `Settings().x`, already typed and validated |
| `dotenv` / `import "dotenv/config"` | `env_file=".env"` in `SettingsConfigDict` |
| `zod` schema over `process.env` | the `BaseSettings` class *is* that schema |

> [!IMPORTANT]
> Commit **`.env.example`** (names, no values) and add **`.env`** to `.gitignore`. The repo already
> does both. And note the gotcha from lesson 5: `BaseSettings` forbids unknown keys by default, so a
> shared `.env` with unrelated lines raises `extra_forbidden` until you set `extra="ignore"`.

## 6. Command-line tools with Typer

**Typer** builds a CLI from a function's signature, the way FastAPI builds an API from type hints
(`commander`/`yargs` plus a schema, in one step). A parameter without a default is a positional
**argument**; with a default it becomes an `--option`; a `bool` becomes a `--flag`.

```python
import typer
from typing import Annotated
from pathlib import Path

app = typer.Typer(help="Acme text tools.", add_completion=False)


@app.command()
def words(
    path: Annotated[Path, typer.Argument(help="A UTF-8 text file")],
    top: Annotated[int, typer.Option(min=1, help="How many words")] = 5,
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON")] = False,
) -> None:
    """Show the most common words in a file."""
    if not path.is_file():
        typer.echo(f"error: file not found: {path}", err=True)  # errors go to STDERR
        raise typer.Exit(code=1)  # non-zero = failure


if __name__ == "__main__":
    app()
```

| Convention | Meaning |
|---|---|
| **exit code 0** | success |
| **exit code 1** | the tool ran and failed (missing file, API down) |
| **exit code 2** | you called it wrongly (Typer does this for bad options) |
| **stdout** | the result: what a pipe or `jq` consumes |
| **stderr** | messages for humans: errors, progress, warnings |

> [!NOTE]
> A Typer app with **one** command has no subcommand name: `acme words notes.txt` becomes
> `acme notes.txt`. Register two commands (or add an `@app.callback()`) to keep `words`.

### Testing a CLI without a terminal

`typer.testing.CliRunner` calls your app in-process and hands back the exit code and both streams,
so CLI behaviour is as testable as a function:

```mermaid
sequenceDiagram
    participant T as Test
    participant R as CliRunner
    participant A as Typer app
    participant C as Your command
    T->>R: invoke the app with a list of arguments
    R->>A: parse the arguments into typed values
    A->>C: call words with path, top and as_json
    C-->>A: write to stdout or stderr, maybe raise Exit
    A-->>R: the exit code
    R-->>T: Result with exit_code, stdout and stderr
```

```python
result = CliRunner().invoke(app, ["words", "notes.txt", "--top", "2"])
assert result.exit_code == 0
assert result.stdout.splitlines() == ["the: 3", "sat: 2"]
```

## 7. Things that changed / common traps

| Old habit | Do this instead |
|---|---|
| `open(path)` with no encoding | `open(path, encoding="utf-8")` / `Path.read_text(encoding="utf-8")` |
| `os.path.join(...)`, string paths | `pathlib.Path` |
| `except:` or `except Exception: pass` | catch the narrowest type; log or re-raise |
| `print("error ...")` for diagnostics | `logging`, written to stderr |
| `logger.info(f"user {user}")` | `logger.info("user %s", user)` (and think before logging `user`) |
| `argparse` boilerplate | Typer (or `argparse` when you cannot add a dependency) |
| `os.getenv("X")` scattered through the code | one validated `Settings` object |
| hard-coded keys, committed `.env` | environment variables; commit only `.env.example` |
| `python-dotenv` + manual casting | `pydantic-settings` (this repo's `config.py` still uses `python-dotenv` for its tiny needs) |

---

## 🧪 Run the lessons

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python modules/03_files_errors_cli/lesson_01_pathlib_and_text_files.py` | `Path` parts, write/read, streaming a file, the usual `OSError` family |
| 2 | `uv run python modules/03_files_errors_cli/lesson_02_json_jsonl_csv.py` | JSON round trips, a JSONL file with a bad line, CSV quoting and the BOM |
| 3 | `uv run python modules/03_files_errors_cli/lesson_03_exceptions_and_context_managers.py` | try/else/finally order, `raise … from`, exception notes, `@contextmanager` |
| 4 | `uv run python modules/03_files_errors_cli/lesson_04_logging.py` | levels, a traceback via `exception()`, JSON log lines, a redacting filter |
| 5 | `uv run python modules/03_files_errors_cli/lesson_05_settings_from_env.py` | the four config layers, a bad value rejected, `SecretStr` |
| 6 | `uv run python modules/03_files_errors_cli/lesson_06_typer_cli.py` | a Typer app driven by `CliRunner`: exit codes 0, 1 and 2, stdout vs stderr |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Implement the items top to bottom (later ones reuse the
exceptions from exercise 1):

```bash
uv run academy test 3        # stops at the first failure, with a readable message
```

| # | Item | Teaches |
|---|---|---|
| 1 | `AppError`, `DataFileError`, `ConfigError` | an exception hierarchy with useful attributes and messages |
| 2 | `read_jsonl` | streaming a file, per-line error reports with line numbers, never aborting on one bad line |
| 3 | `safe_load_json` | catching only what you can handle, `raise … from`, letting other `OSError`s through |
| 4 | `atomic_write_json` | temp file + `os.replace`, cleanup on failure, serialise before touching the disk |
| 5 | `JsonFormatter`, `configure_logging` | handlers, formatters, idempotent setup, `extra` fields, `propagate` |
| 6 | `redact_secrets` | recursive copy, key-name matching, never logging a secret |
| 7 | `Settings`, `load_settings` | pydantic-settings layering, `SecretStr`, turning errors into `ConfigError` |
| 8 | `version`, `words` + `app` | Typer commands, exit codes, stderr, tested with `CliRunner` |

When you are done (or truly stuck), compare with [`solutions.py`](solutions.py).
`make solutions` proves the reference answers pass every test.

## ✅ Checkpoint — can you answer these without looking?

<details>
<summary><b>1.</b> A teammate wrote <code>try: do_work() except Exception: pass</code>. What is wrong, and what do you replace it with?</summary>

It hides every failure, including bugs like `TypeError` and `KeyError`, so the program continues
with bad state and nobody knows. Catch the narrowest exception you can actually handle, and either
log it (`logger.exception(...)`) or let it propagate. If you really mean "ignore this one error",
use `contextlib.suppress(ThatError)`.
</details>

<details>
<summary><b>2.</b> What does <code>raise ConfigError("bad") from exc</code> give you that a plain <code>raise ConfigError("bad")</code> inside the <code>except</code> does not?</summary>

An explicit cause: `err.__cause__` is the original exception and the traceback says "The above
exception was the direct cause of the following exception". The user sees the friendly error, the
developer keeps the original. Without `from`, Python shows the misleading "During handling of the
above exception, another exception occurred".
</details>

<details>
<summary><b>3.</b> Why <code>logger.info("user %s", user)</code> rather than <code>logger.info(f"user {user}")</code>?</summary>

With arguments, formatting happens only if the record is actually emitted, so disabled levels cost
almost nothing, and log tools can group by the constant message template. (Either way, ask first
whether you should be logging that user at all.)
</details>

<details>
<summary><b>4.</b> <code>ACME_MAX_RETRIES=2</code> is in <code>.env</code>, <code>ACME_MAX_RETRIES=5</code> is exported in the shell, and the code calls <code>Settings(max_retries=1)</code>. Which value wins?</summary>

`1`. Order, highest first: arguments passed in code, real environment variables, the `.env` file,
then defaults. Without the argument it would be `5`; without the env var, `2`.
</details>

<details>
<summary><b>5.</b> Your script reads a customer's file fine on your Mac but raises <code>UnicodeDecodeError</code> on their Windows server. Likely cause?</summary>

`open()` without `encoding=` uses the OS default encoding (not UTF-8 everywhere). Pass
`encoding="utf-8"` explicitly (or `utf-8-sig` for Excel exports with a BOM) on every read and write.
</details>

<details>
<summary><b>6.</b> A CLI prints its error message with <code>print</code> and exits 0. Why will the customer's pipeline misbehave?</summary>

Scripts and CI decide success from the **exit code**, and read results from **stdout**. A failure
that exits 0 looks like success, and an error text on stdout pollutes whatever consumes the output.
Send errors to stderr (`typer.echo(..., err=True)`) and exit non-zero (`raise typer.Exit(code=1)`).
</details>

## 🧭 FDE field notes

- **One bad row must never kill a 40,000-row import.** Collect errors with row/line numbers, finish
  the run, and hand the customer a report they can fix in a spreadsheet.
- **Write files atomically** (temp file + replace) for anything another process reads, such as state
  files, caches and exports. "The job crashed and left a half-written file" is a classic 3 am call.
- **Decide the log contract on day one**: JSON lines to stderr, no secrets, one `request_id` per
  unit of work. When the customer's platform team asks "what do your logs look like?" you have an answer.
- **Fail at startup, not at 3 pm.** Validate configuration when the process starts and name the
  variable (`ACME_MAX_RETRIES: Input should be <= 10`). Ship a `.env.example` and a `--check-config` command.
- **Make the CLI the first interface.** A `words`-style command that runs the same code as your
  service lets the customer's engineers reproduce a problem in one line without your help.
- **Never paste a real key into a ticket, chat or log.** If one escapes, rotate it; do not "just delete the message".

## ➡ Next

[Module 04 · HTTP & async Python](../04_http_and_async/README.md) — `httpx`, `asyncio`, concurrency
limits, retries, backoff and timeouts: how to call other systems without hanging.
