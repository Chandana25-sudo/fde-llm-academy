"""Module 03 -- YOUR exercises. Implement each one, then run:

    uv run academy test 3        # stops at the first failure, with a readable message

Work top to bottom: later exercises reuse earlier ones (exercise 1's exceptions show up in 2, 3
and 7). Stuck? Read the hint under the item, re-read the matching README section, and only then
peek at solutions.py.

No API and no client: this module is the plumbing every customer tool needs -- files, errors,
logs, configuration and a command line.
"""

from __future__ import annotations

import json  # noqa: F401  (exercises 2-5)
import logging
import os  # noqa: F401  (exercise 4)
import re  # noqa: F401  (exercise 8)
import sys  # noqa: F401  (exercise 5)
from collections import Counter  # noqa: F401  (exercise 8)
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Annotated, Any  # noqa: F401

import typer
from pydantic import Field, SecretStr, ValidationError  # noqa: F401  (exercise 7)
from pydantic_settings import BaseSettings, SettingsConfigDict  # noqa: F401  (exercise 7)


# --------------------------------------------------------------------------- exercise 1 ----
class AppError(Exception):
    """REPLACE the ``__init__`` below. The base class of every error THIS app raises on purpose.

        AppError(message, *, hint=None)

    * keep ``self.message`` and ``self.hint`` (``hint`` is an optional "what to try next")
    * ``str(error)`` is the message, or ``"<message> (hint: <hint>)"`` when there is a hint
    * it must remain an ``Exception`` (and NOT a ValueError or OSError: it is its own family)

    Why: callers can write ``except AppError`` to catch "problems we know how to explain" and let
    genuine bugs (TypeError, KeyError ...) crash loudly. Hint: override ``__str__``, and call
    ``super().__init__(message)``.
    """

    def __init__(self, message: str, *, hint: str | None = None) -> None:
        raise NotImplementedError("exercise 1: AppError")


class DataFileError(AppError):
    """REPLACE the ``__init__``. A data file could not be read or parsed.

        DataFileError(path, message, *, line=None, hint=None)

    * ``self.path`` is a ``Path`` (accept str or Path); ``self.line`` is the optional line number
    * the text starts with the location:   ``"data/a.json: bad comma"``
      or, when ``line`` is given:          ``"data/a.json:3: bad comma"``
      (then the optional hint suffix from AppError, e.g. ``"... (hint: check commas)"``)
    """

    def __init__(
        self, path: str | Path, message: str, *, line: int | None = None, hint: str | None = None
    ) -> None:
        raise NotImplementedError("exercise 1: DataFileError")


class ConfigError(AppError):
    """REPLACE the ``__init__``. A setting is missing or invalid.

        ConfigError(setting, message, *, hint=None)

    ``self.setting`` is the name of the setting; the text is ``"<setting>: <message>"`` (plus the
    hint suffix), e.g. ``"ACME_API_KEY: is required (hint: export it first)"``.
    """

    def __init__(self, setting: str, message: str, *, hint: str | None = None) -> None:
        raise NotImplementedError("exercise 1: ConfigError")


# --------------------------------------------------------------------------- exercise 2 ----
@dataclass(frozen=True)
class LineError:
    """Given. One bad line of a JSONL file."""

    line_number: int  # 1-based
    message: str
    text: str  # the offending line, stripped


@dataclass
class JsonlResult:
    """Given. What ``read_jsonl`` returns: the good records and a report of the bad lines."""

    records: list[dict[str, Any]]
    errors: list[LineError]


def read_jsonl(path: str | Path) -> JsonlResult:
    """Read a JSON Lines file: one JSON OBJECT per line. Bad lines are reported, not fatal.

    * open as UTF-8 and read LINE BY LINE (a 5 GB file must not be loaded whole)
    * blank / whitespace-only lines are skipped silently (but they still count for numbering)
    * a line that is not valid JSON -> ``LineError(n, f"invalid JSON: {exc.msg}", text)``
    * valid JSON that is not an object (a list, number, string, null) ->
      ``LineError(n, f"expected a JSON object, got {type(value).__name__}", text)``
    * ``n`` counts from 1; ``text`` is the stripped line; records keep file order
    * the file does not exist -> ``DataFileError(path, "file not found")``
    * the file is not valid UTF-8 -> ``DataFileError(path, "not valid UTF-8")`` ``from`` the original

    Hint: ``json.JSONDecodeError`` (a ValueError subclass) has ``.msg``; ``enumerate(handle, 1)``.
    """
    raise NotImplementedError("exercise 2: read_jsonl")


# --------------------------------------------------------------------------- exercise 3 ----
def safe_load_json(path: str | Path, *, default: Any = None) -> Any:
    """Load one JSON file, with failures you can act on.

    * the file does not exist -> return ``default`` (the very object you were given)
    * invalid JSON -> ``DataFileError(path, f"invalid JSON: {exc.msg}", line=exc.lineno,
      hint="check for trailing commas and unquoted keys")`` raised ``from exc`` so the original
      stays available as ``__cause__``
    * not valid UTF-8 -> ``DataFileError(path, "not valid UTF-8")`` ``from`` the original
    * every OTHER problem (permissions, the path is a folder ...) must NOT be swallowed: let the
      ``OSError`` propagate. Catch ``FileNotFoundError`` only, never ``except Exception``.

    TS: a ``readFileSync`` + ``JSON.parse`` wrapped in the right try/catch.
    """
    raise NotImplementedError("exercise 3: safe_load_json")


# --------------------------------------------------------------------------- exercise 4 ----
def atomic_write_json(path: str | Path, data: Any, *, indent: int = 2) -> None:
    """Write ``data`` as JSON so that a reader NEVER sees a half-written file.

    1. serialise FIRST: ``json.dumps(data, indent=indent, ensure_ascii=False) + "\\n"``. If ``data``
       cannot be serialised (``TypeError``) any existing file must be left exactly as it was
    2. create missing parent folders
    3. write the text (UTF-8) to a temporary file in the SAME folder, then ``os.replace`` it over
       ``path``: the swap is atomic, so a crash leaves the old file or the new one, never half
    4. if anything fails after the temporary file exists, delete it and re-raise: no ``*.tmp`` litter

    Hint: ``tempfile.NamedTemporaryFile(delete=False, dir=...)`` or build ``path.with_name(...)``;
    ``try`` / ``except BaseException`` / ``raise`` for the cleanup.
    """
    raise NotImplementedError("exercise 4: atomic_write_json")


# --------------------------------------------------------------------------- exercise 5 ----
class JsonFormatter(logging.Formatter):
    """REPLACE ``format``: render a log record as ONE line of JSON.

    Keys: ``level`` (the level name), ``logger`` (the logger's name), ``message`` (the record's
    final message, i.e. ``record.getMessage()``), then every field passed through ``extra={...}``,
    and ``exception`` (the formatted traceback text) when the record carries ``exc_info``.
    Values that JSON cannot hold are stringified (``json.dumps(..., default=str)``).

    No timestamp, on purpose: tests must be deterministic. A real one adds a ``time`` field.

    Hint: ``extra`` fields become attributes of the record. They are the keys of ``vars(record)``
    that are NOT in ``logging.LogRecord("", 0, "", 0, "", (), None).__dict__`` plus "message"
    and "asctime".
    """

    def format(self, record: logging.LogRecord) -> str:
        raise NotImplementedError("exercise 5: JsonFormatter.format")


def configure_logging(
    level: str | int = "INFO",
    *,
    stream: IO[str] | None = None,
    json_format: bool = False,
    name: str = "acme",
) -> logging.Logger:
    """Return the logger ``name``, configured to write to ``stream`` (default ``sys.stderr``).

    * ``level``: a level name in any case (``"debug"``) or a number; an unknown name ->
      ``ValueError`` (hint: ``logging.getLevelNamesMapping()``)
    * exactly ONE ``logging.StreamHandler`` writing to ``stream``; calling again for the same
      ``name`` must REPLACE the handlers, never stack them (or every line prints twice)
    * ``propagate = False`` so the root logger does not print each line a second time
    * text format ``"%(levelname)s %(name)s: %(message)s"``, e.g. ``INFO acme: imported 3 rows``;
      with ``json_format=True`` use ``JsonFormatter`` instead
    """
    raise NotImplementedError("exercise 5: configure_logging")


# --------------------------------------------------------------------------- exercise 6 ----
REDACTED = "***REDACTED***"
SECRET_WORDS = ("key", "token", "secret", "password", "authorization", "credential")


def redact_secrets(data: Any) -> Any:
    """Return a COPY of ``data`` that is safe to log: secret values are masked.

    * a dict KEY that contains any of ``SECRET_WORDS`` (compare ``str(key).lower()``) has its value
      replaced by ``REDACTED`` -- whatever the value was, even a nested dict or list
    * every other value is searched recursively: dicts, lists and tuples (a tuple stays a tuple)
    * anything else (str, int, None ...) is returned unchanged
    * the input is never modified

        redact_secrets({"user": "ada", "api_key": "abc", "db": {"password": "x", "host": "h"}})
        == {"user": "ada", "api_key": "***REDACTED***", "db": {"password": "***REDACTED***", "host": "h"}}

    The substring match is deliberately over-cautious: hiding a harmless value is cheaper than
    leaking a real one. Use it as ``logger.info("config: %s", redact_secrets(config))``.
    """
    raise NotImplementedError("exercise 6: redact_secrets")


# --------------------------------------------------------------------------- exercise 7 ----
class Settings(BaseSettings):
    """REPLACE this body with a ``pydantic_settings.BaseSettings`` model.

    Configuration: environment variables are prefixed ``ACME_`` (``ACME_MAX_RETRIES`` ->
    ``max_retries``) and unrelated variables / ``.env`` lines are ignored (``extra="ignore"``).
    Use ``model_config = SettingsConfigDict(env_prefix="ACME_", extra="ignore")``.

    Fields (all optional, so ``Settings()`` works with nothing set):
      * ``app_name: str``            default ``"acme-tools"``
      * ``debug: bool``              default ``False``     (``ACME_DEBUG=true`` -> True)
      * ``max_retries: int``         default ``3``, between 0 and 10 inclusive
      * ``timeout_seconds: float``   default ``30.0``, must be greater than 0
      * ``api_key: SecretStr | None``  default ``None``  (a SecretStr never shows in repr / logs)
      * ``base_url: str``            default ``"https://api.acme.example"``
    """


def load_settings(
    env_file: str | Path | None = None, overrides: Mapping[str, Any] | None = None
) -> Settings:
    """Build ``Settings`` from, highest priority first: ``overrides``, environment variables,
    the ``env_file`` (if given), then the defaults.

    * ``Settings(_env_file=env_file, **overrides)`` does all of the layering for you
    * a ``ValidationError`` becomes ONE ``ConfigError("settings", "<problems>", hint=...)``
      raised ``from`` the original, where ``<problems>`` joins ``f"ACME_{NAME}: {msg}"`` for every
      error with ``"; "`` (``NAME`` is the upper-cased field name), e.g.
      ``"ACME_MAX_RETRIES: Input should be less than or equal to 10"``. Pick any helpful ``hint``.
    """
    raise NotImplementedError("exercise 7: load_settings")


# --------------------------------------------------------------------------- exercise 8 ----
VERSION = "1.0.0"

app = typer.Typer(help="Acme text tools.", add_completion=False)

# Register BOTH functions below on ``app`` with ``@app.command()``, then give them bodies.
# Typer turns each function's type hints into the command line. Two commands are needed: a Typer
# app with a single command has NO subcommand name, so ``acme words ...`` would stop working.


def version() -> None:
    """Command ``version``: print ``acme-tools 1.0.0`` (use ``VERSION``) and exit 0.

    Use ``typer.echo(...)`` rather than ``print`` -- it plays well with Typer's test runner.
    """
    raise NotImplementedError("exercise 8: version")


def words(path: Path, top: int = 5, as_json: bool = False) -> None:
    """Command ``words PATH [--top N] [--json]``: show the most common words in a file.

    * ``PATH`` is a required positional argument; ``--top`` is an int option, default 5, minimum 1
      (``Annotated[int, typer.Option(min=1)]``); ``--json`` is a flag: keep the parameter name
      ``as_json`` but declare ``typer.Option("--json")`` so the command line says ``--json``
    * read the file as UTF-8; words are the lowercase matches of ``[a-z0-9]+(?:'[a-z0-9]+)*``
    * rank by count DESCENDING then word ASCENDING; keep the first ``top``
    * text mode prints one ``"<word>: <count>"`` line per word; ``--json`` prints ONE JSON object
      such as ``{"the": 3, "cat": 1}`` (insertion order = rank order)
    * a missing file: print ``error: file not found: <path>`` to STDERR
      (``typer.echo(..., err=True)``), nothing to stdout, and exit with code 1
      (``raise typer.Exit(code=1)``)

    Typer rejects ``--top 0`` by itself, with exit code 2 ("you called the tool wrongly").
    """
    raise NotImplementedError("exercise 8: words")
