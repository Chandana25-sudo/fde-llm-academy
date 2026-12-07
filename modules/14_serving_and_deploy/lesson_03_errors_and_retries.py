"""Lesson 3 -- when Claude fails, what does YOUR CALLER see?

    uv run python modules/14_serving_and_deploy/lesson_03_errors_and_retries.py

This lesson uses ``mock_api``: the REAL anthropic SDK client over a scripted fake network, so the
retry behaviour is genuine. Three scenes:
  1. a blip      -> the SDK retries silently; your endpoint never notices
  2. an outage   -> the SDK gives up; what should your endpoint say?
  3. bad key     -> OUR credentials are wrong; whose fault is that?
"""

from typing import Any

import anthropic
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel

from academy import config
from academy.fakes import error_response, message_json, mock_api
from academy.runner import header, note, run, show, step


class Question(BaseModel):
    text: str


def ask_claude(client: Any, text: str) -> dict[str, str]:
    message = client.messages.create(
        model=config.MODEL, max_tokens=256, messages=[{"role": "user", "content": text}]
    )
    return {"answer": "".join(b.text for b in message.content if b.type == "text")}


def naive_app(client: Any) -> FastAPI:
    """Forwards whatever Anthropic said. Looks reasonable. Is wrong in three ways."""
    app = FastAPI()
    app.state.client = client

    @app.post("/ask")
    def ask(q: Question, request: Request) -> dict[str, str]:
        return ask_claude(request.app.state.client, q.text)

    @app.exception_handler(anthropic.APIStatusError)
    async def passthrough(request: Request, exc: anthropic.APIStatusError) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"error": exc.message})

    return app


def mapped_app(client: Any) -> FastAPI:
    """The same app, answering with what the CALLER needs to know (exercise 1 completes this)."""
    app = naive_app(client)

    @app.exception_handler(anthropic.APIStatusError)
    async def mapped(request: Request, exc: anthropic.APIStatusError) -> JSONResponse:
        if isinstance(exc, anthropic.RateLimitError):
            status, code = 429, "rate_limited"
        elif isinstance(exc, anthropic.InternalServerError):  # includes 529 overloaded
            status, code = 503, "upstream_unavailable"
        else:  # 401/403/400/404...: the caller did nothing wrong; WE are misconfigured or buggy
            status, code = 502, "upstream_error"
        return JSONResponse(status_code=status, content={"error": {"code": code}})

    return app


def call(app_factory: Any, *responses: Any) -> tuple[Any, Any]:
    api = mock_api(*responses, max_retries=2)
    http = TestClient(app_factory(api.client), raise_server_exceptions=False)
    return http.post("/ask", json={"text": "hi"}), api


def main() -> None:
    header("Lesson 3 - Errors and retries", "Typed errors in, honest HTTP statuses out.")
    # retry-after=0.01 keeps the SDK's wait to 10 ms so the lesson runs instantly.
    blip = error_response(529, "Overloaded", retry_after="0.01")

    step("Scene 1: one 529, then success. The SDK retries on its own.")
    response, api = call(naive_app, blip, message_json("Recovered."))
    show(f"caller sees {response.status_code}", response.json())
    show("requests that left the machine", len(api.requests))
    note("Two network requests, one clean answer. Do NOT add your own retry loop on top of this.")

    step("Scene 2: the outage lasts. The SDK tries 3 times, then raises OverloadedError.")
    response, api = call(naive_app, blip, blip, blip)
    show(f"naive handler: caller sees {response.status_code}", response.json())
    note("529 is Anthropic's private 'overloaded' code. Your callers should not have to know it.")
    response, api = call(mapped_app, blip, blip, blip)
    show(f"mapped handler: caller sees {response.status_code}", response.json())
    show("attempts made before giving up", len(api.requests))
    note(
        "503 = 'temporarily unavailable, try again'. A stable code your callers can switch on, and no upstream text."
    )

    step("Scene 3: Anthropic rejects OUR key (401). Whose problem is that?")
    bad_key = error_response(401, "invalid x-api-key")
    response, api = call(naive_app, bad_key)
    show(f"naive handler: caller sees {response.status_code}", response.json())
    note(
        "The caller's own key was fine! They will rotate it, file a ticket, and lose an afternoon."
    )
    response, api = call(mapped_app, bad_key)
    show(f"mapped handler: caller sees {response.status_code}", response.json())
    show("attempts made (401 is never retried)", len(api.requests))
    note(
        "502 says 'our upstream failed'. Also ALERT on it: a 401 from Anthropic means your key is broken."
    )


if __name__ == "__main__":
    run(main)
