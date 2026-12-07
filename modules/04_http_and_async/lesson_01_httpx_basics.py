"""Lesson 1 -- HTTP with httpx: requests, responses and the three kinds of failure.

    uv run python modules/04_http_and_async/lesson_01_httpx_basics.py

Everything talks to a fake server (``httpx.MockTransport``): a real httpx client whose "network"
is the Python function below. Nothing leaves your laptop, and you will use the exact same trick
in every test you write for customer code that calls an HTTP API.
"""

from __future__ import annotations

import httpx

from academy.runner import header, note, run, show, step


def fake_server(request: httpx.Request) -> httpx.Response:
    """A pretend CRM API. httpx calls this instead of opening a socket."""
    path = request.url.path
    if path == "/customers/42":
        return httpx.Response(200, json={"id": 42, "name": "Acme Corp", "plan": "pro"})
    if path == "/customers" and request.method == "GET":
        return httpx.Response(200, json={"query": dict(request.url.params), "items": []})
    if path == "/customers" and request.method == "POST":
        return httpx.Response(201, json={"id": 43, "created": True})
    if path == "/busy":
        return httpx.Response(429, headers={"Retry-After": "2"}, json={"error": "slow down"})
    if path == "/hang":
        raise httpx.ReadTimeout("the server never answered", request=request)
    return httpx.Response(404, json={"error": f"no such path: {path}"})


def main() -> None:
    header(
        "Lesson 1 - httpx basics", "TS analogy: fetch(), but with typed errors and a sane client."
    )
    # ONE client, reused: it keeps connections open (pooling). httpx.get() in a loop would not.
    client = httpx.Client(
        transport=httpx.MockTransport(fake_server), base_url="https://crm.example.test"
    )

    step("A GET: status, headers, parsed JSON")
    response = client.get("/customers/42")
    print("status        :", response.status_code, "| is_success:", response.is_success)
    print("content-type  :", response.headers["content-type"])
    print("json()        :", response.json())
    note("response.json() is `await res.json()` without the await: the body is already read.")

    step("Query strings and bodies: let httpx build them")
    response = client.get("/customers", params={"page": 2, "q": "a & b"})
    print("url sent      :", response.request.url)
    response = client.post("/customers", json={"name": "Globex"})
    print("request body  :", response.request.content.decode())
    print("content-type  :", response.request.headers["content-type"])
    note("Never glue query strings by hand: 'a & b' would have broken the URL. params= escapes it.")

    step("Failure 1 -- a bad STATUS is not an exception (same as fetch, unlike axios)")
    response = client.get("/nope")
    print("status        :", response.status_code, response.json())
    try:
        response.raise_for_status()  # opt in to an exception
    except httpx.HTTPStatusError as exc:
        print("raise_for_status ->", type(exc).__name__, "| status:", exc.response.status_code)
    busy = client.get("/busy")
    print(
        "429 Retry-After:", busy.headers["retry-after"], "seconds  <- the server tells you how long"
    )

    step("Failure 2 -- the network breaks: a different exception family")
    try:
        client.get("/hang")
    except httpx.TransportError as exc:
        chain = " -> ".join(cls.__name__ for cls in reversed(type(exc).__mro__[:-3]))
        print(f"caught {type(exc).__name__}:  {chain}")
    note(
        "HTTPStatusError (the server answered) and TransportError (it did not) are different branches."
    )
    note("Retry logic must treat them differently: a 404 never heals, a timeout often does.")

    step("Failure 3 -- you waited too long. httpx has a default timeout; `requests` has none")
    show(
        "client defaults",
        {"timeout": repr(client.timeout), "follow_redirects": client.follow_redirects},
    )
    patient = httpx.Timeout(30.0, connect=3.0)  # 30s overall, but fail fast if we cannot connect
    show(
        "a custom Timeout",
        {"connect": patient.connect, "read": patient.read, "write": patient.write},
    )
    note(
        "Timeouts apply per phase, not to the whole request. A slow trickle can still exceed 'total'."
    )
    note("Module 04's with_timeout() (exercise 6) puts a hard ceiling on the whole operation.")

    client.close()


if __name__ == "__main__":
    run(main)
