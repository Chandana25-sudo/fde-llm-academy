"""Module 03 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare."""

from __future__ import annotations

import json
import logging
import os
import re
import sys
import tempfile
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Annotated, Any

import typer
from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


# --------------------------------------------------------------------------- exercise 1 ----
class AppError(Exception):
    """Base class of every error this app raises on purpose."""

    def __init__(self, message: str, *, hint: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint

    def __str__(self) -> str:
        return f"{self.message} (hint: {self.hint})" if self.hint else self.message


class DataFileError(AppError):
    """A data file could not be read or parsed."""

    def __init__(
        self, path: str | Path, message: str, *, line: int | None = None, hint: str | None = None
    ) -> None:
        self.path = Path(path)
        self.line = line
        where = f"{self.path}:{line}" if line is not None else str(self.path)
        super().__init__(f"{where}: {message}", hint=hint)


class ConfigError(AppError):
    """A setting is missing or invalid."""

    def __init__(self, setting: str, message: str, *, hint: str | None = None) -> None:
        self.setting = setting
        super().__init__(f"{setting}: {message}", hint=hint)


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
    result = JsonlResult(records=[], errors=[])
    try:
        with Path(path).open(encoding="utf-8") as handle:  # lazy: one line at a time
            for number, line in enumerate(handle, start=1):
                text = line.strip()
                if not text:
                    continue  # blank lines are skipped but still counted by enumerate
                try:
                    value = json.loads(text)
                except json.JSONDecodeError as exc:
                    result.errors.append(LineError(number, f"invalid JSON: {exc.msg}", text))
                    continue
                if isinstance(value, dict):
                    result.records.append(value)
                else:
                    message = f"expected a JSON object, got {type(value).__name__}"
                    result.errors.append(LineError(number, message, text))
    except FileNotFoundError as exc:
        raise DataFileError(path, "file not found") from exc
    except UnicodeDecodeError as exc:
        raise DataFileError(path, "not valid UTF-8") from exc
    return result


# --------------------------------------------------------------------------- exercise 3 ----
def safe_load_json(path: str | Path, *, default: Any = None) -> Any:
    try:
        text = Path(path).read_text(encoding="utf-8")
    except FileNotFoundError:
        return default  # ONLY "missing" is recoverable; permissions etc. propagate untouched
    except UnicodeDecodeError as exc:
        raise DataFileError(path, "not valid UTF-8") from exc
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise DataFileError(
            path,
            f"invalid JSON: {exc.msg}",
            line=exc.lineno,
            hint="check for trailing commas and unquoted keys",
        ) from exc  # `from exc` keeps the original error as __cause__


# --------------------------------------------------------------------------- exercise 4 ----
def atomic_write_json(path: str | Path, data: Any, *, indent: int = 2) -> None:
    target = Path(path)
    # Serialise BEFORE touching the disk: a TypeError here leaves any existing file intact.
    text = json.dumps(data, indent=indent, ensure_ascii=False) + "\n"
    target.parent.mkdir(parents=True, exist_ok=True)
    # The temp file lives in the SAME folder so os.replace stays on one filesystem (atomic).
    fd, tmp_name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
        os.replace(tmp_name, target)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)  # never leave *.tmp litter behind
        raise


# --------------------------------------------------------------------------- exercise 5 ----
_STANDARD_ATTRS = set(vars(logging.LogRecord("", 0, "", 0, "", (), None))) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    """One JSON object per line."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        # Fields passed as extra={...} are plain attributes on the record.
        payload.update({k: v for k, v in vars(record).items() if k not in _STANDARD_ATTRS})
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str, ensure_ascii=False)


def configure_logging(
    level: str | int = "INFO",
    *,
    stream: IO[str] | None = None,
    json_format: bool = False,
    name: str = "acme",
) -> logging.Logger:
    if isinstance(level, str):
        levels = logging.getLevelNamesMapping()
        if level.upper() not in levels:
            raise ValueError(f"unknown log level {level!r}; expected one of: {', '.join(levels)}")
        level = levels[level.upper()]

    logger = logging.getLogger(name)
    for old in list(
        logger.handlers
    ):  # replace, never stack: calling twice must not duplicate lines
        logger.removeHandler(old)

    handler = logging.StreamHandler(stream if stream is not None else sys.stderr)
    handler.setFormatter(
        JsonFormatter() if json_format else logging.Formatter("%(levelname)s %(name)s: %(message)s")
    )
    logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False  # otherwise the root logger prints every line a second time
    return logger


# --------------------------------------------------------------------------- exercise 6 ----
REDACTED = "***REDACTED***"
SECRET_WORDS = ("key", "token", "secret", "password", "authorization", "credential")


def redact_secrets(data: Any) -> Any:
    if isinstance(data, Mapping):
        return {
            key: REDACTED
            if any(word in str(key).lower() for word in SECRET_WORDS)
            else redact_secrets(value)
            for key, value in data.items()
        }
    if isinstance(data, list):
        return [redact_secrets(item) for item in data]
    if isinstance(data, tuple):
        return tuple(redact_secrets(item) for item in data)
    return data


# --------------------------------------------------------------------------- exercise 7 ----
class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ACME_", extra="ignore")

    app_name: str = "acme-tools"
    debug: bool = False
    max_retries: int = Field(default=3, ge=0, le=10)
    timeout_seconds: float = Field(default=30.0, gt=0)
    api_key: SecretStr | None = None
    base_url: str = "https://api.acme.example"


def load_settings(
    env_file: str | Path | None = None, overrides: Mapping[str, Any] | None = None
) -> Settings:
    try:
        # Layering (highest first): init arguments, environment, .env file, defaults.
        return Settings(_env_file=env_file, **dict(overrides or {}))  # type: ignore[call-arg]
    except ValidationError as exc:
        problems = "; ".join(
            f"ACME_{str(err['loc'][0]).upper()}: {err['msg']}" for err in exc.errors()
        )
        raise ConfigError(
            "settings", problems, hint="check the ACME_* environment variables and your .env file"
        ) from exc


# --------------------------------------------------------------------------- exercise 8 ----
VERSION = "1.0.0"

app = typer.Typer(help="Acme text tools.", add_completion=False)

_WORD = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)*")


@app.command()
def version() -> None:
    """Print the version."""
    typer.echo(f"acme-tools {VERSION}")


@app.command()
def words(
    path: Annotated[Path, typer.Argument(help="A UTF-8 text file")],
    top: Annotated[int, typer.Option(min=1, help="How many words to show")] = 5,
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON instead of text")] = False,
) -> None:
    """Show the most common words in a file."""
    if not path.is_file():
        typer.echo(f"error: file not found: {path}", err=True)  # errors belong on stderr
        raise typer.Exit(code=1)
    counts = Counter(_WORD.findall(path.read_text(encoding="utf-8").lower()))
    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:top]
    if as_json:
        typer.echo(json.dumps(dict(ranked)))
    else:
        for word, count in ranked:
            typer.echo(f"{word}: {count}")
