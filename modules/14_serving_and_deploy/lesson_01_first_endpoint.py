"""Lesson 1 -- your first Claude-backed endpoint, tested without starting a server.

    uv run python modules/14_serving_and_deploy/lesson_01_first_endpoint.py

A small FastAPI app wraps ONE Claude call. Notice three habits that the rest of the module builds on:
the app is created by a FUNCTION that is handed the client, routes reach the client through a
dependency, and the tests talk to the app in-process (no port, no network).
"""

from typing import Annotated, Any

from fastapi import Depends, FastAPI, Request
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field

from academy import config
from academy.fakes import FakeAnthropic, text_message
from academy.runner import header, lesson_client, note, run, show, step

CANNED = [
    text_message(
        "Open Settings > Security and choose Reset password.", input_tokens=38, output_tokens=14
    )
]


class Question(BaseModel):  # the zod schema of this endpoint
    text: str = Field(min_length=1, max_length=2000)


class Answer(BaseModel):  # ...and of its response
    answer: str
    input_tokens: int
    output_tokens: int


def get_client(request: Request) -> Any:
    """The dependency every route uses to reach Claude. Tests replace THIS function."""
    return request.app.state.client


def create_app(client: Any) -> FastAPI:
    app = FastAPI(title="Acme Support Assistant (lesson sketch)")
    app.state.client = client

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/ask", response_model=Answer)
    def ask(q: Question, claude: Annotated[Any, Depends(get_client)]) -> Answer:
        message = claude.messages.create(
            model=config.MODEL,
            max_tokens=512,
            messages=[{"role": "user", "content": q.text}],
        )
        text = "".join(block.text for block in message.content if block.type == "text")
        return Answer(
            answer=text,
            input_tokens=message.usage.input_tokens,
            output_tokens=message.usage.output_tokens,
        )

    return app


def main() -> None:
    header("Lesson 1 - A Claude-backed endpoint", "FastAPI + pydantic + an injected client.")
    client = lesson_client(CANNED)
    app = create_app(client)
    http = TestClient(app)  # like supertest: calls the ASGI app in-process, no port opened

    step("GET /healthz -- liveness only; it never calls Claude")
    show("response", http.get("/healthz").json())

    step("POST /ask -- JSON in, JSON out, validated both ways")
    response = http.post("/ask", json={"text": "How do I reset my password?"})
    show(f"status {response.status_code}", response.json())
    if isinstance(client, FakeAnthropic):
        show("what the fake client recorded", client.calls[0])
    note(
        "The route never constructed a client. It was handed one -- that is what made this testable."
    )

    step("A bad body is rejected BEFORE your function runs")
    bad = http.post("/ask", json={"text": ""})
    show(f"status {bad.status_code} (Unprocessable Entity)", bad.json()["detail"][0])
    note(
        "pydantic produced that message for free. Express + zod would make you wire this up by hand."
    )

    step("The API documentation is generated from the same models")
    spec = http.get("/openapi.json").json()
    show("paths", sorted(spec["paths"]))
    show("schemas", sorted(spec["components"]["schemas"]))
    note(
        "Visit /docs in a real run for an interactive page. In production you may want it switched off."
    )

    step("Swap the client without touching the app: dependency_overrides")
    app.dependency_overrides[get_client] = lambda: FakeAnthropic(["Override says hi."])
    show("answer", http.post("/ask", json={"text": "anything"}).json()["answer"])
    note(
        "This is how a test suite runs a whole service against a fake model. Exercise 6 asks you to build it."
    )


if __name__ == "__main__":
    run(main)
