"""Tests for module 14. Run:  uv run academy test 14

No network, no API key, no cost, no real server: requests go through Starlette's ``TestClient``
(it calls your ASGI app in-process, like ``supertest`` in Node) and the model is ``FakeAnthropic``.
That is not a shortcut -- it is exactly how you would test the real service in CI.
"""

from __future__ import annotations

import json
import secrets
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import anthropic
import httpx2
import pytest
from anthropic.types import Message, TextBlock, ThinkingBlock, Usage
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from academy.config import MODEL
from academy.fakes import FakeAnthropic, api_error, text_message

KEY = "test-key-1"
AUTH = {"X-API-Key": KEY}
MODULE_DIR = Path(__file__).parent


def make_settings(ex, **overrides: Any):
    return ex.Settings(
        anthropic_api_key="sk-ant-not-a-real-key", service_api_keys=[KEY, "test-key-2"], **overrides
    )


def make_client(ex, script, **settings_overrides: Any) -> tuple[TestClient, FakeAnthropic]:
    fake = FakeAnthropic(script)
    app = ex.create_app(fake, make_settings(ex, **settings_overrides))
    return TestClient(app, raise_server_exceptions=False), fake


def parse_sse(text: str) -> list[tuple[str, Any]]:
    """Server-Sent Events wire text -> [(event name, decoded JSON data), ...]."""
    events = []
    for block in text.strip().split("\n\n"):
        name, data = "message", None
        for line in block.splitlines():
            if line.startswith("event:"):
                name = line.partition(":")[2].strip()
            elif line.startswith("data:"):
                data = json.loads(line.partition(":")[2].strip())
        events.append((name, data))
    return events


# ---------------------------------------------------------------------------- exercise 1 ----
@pytest.mark.parametrize(
    ("status", "http_status", "code"),
    [
        (429, 429, "rate_limited"),
        (500, 503, "upstream_unavailable"),
        (529, 503, "upstream_unavailable"),  # OverloadedError is an InternalServerError
        (401, 502, "upstream_auth_error"),
        (403, 502, "upstream_auth_error"),
        (400, 502, "upstream_rejected_request"),
        (404, 502, "upstream_rejected_request"),
        (422, 502, "upstream_rejected_request"),
    ],
)
def test_status_errors_are_translated(ex, status, http_status, code):
    problem = ex.map_anthropic_error(api_error(status, "whatever"))
    assert (problem.status, problem.code) == (http_status, code)


def test_a_bad_upstream_key_is_never_forwarded_as_401(ex):
    problem = ex.map_anthropic_error(api_error(401, "invalid x-api-key"))
    assert problem.status != 401, "the CALLER's key was fine; OUR upstream key is the broken one"


def test_timeout_is_checked_before_connection_error(ex):
    request = httpx2.Request("POST", "https://api.example.test/v1/messages")
    assert ex.map_anthropic_error(anthropic.APITimeoutError(request=request)).status == 504
    assert ex.map_anthropic_error(anthropic.APIConnectionError(request=request)).status == 502


def test_messages_are_generic_and_never_leak_upstream_text(ex):
    secret = "sk-ant-api03-SECRET-FRAGMENT org=Globex request details"
    for status in (400, 401, 429, 500, 529):
        problem = ex.map_anthropic_error(api_error(status, secret))
        assert "SECRET" not in problem.message and "Globex" not in problem.message, (
            "never copy str(exc) into a response: upstream errors can contain internals"
        )
        assert problem.message and problem.code


def test_non_anthropic_errors_are_reraised(ex):
    with pytest.raises(KeyError):
        ex.map_anthropic_error(KeyError("a bug in OUR code"))


# ---------------------------------------------------------------------------- exercise 2 ----
def guarded_app(ex, keys) -> TestClient:
    app = FastAPI()

    @app.get("/secret")
    def secret(who: str = Depends(ex.require_api_key(keys))) -> dict[str, str]:
        return {"who": who}

    return TestClient(app)


def test_valid_key_passes_and_handler_gets_a_non_secret_fingerprint(ex):
    response = guarded_app(ex, {"k-one", "k-two"}).get("/secret", headers={"X-API-Key": "k-two"})
    assert response.status_code == 200
    who = response.json()["who"]
    assert who and "k-two" not in who, "return a fingerprint, never the key itself"


def test_missing_and_wrong_keys_are_401(ex):
    client = guarded_app(ex, {"k-one"})
    missing = client.get("/secret")
    assert missing.status_code == 401
    assert "www-authenticate" in missing.headers
    assert client.get("/secret", headers={"X-API-Key": "k-on"}).status_code == 401  # a prefix
    assert client.get("/secret", headers={"X-API-Key": "k-one-extra"}).status_code == 401
    assert client.get("/secret", headers={"X-API-Key": ""}).status_code == 401


def test_no_configured_keys_means_everything_is_denied(ex):
    client = guarded_app(ex, set())
    assert client.get("/secret").status_code == 401
    assert client.get("/secret", headers={"X-API-Key": ""}).status_code == 401
    assert client.get("/secret", headers={"X-API-Key": "anything"}).status_code == 401


def test_keys_are_compared_in_constant_time(ex, monkeypatch):
    calls = []
    real = secrets.compare_digest

    def spy(a, b):
        calls.append((a, b))
        return real(a, b)

    monkeypatch.setattr(secrets, "compare_digest", spy)
    guarded_app(ex, {"k-one"}).get("/secret", headers={"X-API-Key": "k-one"})
    assert calls, "use secrets.compare_digest, not ==: == leaks the key through timing"


# ---------------------------------------------------------------------------- exercise 3 ----
GOOD_ENV = {"ANTHROPIC_API_KEY": "sk-ant-fake-secret-123", "SERVICE_API_KEYS": "k1"}


def test_minimal_environment_gets_sensible_defaults(ex):
    settings = ex.load_settings(GOOD_ENV)
    assert settings.model == MODEL
    assert settings.max_tokens == 1024
    assert settings.environment == "dev"
    assert settings.canary_percent == 0
    assert settings.anthropic_api_key.get_secret_value() == "sk-ant-fake-secret-123"


def test_every_variable_is_read(ex):
    settings = ex.load_settings(
        {
            **GOOD_ENV,
            "MODEL": "claude-haiku-5-5",
            "MAX_TOKENS": "512",
            "ENVIRONMENT": "prod",
            "CANARY_PERCENT": "5",
        }
    )
    assert (settings.model, settings.max_tokens) == ("claude-haiku-5-5", 512)
    assert (settings.environment, settings.canary_percent) == ("prod", 5)


def test_service_keys_are_a_trimmed_comma_list(ex):
    settings = ex.load_settings({**GOOD_ENV, "SERVICE_API_KEYS": " k1, k2 ,,k3 "})
    assert [k.get_secret_value() for k in settings.service_api_keys] == ["k1", "k2", "k3"]


def test_secrets_never_appear_in_repr_or_str(ex):
    settings = ex.load_settings(GOOD_ENV)
    assert "sk-ant-fake-secret-123" not in repr(settings)
    assert "sk-ant-fake-secret-123" not in str(settings)


@pytest.mark.parametrize(
    ("env", "variable"),
    [
        ({"SERVICE_API_KEYS": "k1"}, "ANTHROPIC_API_KEY"),
        ({"ANTHROPIC_API_KEY": "sk-ant-x"}, "SERVICE_API_KEYS"),
        ({**GOOD_ENV, "SERVICE_API_KEYS": " , ,"}, "SERVICE_API_KEYS"),
        ({**GOOD_ENV, "CANARY_PERCENT": "150"}, "CANARY_PERCENT"),
        ({**GOOD_ENV, "MAX_TOKENS": "lots"}, "MAX_TOKENS"),
        ({**GOOD_ENV, "ENVIRONMENT": "moon"}, "ENVIRONMENT"),
    ],
)
def test_bad_configuration_names_the_variable(ex, env, variable):
    with pytest.raises(ex.ConfigError) as info:
        ex.load_settings(env)
    assert variable in str(info.value), "name the ENVIRONMENT VARIABLE, so an operator can fix it"


def test_errors_never_echo_secret_values(ex):
    env = {**GOOD_ENV, "CANARY_PERCENT": "999"}
    with pytest.raises(ex.ConfigError) as info:
        ex.load_settings(env)
    assert "sk-ant-fake-secret-123" not in str(info.value)


def test_blank_variables_count_as_unset(ex):
    settings = ex.load_settings({**GOOD_ENV, "MODEL": "  ", "MAX_TOKENS": ""})
    assert settings.model == MODEL and settings.max_tokens == 1024


# ---------------------------------------------------------------------------- exercise 4 ----
def test_answer_question_returns_the_answer_and_usage(ex):
    fake = FakeAnthropic(
        [text_message("Go to Settings > Security.", input_tokens=40, output_tokens=9)]
    )
    result = ex.answer_question(fake, ex.AskRequest(question="Reset password?"), make_settings(ex))
    assert result.answer == "Go to Settings > Security."
    assert (result.input_tokens, result.output_tokens) == (40, 9)
    assert result.truncated is False


def test_answer_question_uses_the_settings_for_the_call(ex):
    fake = FakeAnthropic(["ok"])
    settings = make_settings(ex, model="claude-haiku-5-5", max_tokens=300)
    ex.answer_question(fake, ex.AskRequest(question="hi"), settings)
    call = fake.calls[0]
    assert call["model"] == "claude-haiku-5-5"
    assert call["max_tokens"] == 300
    assert call["messages"] == [{"role": "user", "content": "hi"}]


def test_answer_question_leaves_system_out_unless_given(ex):
    fake = FakeAnthropic(["a", "b"])
    ex.answer_question(fake, ex.AskRequest(question="hi"), make_settings(ex))
    ex.answer_question(fake, ex.AskRequest(question="hi", system="Be brief."), make_settings(ex))
    assert "system" not in fake.calls[0], "do not send system=None; leave the key out"
    assert fake.calls[1]["system"] == "Be brief."


def test_answer_question_reads_only_text_blocks(ex):
    message = Message(
        id="msg_1",
        type="message",
        role="assistant",
        model="claude-opus-5-5",
        content=[
            ThinkingBlock(type="thinking", thinking="hmm", signature="sig"),
            TextBlock(type="text", text="Part one. ", citations=None),
            TextBlock(type="text", text="Part two.", citations=None),
        ],
        stop_reason="end_turn",
        stop_sequence=None,
        usage=Usage(input_tokens=1, output_tokens=1),
    )
    result = ex.answer_question(
        FakeAnthropic([message]), ex.AskRequest(question="q"), make_settings(ex)
    )
    assert result.answer == "Part one. Part two."


def test_answer_question_flags_a_truncated_answer(ex):
    fake = FakeAnthropic([text_message("cut off mid-sen", stop_reason="max_tokens")])
    assert (
        ex.answer_question(fake, ex.AskRequest(question="q"), make_settings(ex)).truncated is True
    )


def test_answer_question_passes_the_request_id_through(ex):
    message = text_message("hi")
    message._request_id = "req_011CTEST"  # the real SDK sets this from the response header
    result = ex.answer_question(
        FakeAnthropic([message]), ex.AskRequest(question="q"), make_settings(ex)
    )
    assert result.request_id == "req_011CTEST"
    plain = ex.answer_question(FakeAnthropic(["x"]), ex.AskRequest(question="q"), make_settings(ex))
    assert plain.request_id is None


def test_answer_question_does_not_retry_or_swallow_errors(ex):
    fake = FakeAnthropic([api_error(529), "would only be reached by a retry loop"])
    with pytest.raises(anthropic.APIStatusError):
        ex.answer_question(fake, ex.AskRequest(question="q"), make_settings(ex))
    assert len(fake.calls) == 1, "the SDK already retries; do not add a second retry loop"


# ---------------------------------------------------------------------------- exercise 5 ----
class _BrokenStream:
    """A stream that delivers some text and then fails, like a dropped connection."""

    def __init__(self, pieces: list[str], error: BaseException) -> None:
        self.pieces, self.error = pieces, error

    def __enter__(self) -> _BrokenStream:
        return self

    def __exit__(self, *exc: object) -> bool:
        return False

    @property
    def text_stream(self):
        yield from self.pieces
        raise self.error

    def get_final_message(self):
        raise AssertionError("a broken stream has no final message")


def broken_client(pieces: list[str], error: BaseException) -> SimpleNamespace:
    return SimpleNamespace(
        messages=SimpleNamespace(stream=lambda **_: _BrokenStream(pieces, error))
    )


def test_stream_events_yields_deltas_then_done(ex):
    fake = FakeAnthropic(
        [text_message("The capital of France is Paris.", input_tokens=11, output_tokens=7)]
    )
    events = list(ex.stream_events(fake, ex.AskRequest(question="Capital?"), make_settings(ex)))
    names = [e["event"] for e in events]
    assert names[:-1] == ["delta"] * (len(names) - 1) and names[-1] == "done"
    assert len(names) > 2, "yield one delta per piece, not one big delta"
    assert "".join(e["data"]["text"] for e in events[:-1]) == "The capital of France is Paris."
    done = events[-1]["data"]
    assert done["stop_reason"] == "end_turn"
    assert (done["input_tokens"], done["output_tokens"]) == (11, 7)
    assert "request_id" in done


def test_stream_events_sends_system_only_when_given(ex):
    fake = FakeAnthropic(["a", "b"])
    list(ex.stream_events(fake, ex.AskRequest(question="q"), make_settings(ex)))
    list(ex.stream_events(fake, ex.AskRequest(question="q", system="Be brief."), make_settings(ex)))
    assert "system" not in fake.calls[0]
    assert fake.calls[1]["system"] == "Be brief."


def test_stream_events_turns_an_upfront_failure_into_one_error_event(ex):
    fake = FakeAnthropic([api_error(529, "Overloaded: secret upstream detail")])
    events = list(ex.stream_events(fake, ex.AskRequest(question="q"), make_settings(ex)))
    assert [e["event"] for e in events] == ["error"]
    data = events[0]["data"]
    assert (data["status"], data["code"]) == (503, "upstream_unavailable")
    assert "secret" not in json.dumps(data)


def test_stream_events_reports_a_mid_stream_failure_inside_the_stream(ex):
    client = broken_client(["Hel", "lo "], api_error(429, "slow down"))
    events = list(ex.stream_events(client, ex.AskRequest(question="q"), make_settings(ex)))
    assert [e["event"] for e in events] == ["delta", "delta", "error"], (
        "after an error there is no `done`: the answer is incomplete and the client must know"
    )
    assert events[-1]["data"]["code"] == "rate_limited"


def test_stream_events_does_not_hide_our_own_bugs(ex):
    client = broken_client(["Hel"], KeyError("a bug in OUR code"))
    with pytest.raises(KeyError):
        list(ex.stream_events(client, ex.AskRequest(question="q"), make_settings(ex)))


# ---------------------------------------------------------------------------- exercise 6 ----
def test_healthz_is_open_and_never_calls_the_model(ex):
    client, fake = make_client(ex, [])
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "environment": "dev"}
    assert fake.calls == [], (
        "a health check must not call Claude: an outage would restart every pod"
    )


def test_ask_requires_the_api_key_and_checks_it_before_calling_claude(ex):
    client, fake = make_client(ex, ["should never be used"])
    body = {"question": "hi"}
    assert client.post("/ask", json=body).status_code == 401
    assert client.post("/ask", json=body, headers={"X-API-Key": "wrong"}).status_code == 401
    assert fake.calls == [], "authenticate BEFORE spending money"


def test_unauthenticated_callers_do_not_learn_about_validation_errors(ex):
    client, _ = make_client(ex, [])
    assert client.post("/ask", json={"question": ""}).status_code == 401


def test_ask_returns_the_answer_as_json(ex):
    client, fake = make_client(
        ex, [text_message("Use Settings > Security.", input_tokens=30, output_tokens=8)]
    )
    response = client.post("/ask", json={"question": "Reset my password?"}, headers=AUTH)
    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "Use Settings > Security."
    assert (body["input_tokens"], body["output_tokens"]) == (30, 8)
    assert body["truncated"] is False
    assert fake.calls[0]["messages"] == [{"role": "user", "content": "Reset my password?"}]


def test_ask_validates_the_body(ex):
    client, fake = make_client(ex, ["unused"])
    for bad in ({"question": ""}, {"question": "x" * 4001}, {}, {"question": 5}):
        assert client.post("/ask", json=bad, headers=AUTH).status_code == 422
    assert fake.calls == []


def test_upstream_failures_become_the_right_http_answers(ex):
    script = [api_error(429, "x"), api_error(529, "x"), api_error(401, "sk-ant-LEAK x")]
    client, _ = make_client(ex, script)
    body = {"question": "hi"}
    rate = client.post("/ask", json=body, headers=AUTH)
    overloaded = client.post("/ask", json=body, headers=AUTH)
    unauthorized = client.post("/ask", json=body, headers=AUTH)
    assert (rate.status_code, rate.json()["error"]["code"]) == (429, "rate_limited")
    assert (overloaded.status_code, overloaded.json()["error"]["code"]) == (
        503,
        "upstream_unavailable",
    )
    assert (unauthorized.status_code, unauthorized.json()["error"]["code"]) == (
        502,
        "upstream_auth_error",
    )
    assert "LEAK" not in unauthorized.text


def test_error_bodies_carry_the_request_id(ex):
    client, _ = make_client(ex, [api_error(529)])
    response = client.post(
        "/ask", json={"question": "hi"}, headers={**AUTH, "X-Request-ID": "trace-abc-123"}
    )
    assert response.headers["x-request-id"] == "trace-abc-123"
    assert response.json()["error"]["request_id"] == "trace-abc-123"


def test_every_response_gets_a_request_id(ex):
    client, _ = make_client(ex, [])
    generated = client.get("/healthz").headers["x-request-id"]
    assert len(generated) >= 16
    assert client.get("/healthz").headers["x-request-id"] != generated, "one fresh id per request"
    assert client.post("/ask", json={"question": "x"}).headers["x-request-id"], "even on a 401"


def test_unsafe_inbound_request_ids_are_replaced(ex):
    client, _ = make_client(ex, [])
    for unsafe in ("x" * 200, "has spaces", "semi;colon"):
        echoed = client.get("/healthz", headers={"X-Request-ID": unsafe}).headers["x-request-id"]
        assert echoed != unsafe, "ids end up in logs: only accept boring ones"


def test_the_client_comes_from_the_dependency_so_tests_can_swap_it(ex):
    client, original = make_client(ex, ["from the original client"])
    replacement = FakeAnthropic(["from the override"])
    client.app.dependency_overrides[ex.get_client] = lambda: replacement  # type: ignore[attr-defined]
    response = client.post("/ask", json={"question": "hi"}, headers=AUTH)
    assert response.json()["answer"] == "from the override", (
        "route through Depends(get_client), not a closure over the argument"
    )
    assert original.calls == []


def test_stream_endpoint_emits_server_sent_events(ex):
    client, fake = make_client(
        ex, [text_message("Hello from Acme support.", input_tokens=12, output_tokens=6)]
    )
    response = client.post("/ask/stream", json={"question": "hi"}, headers=AUTH)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = parse_sse(response.text)
    assert events[-1][0] == "done" and events[-1][1]["output_tokens"] == 6
    assert (
        "".join(data["text"] for name, data in events if name == "delta")
        == "Hello from Acme support."
    )
    assert fake.calls[0]["messages"][0]["content"] == "hi"


def test_stream_endpoint_requires_the_api_key(ex):
    client, fake = make_client(ex, ["unused"])
    assert client.post("/ask/stream", json={"question": "hi"}).status_code == 401
    assert fake.calls == []


def test_a_streaming_failure_is_an_error_event_not_a_changed_status(ex):
    client, _ = make_client(ex, [api_error(529)])
    response = client.post("/ask/stream", json={"question": "hi"}, headers=AUTH)
    assert response.status_code == 200, "the status line is sent before the model answers"
    events = parse_sse(response.text)
    assert [name for name, _ in events] == ["error"]
    assert events[0][1]["code"] == "upstream_unavailable"


def test_docs_are_hidden_in_prod_only(ex):
    dev, _ = make_client(ex, [])
    assert dev.get("/docs").status_code == 200
    assert "/ask" in dev.get("/openapi.json").json()["paths"]
    prod, _ = make_client(ex, [], environment="prod")
    assert prod.get("/docs").status_code == 404
    assert prod.get("/openapi.json").status_code == 404


def test_settings_default_to_the_environment_and_fail_at_boot(ex, monkeypatch):
    for name in ("MODEL", "MAX_TOKENS", "ENVIRONMENT", "CANARY_PERCENT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-from-env")
    monkeypatch.setenv("SERVICE_API_KEYS", "env-key")
    client = TestClient(ex.create_app(FakeAnthropic(["ok"])))
    assert (
        client.post("/ask", json={"question": "hi"}, headers={"X-API-Key": "env-key"}).status_code
        == 200
    )
    monkeypatch.delenv("SERVICE_API_KEYS")
    with pytest.raises(ex.ConfigError):
        ex.create_app(FakeAnthropic([]))


# ---------------------------------------------------------------------------- exercise 7 ----
CLEAN = """\
FROM python:3.12-slim
RUN groupadd --system app && useradd --system --gid app app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
COPY src ./src
USER app
HEALTHCHECK CMD python -c "print(1)"
CMD ["uvicorn", "app:app"]
"""


def test_a_good_dockerfile_has_no_findings(ex):
    assert ex.lint_dockerfile(CLEAN) == []


def test_the_modules_own_dockerfile_lints_clean(ex):
    text = (MODULE_DIR / "deploy" / "Dockerfile").read_text()
    assert ex.lint_dockerfile(text) == [], "the Dockerfile we ship must pass the linter we wrote"


@pytest.mark.parametrize("image", ["python", "python:latest", "ghcr.io/acme/base", "ubuntu:latest"])
def test_unpinned_base_images(ex, image):
    text = CLEAN.replace("python:3.12-slim", image)
    assert "unpinned-base-image" in ex.lint_dockerfile(text)


@pytest.mark.parametrize(
    "image", ["python:3.12-slim", "registry.example.com:5000/base:1.2", "python@sha256:" + "a" * 64]
)
def test_pinned_base_images_are_fine(ex, image):
    assert "unpinned-base-image" not in ex.lint_dockerfile(CLEAN.replace("python:3.12-slim", image))


def test_scratch_and_earlier_stages_are_not_unpinned(ex):
    text = "FROM python:3.12-slim AS build\nFROM build AS final\nFROM scratch\nUSER app\nHEALTHCHECK NONE\n"
    assert "unpinned-base-image" not in ex.lint_dockerfile(text)


def test_runs_as_root_when_there_is_no_user_or_user_is_root(ex):
    assert "runs-as-root" in ex.lint_dockerfile(CLEAN.replace("USER app\n", ""))
    assert "runs-as-root" in ex.lint_dockerfile(CLEAN.replace("USER app", "USER root"))
    assert "runs-as-root" in ex.lint_dockerfile(CLEAN.replace("USER app", "USER 0"))


def test_only_the_final_stage_decides_who_runs_as_root(ex):
    builder_root = (
        "FROM python:3.12 AS b\nUSER root\nFROM python:3.12\nUSER app\nHEALTHCHECK CMD true\n"
    )
    assert "runs-as-root" not in ex.lint_dockerfile(builder_root)
    final_root = "FROM python:3.12 AS b\nUSER app\nFROM python:3.12\nHEALTHCHECK CMD true\n"
    assert "runs-as-root" in ex.lint_dockerfile(final_root)


def test_missing_healthcheck(ex):
    without = CLEAN.replace('HEALTHCHECK CMD python -c "print(1)"\n', "")
    assert "no-healthcheck" in ex.lint_dockerfile(without)
    assert "no-healthcheck" in ex.lint_dockerfile(without + "HEALTHCHECK NONE\n")


@pytest.mark.parametrize(
    "line",
    [
        "ENV ANTHROPIC_API_KEY=sk-ant-not-real",
        "ENV API_TOKEN abc123",
        "ENV DB_PASSWORD=hunter2 DEBUG=0",
        "ARG GITHUB_TOKEN",
        "ARG pip_secret=zzz",
    ],
)
def test_secrets_baked_into_the_image(ex, line):
    assert "secret-in-image" in ex.lint_dockerfile(CLEAN.replace("USER app", f"{line}\nUSER app"))


@pytest.mark.parametrize(
    "line", ["ENV PYTHONUNBUFFERED=1", "ENV ANTHROPIC_API_KEY=", "ARG BUILD_DATE"]
)
def test_ordinary_environment_variables_are_fine(ex, line):
    assert "secret-in-image" not in ex.lint_dockerfile(
        CLEAN.replace("USER app", f"{line}\nUSER app")
    )


def test_copying_everything_before_installing_dependencies(ex):
    bad = CLEAN.replace(
        "COPY pyproject.toml uv.lock ./\nRUN uv sync --frozen\nCOPY src ./src\n",
        "COPY . .\nRUN uv sync --frozen\n",
    )
    assert "copy-all-before-deps" in ex.lint_dockerfile(bad)


def test_copy_all_after_the_dependency_layer_is_fine(ex):
    good = CLEAN.replace("COPY src ./src\n", "COPY . .\nRUN uv sync --frozen\n")
    assert "copy-all-before-deps" not in ex.lint_dockerfile(good)


def test_continuation_lines_comments_and_ordering(ex):
    text = "# a comment\nFROM python\nENV A=1 \\\n    ANTHROPIC_API_KEY=sk-ant-x\n"
    assert ex.lint_dockerfile(text) == sorted(
        ["unpinned-base-image", "runs-as-root", "no-healthcheck", "secret-in-image"]
    )


# ---------------------------------------------------------------------------- exercise 8 ----
USERS = [f"user-{i}" for i in range(2000)]


def test_in_canary_is_stable(ex):
    assert ex.in_canary("user-42", 30) == ex.in_canary("user-42", 30)
    assert [ex.in_canary(u, 10) for u in USERS[:50]] == [ex.in_canary(u, 10) for u in USERS[:50]]


def test_in_canary_zero_and_hundred(ex):
    assert not any(ex.in_canary(u, 0) for u in USERS)
    assert all(ex.in_canary(u, 100) for u in USERS)


def test_in_canary_is_roughly_uniform(ex):
    assert 150 <= sum(ex.in_canary(u, 10) for u in USERS) <= 250
    assert 900 <= sum(ex.in_canary(u, 50) for u in USERS) <= 1100


def test_raising_the_percentage_never_removes_a_user(ex):
    five = {u for u in USERS if ex.in_canary(u, 5)}
    twenty_five = {u for u in USERS if ex.in_canary(u, 25)}
    assert five and five < twenty_five, "a user who has the canary at 5% must keep it at 25%"


def test_salt_gives_each_experiment_its_own_cohort(ex):
    a = {u for u in USERS if ex.in_canary(u, 10, salt="new-prompt")}
    b = {u for u in USERS if ex.in_canary(u, 10, salt="new-model")}
    assert a != b and len(a & b) < len(a) / 2


@pytest.mark.parametrize("percent", [-1, 101])
def test_in_canary_rejects_bad_percentages(ex, percent):
    with pytest.raises(ValueError):
        ex.in_canary("u", percent)


def test_verdict_holds_until_there_is_enough_traffic(ex):
    canary = ex.StageStats(requests=50, errors=50)  # 100% errors... but only 50 requests
    assert ex.canary_verdict(canary, ex.StageStats(10_000, 10)) == "hold"


def test_verdict_promotes_a_healthy_canary(ex):
    baseline = ex.StageStats(requests=10_000, errors=100)  # 1.0%
    assert ex.canary_verdict(ex.StageStats(500, 6), baseline) == "promote"  # 1.2%
    assert ex.canary_verdict(ex.StageStats(500, 0), baseline) == "promote"  # better is fine


def test_verdict_rolls_back_a_clearly_worse_canary(ex):
    baseline = ex.StageStats(requests=10_000, errors=100)  # 1.0%
    assert ex.canary_verdict(ex.StageStats(500, 25), baseline) == "rollback"  # 5%


def test_a_perfect_baseline_does_not_make_one_error_a_disaster(ex):
    baseline = ex.StageStats(requests=10_000, errors=0)
    assert ex.canary_verdict(ex.StageStats(300, 1), baseline) == "promote"
    assert ex.canary_verdict(ex.StageStats(300, 30), baseline) == "rollback"


def test_verdict_thresholds_are_tunable(ex):
    baseline = ex.StageStats(requests=10_000, errors=100)  # 1.0%
    canary = ex.StageStats(500, 15)  # 3.0%
    assert ex.canary_verdict(canary, baseline) == "rollback"  # default ratio 2.0 -> allowed 2%
    assert ex.canary_verdict(canary, baseline, max_error_ratio=4.0) == "promote"
    assert ex.canary_verdict(ex.StageStats(100, 0), baseline, min_requests=100) == "promote"
