"""Module 14 -- YOUR exercises. Implement each stub, then run:

    uv run academy test 14        # stops at the first failure, with a readable message

Work top to bottom: later exercises reuse earlier ones (``create_app`` ties 1-5 together).
Stuck? Re-read the matching README section, then the hint under the function, and only then peek
at solutions.py.

The through-line: **the service never constructs its own Claude client.** ``create_app(client)``
receives one (a real ``anthropic.Anthropic`` in production, ``FakeAnthropic`` in tests) and every
route reaches it through a FastAPI dependency. That one habit is what makes the whole service
testable without a network, a key, or a bill.

Everything above exercise 1 (models, ``Settings``, ``StageStats``, ``get_client``,
``parse_dockerfile``) is GIVEN -- read it, don't rewrite it.
"""

from __future__ import annotations

import hashlib  # noqa: F401  (exercises 2 and 8)
import os  # noqa: F401  (exercise 6: os.environ)
import re  # noqa: F401  (exercises 6 and 7)
import secrets  # noqa: F401  (exercise 2: compare_digest)
import shlex  # noqa: F401  (exercise 7, optional)
import uuid  # noqa: F401  (exercise 6: request ids)
from collections.abc import Callable, Collection, Iterator, Mapping
from dataclasses import dataclass
from typing import Annotated, Any, Literal  # noqa: F401

import anthropic  # noqa: F401  (exercises 1 and 5: the typed errors)
from fastapi import Depends, FastAPI, HTTPException, Request, Security  # noqa: F401
from fastapi.responses import JSONResponse, Response  # noqa: F401
from fastapi.security import APIKeyHeader  # noqa: F401
from fastapi.sse import EventSourceResponse, ServerSentEvent  # noqa: F401
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError  # noqa: F401

from academy.config import MODEL


# ============================================================ given: models & constants ====
class AskRequest(BaseModel):
    """What a caller sends to POST /ask and POST /ask/stream (the zod schema of this service)."""

    question: str = Field(min_length=1, max_length=4000)
    system: str | None = Field(default=None, max_length=2000)


class AskResponse(BaseModel):
    """What POST /ask returns."""

    answer: str
    model: str
    input_tokens: int
    output_tokens: int
    truncated: bool = False  # True when the answer hit max_tokens and was cut off
    request_id: str | None = None  # Anthropic's request id, for support tickets


@dataclass(frozen=True)
class ApiProblem:
    """An HTTP-shaped description of what went wrong (status + stable code + safe message)."""

    status: int
    code: str
    message: str


class ConfigError(ValueError):
    """The environment does not describe a valid service. Raised at BOOT, never per request."""


class Settings(BaseModel):
    """Everything the service reads from its environment (12-factor: config lives in env vars)."""

    model_config = ConfigDict(frozen=True)

    anthropic_api_key: SecretStr  # SecretStr: repr()/str() print '**********', never the key
    service_api_keys: list[SecretStr] = Field(min_length=1)  # keys our CALLERS must present
    model: str = MODEL
    max_tokens: int = Field(default=1024, ge=1, le=8192)
    environment: Literal["dev", "staging", "prod"] = "dev"
    canary_percent: int = Field(default=0, ge=0, le=100)


@dataclass(frozen=True)
class StageStats:
    """Traffic counters for one version during a rollout."""

    requests: int
    errors: int

    @property
    def error_rate(self) -> float:
        return self.errors / self.requests if self.requests else 0.0


def get_client(request: Request) -> Any:
    """Dependency: the Claude client this app was built with. Tests override THIS function."""
    return request.app.state.client


def get_settings(request: Request) -> Settings:
    """Dependency: the validated settings this app was built with."""
    return request.app.state.settings


def parse_dockerfile(text: str) -> list[tuple[str, str]]:
    """Dockerfile text -> [(INSTRUCTION, arguments)]. Joins ``\\`` continuations, drops comments."""
    logical: list[str] = []
    buffer = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not buffer and (not line or line.startswith("#")):
            continue
        if buffer and line.startswith("#"):
            continue
        if line.endswith("\\"):
            buffer += line[:-1].rstrip() + " "
            continue
        logical.append((buffer + line).strip())
        buffer = ""
    if buffer:
        logical.append(buffer.strip())
    out: list[tuple[str, str]] = []
    for entry in logical:
        head, _, rest = entry.partition(" ")
        out.append((head.upper(), rest.strip()))
    return out


# --------------------------------------------------------------------------- exercise 1 ----
def map_anthropic_error(exc: BaseException) -> ApiProblem:
    """Translate an Anthropic SDK failure into the HTTP answer YOUR caller should see.

    Think from the CALLER'S side: what did *they* do wrong (nothing, usually) and what should
    their code do next? Required mapping (status, code):

        RateLimitError                         -> 429  "rate_limited"
        APITimeoutError                        -> 504  "upstream_timeout"
        APIConnectionError (any other)         -> 502  "upstream_unreachable"
        InternalServerError (500..., 529)      -> 503  "upstream_unavailable"
        AuthenticationError / PermissionDenied -> 502  "upstream_auth_error"
        any other APIStatusError (400/404/...) -> 502  "upstream_rejected_request"
        any other anthropic.APIError           -> 502  "upstream_error"
        anything that is not an anthropic error -> re-raise it (a bug in OUR code stays loud)

    Why 502 and not 401 for bad upstream credentials? Because the caller's own key was fine. If
    you forward a 401, they will rotate a perfectly good key while YOUR key is the broken one.

    ``message`` must be a short, generic, human sentence. NEVER copy ``str(exc)`` into it: upstream
    error text can contain request details, org names, even key fragments.

    Order matters (README section 6): APITimeoutError is a kind of APIConnectionError, and
    OverloadedError (529) is a kind of InternalServerError.
    """
    raise NotImplementedError("exercise 1: map_anthropic_error")


# --------------------------------------------------------------------------- exercise 2 ----
def require_api_key(valid_keys: Collection[str]) -> Callable[..., str]:
    """Build a FastAPI dependency that demands a valid ``X-API-Key`` header.

    Usage (this is how ``create_app`` will wire it, and how the tests use it)::

        @app.get("/secret", dependencies=[Depends(require_api_key({"k1", "k2"}))])

    Contract:
      * header present and equal to one of ``valid_keys``  -> the dependency returns a short
        non-secret fingerprint of the matched key (e.g. the first 8 hex chars of its sha256),
        so handlers can log WHO called without ever logging the key.
      * header missing, empty, or wrong -> ``HTTPException(401)`` with a
        ``WWW-Authenticate`` header. (403 is for "we know who you are, and you may not".)
      * ``valid_keys`` empty -> EVERYTHING is denied. A misconfigured service must fail closed.
      * compare with ``secrets.compare_digest`` on BYTES (``str.encode()``), not ``==``:
        ``==`` returns faster the sooner two strings differ, which leaks the key bit by bit.

    Hint: ``def dependency(api_key: str | None = Security(APIKeyHeader(name="X-API-Key",
    auto_error=False))) -> str`` -- this also makes /docs show an "Authorize" button. Use the
    default-value style, not ``Annotated[...]``, if your annotation mentions a local variable
    (this file has ``from __future__ import annotations``).
    """
    raise NotImplementedError("exercise 2: require_api_key")


# --------------------------------------------------------------------------- exercise 3 ----
_ENV_TO_FIELD = {
    "ANTHROPIC_API_KEY": "anthropic_api_key",
    "SERVICE_API_KEYS": "service_api_keys",
    "MODEL": "model",
    "MAX_TOKENS": "max_tokens",
    "ENVIRONMENT": "environment",
    "CANARY_PERCENT": "canary_percent",
}


def load_settings(env: Mapping[str, str]) -> Settings:
    """Read the service's configuration from ``env`` (pass ``os.environ``; tests pass a dict).

    ``_ENV_TO_FIELD`` (given above) maps each environment variable to its ``Settings`` field.

      * An unset OR blank variable means "not provided": the field's default applies, or, for a
        required field, validation fails.
      * ``SERVICE_API_KEYS`` is a comma-separated list: ``"k1, k2,,k3"`` -> three keys. Strip
        whitespace and drop empty items.
      * On invalid input raise ``ConfigError`` whose message names the ENVIRONMENT VARIABLES
        at fault (``ANTHROPIC_API_KEY``, ``CANARY_PERCENT``...), not Python field names.
      * The error message must NEVER contain a secret VALUE. pydantic's ValidationError text
        echoes rejected inputs by default -- build your own message from
        ``exc.errors(include_input=False)`` and raise ``... from None``.

    Why fail at boot? A container that starts "healthy" and then 500s on the first request is
    far worse than one that refuses to start with a clear message.
    """
    raise NotImplementedError("exercise 3: load_settings")


# --------------------------------------------------------------------------- exercise 4 ----
def answer_question(client: Any, request: AskRequest, settings: Settings) -> AskResponse:
    """The whole /ask feature as a plain function: no FastAPI in sight, so it is easy to test.

    One ``client.messages.create(...)`` call with:
      * ``model`` and ``max_tokens`` from ``settings``
      * ``messages=[{"role": "user", "content": request.question}]``
      * ``system=request.system`` ONLY when it is not None (leave the key out otherwise)

    Build the ``AskResponse``:
      * ``answer``: join the text of every ``text`` block (never ``content[0].text``)
      * ``model``: ``message.model``; ``input_tokens`` / ``output_tokens``: from ``message.usage``
      * ``truncated``: ``stop_reason == "max_tokens"``
      * ``request_id``: ``getattr(message, "_request_id", None)`` -- the real SDK fills it from
        the ``request-id`` response header; FakeAnthropic messages do not have it

    Do NOT write a retry loop and do NOT catch errors here: the SDK already retried, and the
    app-level exception handler (exercise 6) turns what is left into an HTTP answer.
    """
    raise NotImplementedError("exercise 4: answer_question")


# --------------------------------------------------------------------------- exercise 5 ----
def stream_events(client: Any, request: AskRequest, settings: Settings) -> Iterator[dict[str, Any]]:
    """Stream a reply as ``{"event": ..., "data": {...}}`` dicts. A plain generator (``yield``).

    Open ``client.messages.stream(model=..., max_tokens=..., messages=[...])`` (add ``system=``
    only if given) as a context manager, then:

      1. for every piece in ``stream.text_stream``: yield
            {"event": "delta", "data": {"text": piece}}
      2. when the stream ends cleanly, read ``stream.get_final_message()`` and yield ONE
            {"event": "done", "data": {"stop_reason": ..., "input_tokens": ...,
                                       "output_tokens": ..., "request_id": ...}}
      3. if ``anthropic.APIError`` is raised (at any point), yield ONE
            {"event": "error", "data": {"status": ..., "code": ..., "message": ...}}
         built with ``map_anthropic_error``, then stop. Yield no ``done`` after an ``error``.

    Why step 3 exists: once the first byte of a streaming response has been sent, the HTTP status
    (200) is already on the wire and cannot be changed. The only honest way to report a failure
    is INSIDE the stream. A generator that just raises gives the client a silently truncated
    answer with a 200 -- the worst of both worlds.
    """
    raise NotImplementedError("exercise 5: stream_events")


# --------------------------------------------------------------------------- exercise 6 ----
def create_app(client: Any, settings: Settings | None = None) -> FastAPI:
    """The app factory: build a fresh FastAPI app around the client (and settings) you hand in.

    Wiring (store things on ``app.state``; reach them through the GIVEN ``get_client`` /
    ``get_settings`` dependencies, never through a closure -- that is what lets tests swap the
    client with ``app.dependency_overrides[get_client] = ...``):

      * ``settings`` is None -> ``load_settings(os.environ)`` (so a bad environment fails at BOOT)
      * ``app.state.client = client``; ``app.state.settings = settings``
      * ``GET /healthz``  -> 200 ``{"status": "ok", "environment": settings.environment}``.
        No authentication. It must NOT call Claude.
      * ``POST /ask``  (body: ``AskRequest``; ``response_model=AskResponse``) -> ``answer_question``
      * ``POST /ask/stream`` (``response_class=EventSourceResponse``) -> a generator that turns each
        ``stream_events`` dict into ``ServerSentEvent(event=..., data=...)``
      * the two ask routes require ``require_api_key([...the plain-text service keys...])``
        (use ``dependencies=[Depends(auth)]``). Authentication runs BEFORE the model is called
        and before body validation errors are reported.
      * an exception handler for ``anthropic.APIError`` returning
        ``JSONResponse(status, {"error": {"code", "message", "request_id"}})`` built with
        ``map_anthropic_error``
      * a middleware that gives EVERY response an ``X-Request-ID`` header: reuse the inbound
        header when it matches ``^[A-Za-z0-9._-]{1,64}$``, else ``uuid.uuid4().hex``. Keep it in
        ``request.state.request_id`` so the error handler can put it in the body.
      * in ``environment == "prod"``: ``docs_url=None, redoc_url=None, openapi_url=None``

    Use plain ``def`` route functions (FastAPI runs them in a threadpool), because the SDK client
    here is the synchronous one. Blocking calls inside ``async def`` would freeze the event loop.
    """
    raise NotImplementedError("exercise 6: create_app")


# --------------------------------------------------------------------------- exercise 7 ----
def lint_dockerfile(text: str) -> list[str]:
    """Review a Dockerfile like a platform team would. Return sorted, de-duplicated finding codes.

    Use the GIVEN ``parse_dockerfile(text)`` -> ``[(INSTRUCTION, args), ...]``. Codes:

      "unpinned-base-image"  a ``FROM`` image with no tag, or tagged ``latest``
                             (ignore ``FROM scratch``, a ``FROM <earlier-stage-name>``, an image
                             pinned by ``@sha256:`` digest, and ``FROM $VARIABLE``)
      "runs-as-root"         the FINAL stage (everything after the last ``FROM``) has no ``USER``
                             instruction, or its last one is root / 0 / root:root
      "no-healthcheck"       no ``HEALTHCHECK`` instruction (``HEALTHCHECK NONE`` does not count)
      "secret-in-image"      an ``ENV`` with a non-empty value, or any ``ARG``, whose NAME contains
                             KEY, TOKEN, SECRET or PASSWORD (case-insensitive). Secrets baked into
                             an image are readable by anyone who can pull it (``docker history``).
      "copy-all-before-deps" in the final stage, the FIRST dependency-install ``RUN`` (``uv sync``,
                             ``pip install``, ``poetry install``...) comes AFTER a ``COPY . .``:
                             every code edit then busts the dependency cache layer.

    An empty list means "nothing to flag". The module's own ``deploy/Dockerfile`` must lint clean.

    Hint: ``ENV A=1 B=2`` and the legacy ``ENV A 1`` are both valid; ``shlex.split`` helps.
    """
    raise NotImplementedError("exercise 7: lint_dockerfile")


# --------------------------------------------------------------------------- exercise 8 ----
def in_canary(user_id: str, percent: int, salt: str = "") -> bool:
    """Is ``user_id`` inside the first ``percent`` % of a STABLE bucketing? (``percent``: 0..100)

    Rollouts must be sticky: the same user must see the same version on every request, or they
    get a different answer on each refresh and you cannot tell what the canary did. So never
    ``random() < 0.05``. Hash instead:

        bucket = int(sha256(f"{salt}:{user_id}").hexdigest()[:8], 16) % 100      # 0..99
        in canary  <=>  bucket < percent

    Properties the tests check: same input -> same answer; 0 -> nobody; 100 -> everybody;
    raising the percentage never REMOVES a user (5% is a subset of 25%); a different ``salt``
    gives a different cohort (so two experiments do not always hit the same unlucky users).
    Raise ``ValueError`` when ``percent`` is outside 0..100.
    """
    raise NotImplementedError("exercise 8: in_canary")


def canary_verdict(
    canary: StageStats,
    baseline: StageStats,
    *,
    min_requests: int = 200,
    max_error_ratio: float = 2.0,
    min_margin: float = 0.01,
) -> Literal["hold", "promote", "rollback"]:
    """Decide what to do with a canary, from error rates alone. Deterministic, no clocks.

      * ``canary.requests < min_requests``  -> "hold"   (not enough evidence yet)
      * otherwise compute the error rate the canary is ALLOWED to have:
            allowed = max(baseline.error_rate * max_error_ratio,
                          baseline.error_rate + min_margin)
        (the ``min_margin`` floor stops a 0%-error baseline from making ONE canary error look
        like a disaster)
      * ``canary.error_rate > allowed`` -> "rollback"; else -> "promote"

    ``StageStats.error_rate`` is given. Real pipelines also compare latency and cost per request;
    the shape of the decision is the same.
    """
    raise NotImplementedError("exercise 8: canary_verdict")
