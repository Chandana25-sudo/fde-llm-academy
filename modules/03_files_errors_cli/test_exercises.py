"""Tests for module 03. Run:  uv run academy test 3

Everything happens in pytest's temporary folders and in memory: no network, no API key, and
nothing is written outside the temp dir. Failure messages say what to fix.
"""

from __future__ import annotations

import io
import json
import logging
import os
import sys
import uuid
from pathlib import Path

import pytest
from pydantic import ValidationError
from typer.testing import CliRunner

runner = CliRunner()


@pytest.fixture(autouse=True)
def no_acme_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Start every test with no ACME_* variables, wherever the tests are run."""
    for key in [k for k in os.environ if k.startswith("ACME_")]:
        monkeypatch.delenv(key)


@pytest.fixture
def logger_name():
    name = f"test.{uuid.uuid4().hex[:8]}"  # a unique logger per test: no cross-test leakage
    yield name
    logger = logging.getLogger(name)
    for handler in list(logger.handlers):
        logger.removeHandler(handler)


# ---------------------------------------------------------------------------- exercise 1 ----
def test_app_error_message_and_hint(ex):
    plain = ex.AppError("it broke")
    assert str(plain) == "it broke"
    assert plain.message == "it broke"
    assert plain.hint is None
    hinted = ex.AppError("it broke", hint="try again")
    assert str(hinted) == "it broke (hint: try again)"
    assert hinted.hint == "try again"


def test_data_file_error_names_the_file_and_line(ex):
    err = ex.DataFileError("data/a.json", "bad comma")
    assert str(err) == "data/a.json: bad comma"
    assert err.path == Path("data/a.json")
    assert err.line is None
    located = ex.DataFileError(Path("data/a.json"), "bad comma", line=3, hint="check commas")
    assert str(located) == "data/a.json:3: bad comma (hint: check commas)"
    assert located.line == 3


def test_config_error_names_the_setting(ex):
    err = ex.ConfigError("ACME_API_KEY", "is required", hint="export it first")
    assert str(err) == "ACME_API_KEY: is required (hint: export it first)"
    assert err.setting == "ACME_API_KEY"


def test_error_hierarchy(ex):
    assert issubclass(ex.DataFileError, ex.AppError)
    assert issubclass(ex.ConfigError, ex.AppError)
    assert issubclass(ex.AppError, Exception)
    assert not issubclass(ex.AppError, (ValueError, OSError)), "AppError is its own family"
    with pytest.raises(ex.AppError):
        raise ex.ConfigError("x", "boom")


# ---------------------------------------------------------------------------- exercise 2 ----
def test_read_jsonl_good_and_bad_lines(ex, tmp_path):
    path = tmp_path / "events.jsonl"
    path.write_text(
        '{"id": 1}\n{"id": 2}\n{oops\n[1, 2]\n\n   \n{"id": 7}\n"just text"\n',
        encoding="utf-8",
    )
    result = ex.read_jsonl(path)
    assert result.records == [{"id": 1}, {"id": 2}, {"id": 7}]
    assert [e.line_number for e in result.errors] == [3, 4, 8], "numbering counts blank lines"
    assert result.errors[0].message.startswith("invalid JSON: ")
    assert result.errors[0].text == "{oops"
    assert result.errors[1].message == "expected a JSON object, got list"
    assert result.errors[1].text == "[1, 2]"
    assert result.errors[2].message == "expected a JSON object, got str"


def test_read_jsonl_accepts_str_paths_and_empty_files(ex, tmp_path):
    path = tmp_path / "empty.jsonl"
    path.write_text("", encoding="utf-8")
    result = ex.read_jsonl(str(path))
    assert (result.records, result.errors) == ([], [])


def test_read_jsonl_missing_file_is_a_data_file_error(ex, tmp_path):
    with pytest.raises(ex.DataFileError, match="file not found") as info:
        ex.read_jsonl(tmp_path / "nope.jsonl")
    assert info.value.path == tmp_path / "nope.jsonl"


def test_read_jsonl_bad_encoding(ex, tmp_path):
    path = tmp_path / "latin1.jsonl"
    path.write_bytes(b'{"a": 1}\n\xff\xfe\n')
    with pytest.raises(ex.DataFileError, match="not valid UTF-8") as info:
        ex.read_jsonl(path)
    assert isinstance(info.value.__cause__, UnicodeDecodeError), "use `raise ... from exc`"


# ---------------------------------------------------------------------------- exercise 3 ----
def test_safe_load_json_reads_a_file(ex, tmp_path):
    path = tmp_path / "config.json"
    path.write_text('{"name": "Zürich", "n": [1, 2]}', encoding="utf-8")
    assert ex.safe_load_json(path) == {"name": "Zürich", "n": [1, 2]}


def test_safe_load_json_missing_file_returns_the_default(ex, tmp_path):
    marker = {"fallback": True}
    assert ex.safe_load_json(tmp_path / "missing.json") is None
    assert ex.safe_load_json(tmp_path / "missing.json", default=marker) is marker


def test_safe_load_json_invalid_json_explains_where(ex, tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{\n  "a": 1,\n}\n', encoding="utf-8")
    with pytest.raises(ex.DataFileError) as info:
        ex.safe_load_json(path)
    err = info.value
    assert err.line == 3
    assert "invalid JSON" in str(err)
    assert "hint:" in str(err), "include the hint about trailing commas"
    assert isinstance(err.__cause__, json.JSONDecodeError), "use `raise ... from exc`"


def test_safe_load_json_bad_encoding(ex, tmp_path):
    path = tmp_path / "binary.json"
    path.write_bytes(b"\xff\xfe\x00")
    with pytest.raises(ex.DataFileError, match="not valid UTF-8"):
        ex.safe_load_json(path)


def test_safe_load_json_does_not_swallow_other_oserrors(ex, tmp_path):
    with pytest.raises(OSError):  # a folder is not a file: that is a real problem, not "missing"
        ex.safe_load_json(tmp_path, default={})


# ---------------------------------------------------------------------------- exercise 4 ----
def test_atomic_write_json_content_and_folders(ex, tmp_path):
    target = tmp_path / "out" / "deep" / "data.json"
    ex.atomic_write_json(target, {"city": "Zürich", "n": [1, 2]})
    assert (
        target.read_text(encoding="utf-8")
        == json.dumps({"city": "Zürich", "n": [1, 2]}, indent=2, ensure_ascii=False) + "\n"
    )
    assert sorted(p.name for p in target.parent.iterdir()) == ["data.json"], "no temp files left"


def test_atomic_write_json_overwrites_and_honours_indent(ex, tmp_path):
    target = tmp_path / "data.json"
    target.write_text("old", encoding="utf-8")
    ex.atomic_write_json(target, {"a": 1}, indent=4)
    assert target.read_text(encoding="utf-8") == '{\n    "a": 1\n}\n'


def test_atomic_write_json_failed_serialisation_keeps_the_old_file(ex, tmp_path):
    target = tmp_path / "data.json"
    target.write_text('{"keep": "me"}', encoding="utf-8")
    with pytest.raises(TypeError):
        ex.atomic_write_json(target, {"bad": object()})
    assert target.read_text(encoding="utf-8") == '{"keep": "me"}'
    assert [p.name for p in tmp_path.iterdir()] == ["data.json"]


def test_atomic_write_json_cleans_up_when_the_swap_fails(ex, tmp_path, monkeypatch):
    target = tmp_path / "data.json"
    target.write_text('{"keep": "me"}', encoding="utf-8")

    def broken_replace(src, dst):
        raise OSError("disk on fire")

    monkeypatch.setattr(os, "replace", broken_replace)
    with pytest.raises(OSError, match="disk on fire"):
        ex.atomic_write_json(target, {"new": True})
    assert target.read_text(encoding="utf-8") == '{"keep": "me"}'
    assert [p.name for p in tmp_path.iterdir()] == ["data.json"], "delete the temp file on failure"


# ---------------------------------------------------------------------------- exercise 5 ----
def test_configure_logging_text_format_and_levels(ex, logger_name):
    buffer = io.StringIO()
    log = ex.configure_logging("INFO", stream=buffer, name=logger_name)
    log.debug("hidden")
    log.info("imported %d rows", 3)
    log.warning("careful")
    assert buffer.getvalue() == (
        f"INFO {logger_name}: imported 3 rows\nWARNING {logger_name}: careful\n"
    )


def test_configure_logging_accepts_names_in_any_case_and_numbers(ex, logger_name):
    buffer = io.StringIO()
    log = ex.configure_logging("debug", stream=buffer, name=logger_name)
    log.debug("now visible")
    assert "DEBUG" in buffer.getvalue()
    assert ex.configure_logging(logging.ERROR, stream=io.StringIO(), name=logger_name).level == 40
    with pytest.raises(ValueError):
        ex.configure_logging("chatty", stream=io.StringIO(), name=logger_name)


def test_configure_logging_replaces_handlers_instead_of_stacking(ex, logger_name):
    first, second = io.StringIO(), io.StringIO()
    ex.configure_logging(stream=first, name=logger_name)
    log = ex.configure_logging(stream=second, name=logger_name)
    log.info("once")
    assert len(log.handlers) == 1, "calling twice must not add a second handler"
    assert first.getvalue() == ""
    assert second.getvalue().count("once") == 1
    assert log.propagate is False


def test_configure_logging_defaults_to_stderr(ex, logger_name, capsys):
    log = ex.configure_logging(name=logger_name)
    log.info("to stderr")
    captured = capsys.readouterr()
    assert "to stderr" in captured.err
    assert captured.out == ""
    assert log.handlers[0].stream is sys.stderr


def test_configure_logging_json_lines_with_extra_fields(ex, logger_name):
    buffer = io.StringIO()
    log = ex.configure_logging("INFO", stream=buffer, json_format=True, name=logger_name)
    log.info(
        "classified %s", "T-1", extra={"ticket_id": "T-1", "latency_ms": 840, "path": Path("a/b")}
    )
    lines = buffer.getvalue().splitlines()
    assert len(lines) == 1, "one JSON object per line"
    payload = json.loads(lines[0])
    assert payload == {
        "level": "INFO",
        "logger": logger_name,
        "message": "classified T-1",
        "ticket_id": "T-1",
        "latency_ms": 840,
        "path": str(Path("a/b")),
    }


def test_configure_logging_json_includes_the_traceback(ex, logger_name):
    buffer = io.StringIO()
    log = ex.configure_logging(stream=buffer, json_format=True, name=logger_name)
    try:
        raise ValueError("kaboom")
    except ValueError:
        log.exception("failed")
    payload = json.loads(buffer.getvalue())
    assert payload["level"] == "ERROR"
    assert "Traceback" in payload["exception"]
    assert "ValueError: kaboom" in payload["exception"]


# ---------------------------------------------------------------------------- exercise 6 ----
def test_redact_secrets_masks_by_key_name(ex):
    config = {
        "user": "ada",
        "api_key": "abc",
        "X-Api-Key": "def",
        "Authorization": "Bearer xyz",
        "db_password": "hunter2",
        "client_secret": "s",
        "ACCESS_TOKEN": "t",
        "retries": 3,
    }
    safe = ex.redact_secrets(config)
    assert safe == {
        "user": "ada",
        "api_key": ex.REDACTED,
        "X-Api-Key": ex.REDACTED,
        "Authorization": ex.REDACTED,
        "db_password": ex.REDACTED,
        "client_secret": ex.REDACTED,
        "ACCESS_TOKEN": ex.REDACTED,
        "retries": 3,
    }


def test_redact_secrets_walks_nested_data_and_hides_whole_secret_subtrees(ex):
    data = {
        "db": {"host": "h", "password": "x"},
        "accounts": [{"name": "a", "token": "t1"}, {"name": "b", "token": "t2"}],
        "pair": ({"secret": 1}, "plain"),
        "credentials": {"user": "u", "pass": "p"},
        "number": 5,
    }
    assert ex.redact_secrets(data) == {
        "db": {"host": "h", "password": ex.REDACTED},
        "accounts": [{"name": "a", "token": ex.REDACTED}, {"name": "b", "token": ex.REDACTED}],
        "pair": ({"secret": ex.REDACTED}, "plain"),
        "credentials": ex.REDACTED,
        "number": 5,
    }


def test_redact_secrets_returns_a_copy(ex):
    original = {"api_key": "abc", "nested": {"token": "t", "ok": [1]}}
    snapshot = json.loads(json.dumps(original))
    safe = ex.redact_secrets(original)
    assert original == snapshot, "never modify the input"
    assert safe["nested"] is not original["nested"]
    assert ex.redact_secrets("plain text") == "plain text"
    assert ex.redact_secrets(None) is None


# ---------------------------------------------------------------------------- exercise 7 ----
def test_settings_defaults(ex):
    settings = ex.Settings(_env_file=None)
    assert settings.app_name == "acme-tools"
    assert settings.debug is False
    assert settings.max_retries == 3
    assert settings.timeout_seconds == 30.0
    assert settings.api_key is None
    assert settings.base_url == "https://api.acme.example"


def test_settings_read_prefixed_env_vars_and_convert_types(ex, monkeypatch):
    monkeypatch.setenv("ACME_DEBUG", "true")
    monkeypatch.setenv("ACME_MAX_RETRIES", "7")
    monkeypatch.setenv("ACME_TIMEOUT_SECONDS", "2.5")
    monkeypatch.setenv("MAX_RETRIES", "99")  # no prefix: must be ignored
    settings = ex.Settings(_env_file=None)
    assert settings.debug is True
    assert settings.max_retries == 7
    assert settings.timeout_seconds == 2.5


def test_settings_hide_the_api_key(ex, monkeypatch):
    monkeypatch.setenv("ACME_API_KEY", "demo-key-1234")
    settings = ex.Settings(_env_file=None)
    assert settings.api_key.get_secret_value() == "demo-key-1234"
    assert "demo-key-1234" not in repr(settings)
    assert "demo-key-1234" not in str(settings.model_dump())


def test_load_settings_layers_dotenv_env_and_overrides(ex, tmp_path, monkeypatch):
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        "ACME_APP_NAME=from-dotenv\nACME_MAX_RETRIES=2\nUNRELATED_TOOL=1\n", encoding="utf-8"
    )
    settings = ex.load_settings(dotenv)
    assert (settings.app_name, settings.max_retries) == ("from-dotenv", 2), ".env beats defaults"

    monkeypatch.setenv("ACME_MAX_RETRIES", "5")
    assert ex.load_settings(dotenv).max_retries == 5, "environment beats .env"

    settings = ex.load_settings(dotenv, overrides={"max_retries": 1})
    assert settings.max_retries == 1, "explicit overrides beat the environment"
    assert settings.app_name == "from-dotenv"


def test_load_settings_without_arguments_uses_defaults(ex):
    assert ex.load_settings().max_retries == 3


def test_load_settings_turns_validation_errors_into_config_errors(ex, monkeypatch):
    monkeypatch.setenv("ACME_MAX_RETRIES", "99")
    monkeypatch.setenv("ACME_TIMEOUT_SECONDS", "0")
    with pytest.raises(ex.ConfigError) as info:
        ex.load_settings()
    message = str(info.value)
    assert info.value.setting == "settings"
    assert "ACME_MAX_RETRIES: " in message
    assert "ACME_TIMEOUT_SECONDS: " in message
    assert "; " in message, "join the problems with '; '"
    assert isinstance(info.value.__cause__, ValidationError), "use `raise ... from exc`"


# ---------------------------------------------------------------------------- exercise 8 ----
SAMPLE = "The cat sat. The dog sat. The END. Don't stop, don't!"


@pytest.fixture
def sample(tmp_path) -> Path:
    path = tmp_path / "notes.txt"
    path.write_text(SAMPLE, encoding="utf-8")
    return path


def test_version_command(ex):
    result = runner.invoke(ex.app, ["version"])
    assert result.exit_code == 0
    assert result.stdout.strip() == "acme-tools 1.0.0"


def test_words_prints_ranked_lines(ex, sample):
    result = runner.invoke(ex.app, ["words", str(sample), "--top", "3"])
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == ["the: 3", "don't: 2", "sat: 2"]


def test_words_default_top_is_five(ex, sample):
    result = runner.invoke(ex.app, ["words", str(sample)])
    assert result.exit_code == 0
    assert len(result.stdout.splitlines()) == 5


def test_words_json_output_keeps_rank_order(ex, sample):
    result = runner.invoke(ex.app, ["words", str(sample), "--json", "--top", "2"])
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload == {"the": 3, "don't": 2}
    assert list(payload) == ["the", "don't"]


def test_words_missing_file_fails_cleanly(ex, tmp_path):
    result = runner.invoke(ex.app, ["words", str(tmp_path / "missing.txt")])
    assert result.exit_code == 1
    assert "file not found" in result.stderr, "send the error to stderr: typer.echo(..., err=True)"
    assert result.stdout == "", "nothing on stdout when the command fails"


def test_words_rejects_top_below_one(ex, sample):
    result = runner.invoke(ex.app, ["words", str(sample), "--top", "0"])
    assert result.exit_code == 2, "Typer reports usage errors with exit code 2 (use min=1)"


def test_help_lists_both_commands(ex):
    result = runner.invoke(ex.app, ["--help"])
    assert result.exit_code == 0
    assert "words" in result.stdout
    assert "version" in result.stdout
