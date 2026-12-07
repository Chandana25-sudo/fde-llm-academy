"""Module 14 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare.

The through-line: **the service never constructs its own Claude client.** ``create_app(client)``
receives one (a real ``anthropic.Anthropic`` in production, ``FakeAnthropic`` in tests) and every
route reaches it through a FastAPI dependency. That one habit is what makes the whole service
testable without a network, a key, or a bill.
"""

from __future__ import annotations

import hashlib
import os
import re
import secrets
import shlex
import uuid
from collections.abc import Awaitable, Callable, Collection, Iterator, Mapping
from dataclasses import dataclass
from typing import Annotated, Any, Literal

import anthropic
from fastapi import Depends, FastAPI, HTTPException, Request, Security
from fastapi.responses import JSONResponse, Response
from fastapi.security import APIKeyHeader
from fastapi.sse import EventSourceResponse, ServerSentEvent
from pydantic import BaseModel, ConfigDict, Field, SecretStr, ValidationError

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
    """Translate an Anthropic SDK failure into the HTTP answer YOUR caller should see."""
    # Subclass before parent: APITimeoutError IS-A APIConnectionError; OverloadedError (529)
    # IS-A InternalServerError; RateLimitError/AuthenticationError/... ARE APIStatusErrors.
    if isinstance(exc, anthropic.RateLimitError):
        return ApiProblem(429, "rate_limited", "The AI service is busy. Please retry shortly.")
    if isinstance(exc, anthropic.APITimeoutError):
        return ApiProblem(504, "upstream_timeout", "The AI service took too long to answer.")
    if isinstance(exc, anthropic.APIConnectionError):
        return ApiProblem(502, "upstream_unreachable", "Could not reach the AI service.")
    if isinstance(exc, anthropic.InternalServerError):
        return ApiProblem(503, "upstream_unavailable", "The AI service is temporarily unavailable.")
    if isinstance(exc, anthropic.AuthenticationError | anthropic.PermissionDeniedError):
        # OUR credentials are wrong. The caller did nothing wrong, so a 401/403 would mislead
        # them into rotating a perfectly good key. 502 + an alert for the operators.
        return ApiProblem(
            502, "upstream_auth_error", "The service is misconfigured. Please contact support."
        )
    if isinstance(exc, anthropic.APIStatusError):  # 400 / 404 / 409 / 422 ... : we sent junk
        return ApiProblem(502, "upstream_rejected_request", "The AI service rejected the request.")
    if isinstance(exc, anthropic.APIError):  # e.g. an unparseable response body
        return ApiProblem(502, "upstream_error", "The AI service returned an unusable response.")
    raise exc  # not an Anthropic problem: a bug in OUR code must stay loud


# --------------------------------------------------------------------------- exercise 2 ----
def require_api_key(valid_keys: Collection[str]) -> Callable[..., str]:
    """Build a FastAPI dependency that demands a valid ``X-API-Key`` header."""
    keys = [k.encode() for k in valid_keys if k]  # an empty string is never a valid key
    scheme = APIKeyHeader(name="X-API-Key", auto_error=False)  # also shows up in /docs

    # NB: the default-value style (not Annotated[...]) because `scheme` is a local variable and
    # this file uses `from __future__ import annotations`: FastAPI could not resolve it by name.
    def dependency(api_key: str | None = Security(scheme)) -> str:
        if api_key:
            candidate = api_key.encode()
            # compare_digest takes the same time wherever the strings differ, so an attacker
            # cannot learn a key one character at a time. Check ALL keys: no early exit.
            matched = [k for k in keys if secrets.compare_digest(candidate, k)]
            if matched:
                # A short fingerprint is safe to log; the key itself never is.
                return hashlib.sha256(matched[0]).hexdigest()[:8]
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid API key.",
            headers={"WWW-Authenticate": "ApiKey"},
        )

    return dependency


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
    """Read the service's configuration from ``env`` (pass ``os.environ``; tests pass a dict)."""
    raw: dict[str, Any] = {}
    for var, field_name in _ENV_TO_FIELD.items():
        value = env.get(var, "").strip()
        if value:  # an empty variable counts as unset: default applies / "required" fires
            raw[field_name] = value
    if "service_api_keys" in raw:
        raw["service_api_keys"] = [
            k.strip() for k in raw["service_api_keys"].split(",") if k.strip()
        ]
    try:
        return Settings(**raw)
    except ValidationError as exc:
        var_of = {field_name: var for var, field_name in _ENV_TO_FIELD.items()}
        # include_input=False: pydantic would otherwise echo the rejected VALUES -- which may be
        # secrets -- into the message, and from there into logs and tickets.
        problems = [
            f"{var_of.get(str(e['loc'][0]), e['loc'][0])}: {e['msg']}"
            for e in exc.errors(include_input=False, include_url=False, include_context=False)
        ]
        raise ConfigError("invalid configuration -- " + "; ".join(problems)) from None


# --------------------------------------------------------------------------- exercise 4 ----
def answer_question(client: Any, request: AskRequest, settings: Settings) -> AskResponse:
    """The whole /ask feature as a plain function: no FastAPI, so it is trivially testable."""
    kwargs: dict[str, Any] = {}
    if request.system is not None:  # never send system=None: leave the key out
        kwargs["system"] = request.system
    # No retry loop here: the SDK already retries 408/409/429/5xx and network errors for us.
    message = client.messages.create(
        model=settings.model,
        max_tokens=settings.max_tokens,
        messages=[{"role": "user", "content": request.question}],
        **kwargs,
    )
    text = "".join(block.text for block in message.content if block.type == "text")
    return AskResponse(
        answer=text,
        model=message.model,
        input_tokens=message.usage.input_tokens,
        output_tokens=message.usage.output_tokens,
        truncated=message.stop_reason == "max_tokens",
        request_id=getattr(message, "_request_id", None),  # FakeAnthropic has none
    )


# --------------------------------------------------------------------------- exercise 5 ----
def stream_events(client: Any, request: AskRequest, settings: Settings) -> Iterator[dict[str, Any]]:
    """Yield ``{"event": ..., "data": {...}}`` dicts: many ``delta``, then ``done`` or ``error``."""
    kwargs: dict[str, Any] = {}
    if request.system is not None:
        kwargs["system"] = request.system
    try:
        with client.messages.stream(
            model=settings.model,
            max_tokens=settings.max_tokens,
            messages=[{"role": "user", "content": request.question}],
            **kwargs,
        ) as stream:
            for piece in stream.text_stream:
                yield {"event": "delta", "data": {"text": piece}}
            final = stream.get_final_message()
    except anthropic.APIError as exc:
        # The 200 status line is already on the wire, so we cannot change it. The only honest
        # thing left is to tell the client IN the stream -- then stop.
        problem = map_anthropic_error(exc)
        yield {
            "event": "error",
            "data": {"status": problem.status, "code": problem.code, "message": problem.message},
        }
        return
    yield {
        "event": "done",
        "data": {
            "stop_reason": final.stop_reason,
            "input_tokens": final.usage.input_tokens,
            "output_tokens": final.usage.output_tokens,
            "request_id": getattr(final, "_request_id", None),
        },
    }


# --------------------------------------------------------------------------- exercise 6 ----
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._-]{1,64}$")


def create_app(client: Any, settings: Settings | None = None) -> FastAPI:
    """The app factory: build a fresh FastAPI app around the client (and settings) you hand in."""
    if settings is None:
        settings = load_settings(os.environ)  # fail at BOOT if the environment is wrong
    in_prod = settings.environment == "prod"
    app = FastAPI(
        title="Acme Support Assistant",
        version="1.0.0",
        docs_url=None if in_prod else "/docs",  # don't advertise your API surface in prod
        redoc_url=None,
        openapi_url=None if in_prod else "/openapi.json",
    )
    app.state.client = client
    app.state.settings = settings
    auth = require_api_key([key.get_secret_value() for key in settings.service_api_keys])

    @app.middleware("http")
    async def request_id_middleware(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        inbound = request.headers.get("x-request-id", "")
        # Only trust an inbound id if it is boring: it ends up in logs (log injection!).
        request_id = inbound if _SAFE_REQUEST_ID.match(inbound) else uuid.uuid4().hex
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    @app.exception_handler(anthropic.APIError)
    async def handle_anthropic_error(request: Request, exc: anthropic.APIError) -> JSONResponse:
        problem = map_anthropic_error(exc)
        return JSONResponse(
            status_code=problem.status,
            content={
                "error": {
                    "code": problem.code,
                    "message": problem.message,
                    "request_id": getattr(request.state, "request_id", None),
                }
            },
        )

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        # Liveness only. Do NOT call Claude here: a model outage must not get every
        # container restarted by the orchestrator.
        return {"status": "ok", "environment": settings.environment}

    @app.post("/ask", response_model=AskResponse, dependencies=[Depends(auth)])
    def ask(
        body: AskRequest,
        claude: Annotated[Any, Depends(get_client)],
        cfg: Annotated[Settings, Depends(get_settings)],
    ) -> AskResponse:
        return answer_question(claude, body, cfg)

    @app.post("/ask/stream", response_class=EventSourceResponse, dependencies=[Depends(auth)])
    def ask_stream(
        body: AskRequest,
        claude: Annotated[Any, Depends(get_client)],
        cfg: Annotated[Settings, Depends(get_settings)],
    ) -> Iterator[ServerSentEvent]:
        for event in stream_events(claude, body, cfg):
            yield ServerSentEvent(event=event["event"], data=event["data"])

    return app


# --------------------------------------------------------------------------- exercise 7 ----
_SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.IGNORECASE)
_ROOT_USERS = {"root", "0", "root:root", "0:0"}
_INSTALL = re.compile(r"\b(uv sync|uv pip install|pip install|poetry install|pdm install)\b")


def lint_dockerfile(text: str) -> list[str]:
    """Return the sorted, de-duplicated finding codes for a Dockerfile (empty list = clean)."""
    instructions = parse_dockerfile(text)
    findings: set[str] = set()

    stage_names: set[str] = set()
    final_stage: list[tuple[str, str]] = []
    for name, args in instructions:
        if name == "FROM":
            parts = [p for p in args.split() if not p.startswith("--")]
            image = parts[0] if parts else ""
            if len(parts) >= 3 and parts[1].lower() == "as":
                stage_names.add(parts[2])
            final_stage = []  # everything after the LAST FROM is the shipped image
            unpinned = (
                image != "scratch"
                and image not in stage_names
                and "@sha256:" not in image
                and (image.rpartition(":")[2] == "latest" or ":" not in image.rpartition("/")[2])
            )
            if unpinned and not image.startswith("$"):
                findings.add("unpinned-base-image")
        else:
            final_stage.append((name, args))

    users = [args.split()[0] for name, args in final_stage if name == "USER" and args]
    if not users or users[-1].lower() in _ROOT_USERS:
        findings.add("runs-as-root")

    if not any(
        name == "HEALTHCHECK" and args.strip().upper() != "NONE" for name, args in instructions
    ):
        findings.add("no-healthcheck")

    for name, args in instructions:
        if name == "ARG":
            if _SECRET_NAME.search(args.split("=")[0]):
                findings.add("secret-in-image")
        elif name == "ENV":
            tokens = shlex.split(args)
            names = [t.split("=")[0] for t in tokens if "=" in t] or tokens[:1]
            values = [t.partition("=")[2] for t in tokens if "=" in t] or tokens[1:]
            if any(_SECRET_NAME.search(n) for n in names) and any(v for v in values):
                findings.add("secret-in-image")

    copied_everything = False
    for name, args in final_stage:
        if name in {"COPY", "ADD"}:
            sources = [t for t in args.split() if not t.startswith("--")][:-1]
            if any(s in {".", "./"} for s in sources):
                copied_everything = True
        if name == "RUN" and _INSTALL.search(args):
            if copied_everything:
                findings.add("copy-all-before-deps")
            break  # only the FIRST install matters: it decides whether the deps layer caches

    return sorted(findings)


# --------------------------------------------------------------------------- exercise 8 ----
def in_canary(user_id: str, percent: int, salt: str = "") -> bool:
    """Is this user in the first ``percent`` % of a stable, uniform bucketing?"""
    if not 0 <= percent <= 100:
        raise ValueError(f"percent must be 0..100, got {percent}")
    digest = hashlib.sha256(f"{salt}:{user_id}".encode()).hexdigest()
    bucket = int(digest[:8], 16) % 100  # 0..99, the same for this user every time
    return bucket < percent  # raising 5 -> 25 keeps the original 5% inside the 25%


def canary_verdict(
    canary: StageStats,
    baseline: StageStats,
    *,
    min_requests: int = 200,
    max_error_ratio: float = 2.0,
    min_margin: float = 0.01,
) -> Literal["hold", "promote", "rollback"]:
    """Decide what to do with a canary, from error rates alone."""
    if canary.requests < min_requests:
        return "hold"  # too little evidence either way: keep the traffic split as it is
    # A 0% baseline would make a single canary error look infinitely worse, so the allowance
    # is never smaller than the baseline plus a small absolute margin.
    allowed = max(baseline.error_rate * max_error_ratio, baseline.error_rate + min_margin)
    return "rollback" if canary.error_rate > allowed else "promote"
