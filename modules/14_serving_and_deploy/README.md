# Module 14 · Serving & deploying

> **Phase:** Ship  ·  **Time:** ~8 h  ·  **Needs:** modules 02 (pydantic), 05 (testing), 07 (Claude API basics)  ·  **API key:** not required (offline mode)
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline, and nothing here opens a port or starts Docker. ✅ The tests are your progress bar.

## 🎯 By the end of this module you can

- put one Claude call behind a **FastAPI** service with typed request and response models
- **inject the client** so the whole service is tested with a fake model: no key, no network, no bill
- protect the service with **API-key auth that fails closed**
- map every typed Anthropic error to the **HTTP status the *caller* should see**, without leaking upstream text
- **stream** an answer with Server-Sent Events, and explain why a late failure becomes an *event*, not a status
- read a **Dockerfile** and a **CI pipeline** line by line and say what each one is for
- plan a **canary rollout** with a written rollback rule, and sketch the first **runbook** and **alerts**

> [!NOTE]
> **Why an FDE cares:** it is Tuesday. Your prototype works on your laptop and the customer loved the demo.
> Now their platform team writes: *"We need a container image, a health endpoint, SSO or API-key
> auth, logs in our format, a rollback plan, and an on-call runbook by Friday."* Nobody asked whether
> the model is clever. The FDE who can answer *those* questions in a day, with tests, is the one whose
> prototype becomes a product. This module is that day.

---

## 1. The big picture: a service is more than a route

Wrapping a model call in `POST /ask` is the easy 10%. What makes it *production* is everything
stacked around it. Watch the layers build from the bottom (it loops):

![What production-ready is made of](assets/m14-production-layers.svg)

1. **Config and secrets** come from outside the code: environment variables, never the repo or the image.
2. The **service** is the code you write: auth, validation, error mapping, streaming.
3. The **container** makes the same bytes run on a laptop, in staging and in production.
4. The **pipeline** checks every change the same way, by a machine, before it ships.
5. A **rollout** plan ships to 5% first and has a one-step way back.
6. **Operations**: a runbook and alerts, for the night something breaks.

**Why a service at all?** Because the caller (a browser, a mobile app, another team's system) must
never hold your Claude key. The service is the one place that holds the secret, checks who is
asking, caps the spend, logs the usage, and decides what an error looks like.

> [!TIP]
> **TypeScript analogy.** Think of a small Express (or Fastify) API. FastAPI is Express + zod +
> OpenAPI docs in one box: the pydantic models you write for validation *also* generate the API
> documentation. `uvicorn` is the process that listens on the port (like Node's `http.createServer`).

## 2. A request's path through the service

Follow one request. The order matters: **authenticate first, validate second, spend money third.**

![A request's path through the service](assets/m14-request-path.svg)

1. The caller sends JSON and an `X-API-Key` header.
2. The auth dependency runs first. A missing or wrong key is a **401**, and Claude is never called.
3. A valid key lets the request through to the route.
4. Pydantic validates the body before your code runs. Bad input is a **422**.
5. The route calls Claude through the injected client. The SDK retries 429s and 5xx on its own.
6. Claude answers: text blocks, a `stop_reason` and a `usage` count.
7. The service returns a small JSON answer with an `X-Request-ID` header.
8. If Claude still fails after the SDK's retries, the exception handler takes over.
9. It answers with the status *your caller* should see (503 here), never the raw upstream error.

## 3. FastAPI in ten minutes

| You know (TypeScript) | FastAPI / Python | Notes |
|---|---|---|
| Express `app.get("/x", handler)` | `@app.get("/x")` on a function | the function name and type hints *are* the contract |
| `zod` schema + `z.infer` | `pydantic.BaseModel` | validation and the TypeScript-style type in one class |
| middleware / DI container | `Depends(fn)` | a function whose return value is injected into your route |
| `supertest` | `TestClient(app)` | calls the ASGI app in-process; no port, no network |
| Swagger / OpenAPI by hand | generated at `/docs` and `/openapi.json` | free, from your models |
| `app.use(errorHandler)` | `@app.exception_handler(SomeError)` | picked by exception class, subclasses included |

```python
class AskRequest(BaseModel):  # the zod schema of this endpoint
    question: str = Field(min_length=1, max_length=4000)
    system: str | None = Field(default=None, max_length=2000)


@app.post("/ask", response_model=AskResponse)  # response is validated too
def ask(body: AskRequest, claude: Annotated[Any, Depends(get_client)]) -> AskResponse: ...
```

**`def` or `async def`?** Node handlers are always async because one thread serves everyone. In
FastAPI, a plain `def` route is run on a **thread pool** for you, so a slow call blocks only its
own thread. An `async def` route runs *on the event loop*: a blocking call inside it (like the
synchronous `anthropic.Anthropic().messages.create`) **freezes every request** until it returns.

| Client | Route | Verdict |
|---|---|---|
| sync `Anthropic` | `def ask(...)` | ✅ fine (this module's choice) |
| sync `Anthropic` | `async def ask(...)` | ❌ blocks the event loop |
| `AsyncAnthropic` | `async def ask(...)` | ✅ best for high concurrency |

> [!NOTE]
> This course's fake client (`FakeAnthropic`) is synchronous, so the exercises use `def` routes. In a
> high-traffic service you would use `AsyncAnthropic` with `async def`; section 7 shows the shape.

## 4. Dependency injection and testing with a fake

The single most valuable habit in this module: **the app never builds its own Claude client.** A
factory function is *handed* one.

```python
def create_app(client, settings=None) -> FastAPI:
    app = FastAPI()
    app.state.client = client            # stored once...
    ...                                  # ...routes reach it through Depends(get_client)
    return app

# production (main.py)               # tests
app = create_app(anthropic.Anthropic(...))     app = create_app(FakeAnthropic(["hi"]))
```

```mermaid
flowchart LR
    subgraph prod["production: main.py"]
        A["anthropic.Anthropic()"]
    end
    subgraph test["tests"]
        T["FakeAnthropic with scripted replies"]
    end
    A --> F["create_app(client)"]
    T --> F
    F --> S["app.state.client"]
    S --> G["get_client(request)"]
    G --> R["route ask(body, claude=Depends(get_client))"]
    O["app.dependency_overrides[get_client]"] -.->|"replaces"| G
```

Two ways to swap the model in a test, both used in this module:

1. **Pass a fake to the factory:** `create_app(FakeAnthropic([...]), settings)`.
2. **Override the dependency:** `app.dependency_overrides[get_client] = lambda: other_fake`. Because
   the route asks for `get_client` (not a variable captured in a closure), it works on an app that
   already exists. (**Exercise 6** has a test that fails if you capture the client in a closure.)

```python
http = TestClient(create_app(FakeAnthropic(["Use Settings > Security."]), settings))
reply = http.post("/ask", json={"question": "Reset password?"}, headers={"X-API-Key": "k1"})
assert reply.json()["answer"] == "Use Settings > Security."
```

## 5. Auth: who is allowed to spend your money?

Start with an **API key in a header** (`X-API-Key`). It is the simplest scheme that is still real,
and it maps one-to-one onto "which customer team is calling".

```python
def require_api_key(valid_keys):  # returns a dependency
    def dependency(
        api_key: str | None = Security(APIKeyHeader(name="X-API-Key", auto_error=False)),
    ):
        if api_key:
            matched = [
                k for k in keys if secrets.compare_digest(api_key.encode(), k)
            ]  # no early exit
            if matched:
                return fingerprint(matched[0])  # a short hash: safe to log, tells you WHO called
        raise HTTPException(401, "Missing or invalid API key.")
```

| Rule | Why |
|---|---|
| `secrets.compare_digest`, not `==` | `==` returns sooner the earlier two strings differ; timing leaks the key |
| missing and wrong are **both 401** | **403** means "I know who you are and you may not": a different thing |
| an empty key list denies **everything** | a misconfigured service must **fail closed**, never open |
| log a **fingerprint**, never the key | logs are copied, searched, and pasted into tickets |
| auth runs **before** validation and the model | an unauthenticated caller gets no hints and costs you nothing |
| several keys, one per consumer | you can rotate or revoke one team without breaking the rest |

> [!IMPORTANT]
> **"We need SSO."** API keys identify *a program*. When the customer wants *people* (their
> employees) authenticated, you usually put their identity layer in front: an ingress or API gateway
> that does OIDC, or a dependency that validates a JWT against their identity provider's public keys.
> The trick is that your **routes do not change**: you swap one dependency. That is what the
> `Depends(...)` seam is for.

## 6. Errors: what should your *caller* see?

Module 07 taught the typed Anthropic errors. A service has a second question: *which HTTP status
does the person calling me get?* The SDK has already retried 429, 5xx and network errors twice by
default, so what reaches your handler is **final**. **Do not add another retry loop.**

```mermaid
flowchart TD
    E["exception from messages.create"] --> Q{"which class?"}
    Q -->|RateLimitError| A["429 rate_limited<br/>caller backs off and retries later"]
    Q -->|APITimeoutError| B["504 upstream_timeout<br/>caller may retry once"]
    Q -->|APIConnectionError| C["502 upstream_unreachable"]
    Q -->|InternalServerError incl 529| D["503 upstream_unavailable<br/>caller retries with backoff"]
    Q -->|AuthenticationError or PermissionDenied| F["502 upstream_auth_error<br/>ALERT: OUR key is broken"]
    Q -->|any other APIStatusError| G["502 upstream_rejected_request<br/>our bug: log and alert"]
    Q -->|not an Anthropic error| H["re-raise: a bug in our code, a plain 500"]
```

Three decisions worth defending to a customer:

- **A bad upstream key is a 502, never a 401.** The caller's key was fine. Forwarding the 401 sends
  them off to rotate a healthy key while *yours* is the broken one. **Alert on it.**
- **Order matters.** `APITimeoutError` is a kind of `APIConnectionError`; `OverloadedError` (529) is
  a kind of `InternalServerError`. Test the subclass first.
- **Never copy `str(exc)` into the response.** Upstream error text can contain request details,
  organisation names, even key fragments. Return a **stable code** (callers can `switch` on it) and a
  **generic message**; keep the details in your logs, next to the request id.

The same idea applies to your own responses: a small, consistent error envelope such as
`{"error": {"code": "rate_limited", "message": "...", "request_id": "..."}}`. **Exercise 1** is the
mapping function; **exercise 6** installs it as an exception handler.

## 7. Streaming with Server-Sent Events

A 20-second answer feels broken as a spinner and fine as streaming text. **SSE** is the simplest way
to stream over plain HTTP: one long response made of small text blocks. Watch the sequence:

![Streaming an answer with Server-Sent Events](assets/m14-sse-streaming.svg)

1. The caller opens ONE long-lived HTTP request.
2. Your service opens a streaming request to Claude.
3. Headers go out first. The `200` is committed before any text exists.
4. Claude sends small events as it generates.
5. Your service relays each piece immediately, as one SSE event.
6. The next piece arrives...
7. ...and is relayed straight away. The caller sees words, not a spinner.
8. A final `done` event carries `stop_reason` and `usage`, then the connection closes.
9. If Claude fails mid-answer, `200` is already sent. All you can send is an `error` event.

The wire format is just text, blocks separated by a blank line:

```text
event: delta
data: {"text": "Par"}

event: done
data: {"stop_reason": "end_turn", "input_tokens": 14, "output_tokens": 8, "request_id": null}
```

With the installed FastAPI (0.165) this is built in:

```python
from fastapi.sse import EventSourceResponse, ServerSentEvent


@app.post("/ask/stream", response_class=EventSourceResponse)
def ask_stream(body: AskRequest, claude=Depends(get_client)):
    for event in stream_events(claude, body, settings):  # a plain generator (exercise 5)
        yield ServerSentEvent(event=event["event"], data=event["data"])
```

| Option | What you get | Notes |
|---|---|---|
| `fastapi.sse.EventSourceResponse` | framing, `Cache-Control: no-cache`, `X-Accel-Buffering: no`, a `: ping` keep-alive comment every 15 s while idle | the choice here; checked against the installed source |
| `starlette.responses.StreamingResponse(gen, media_type="text/event-stream")` | bytes only: **you** write `data: ...\n\n` and the headers | lesson 2 shows both side by side |
| the third-party `sse-starlette` package | the older popular answer (it is installed here only because `mcp` needs it) | not a dependency of this course; you will meet it in customer code |

**Three things that bite in production**

- **You cannot change the status after the first byte.** A failure mid-stream must be reported *in*
  the stream (`event: error`), or the client sees a truncated answer and a cheerful `200`.
  Lesson 2 shows the bad version first.
- **Proxies buffer.** nginx and some load balancers hold a response until it is "big enough". The
  header `X-Accel-Buffering: no` (FastAPI's SSE sets it) or `proxy_buffering off;` turns that off.
  Also check **idle timeouts** (often 60 s): keep-alive comments exist for this.
- **Callers disconnect.** When the caller goes away your generator is closed, and the `with
  client.messages.stream(...)` block exits and stops billing you for tokens nobody reads.

For an `async` service the same stream looks like this (shown, not run: the course's fake is sync):

```python
async with async_client.messages.stream(model=MODEL, max_tokens=1024, messages=[...]) as stream:
    async for piece in stream.text_stream:
        yield ServerSentEvent(event="delta", data={"text": piece})
    final = await stream.get_final_message()
```

## 8. Config and secrets

The twelve-factor rule: **everything that differs between environments comes from environment
variables**, read once at start-up and validated. The service refuses to boot on a bad
environment, which is far better than starting "healthy" and failing on the first request.

```python
class Settings(BaseModel):
    anthropic_api_key: SecretStr  # repr() prints '**********', not the key
    service_api_keys: list[SecretStr] = Field(min_length=1)
    model: str = MODEL
    max_tokens: int = Field(default=1024, ge=1, le=8192)
    environment: Literal["dev", "staging", "prod"] = "dev"
    canary_percent: int = Field(default=0, ge=0, le=100)
```

| Where a secret lives | Verdict |
|---|---|
| in the source repo | ❌ it is in the history forever, even after you delete it |
| baked into the image (`ENV`, `ARG`, a copied `.env`) | ❌ anyone who can pull the image can read it (`docker history`) |
| a runtime environment variable from the platform's secret store | ✅ the usual answer |
| a mounted file or a secrets-manager lookup at start-up | ✅ better still where the customer has one |
| printed in a log line or an error message | ❌ and `ValidationError` text echoes rejected inputs: **exercise 3** builds a safe message |

**Rotation.** Keys will leak or be rotated by policy. Design for it: several accepted service keys
at once (old and new overlap), a key per consumer, and the Claude key behind an environment
variable you can change without a code release.

## 9. The Dockerfile, line by line

Here is [`deploy/Dockerfile`](deploy/Dockerfile) in full. It is a **template** for the customer's
repo (layout: `pyproject.toml`, `uv.lock`, `src/ask_service/{app,main}.py`; the entrypoint is
sketched in [`deploy/main.py.example`](deploy/main.py.example)). It is **not** built or run in this
course: no Docker here, so the pinned tags (`python:3.12-slim-bookworm`, `uv:0.13.13`) were written
from local tool versions and **must be checked** before you use them.

| Line | Why it is there |
|---|---|
| `# syntax=docker/dockerfile:1` | opts into the current Dockerfile frontend, so newer features behave the same everywhere |
| `FROM python:3.12-slim-bookworm AS builder` | a **pinned tag** (never `:latest`, which changes under you). `slim` is small. Stage 1 exists only to build the virtualenv |
| `COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /uvx /bin/` | gets `uv` from its official image instead of `pip install`. Pin it, and check that tag exists |
| `ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never` | precompile `.pyc` for faster start; copy files (no hardlinks across layers); never download a Python, use the image's |
| `WORKDIR /app` | one known place for everything that follows |
| `COPY pyproject.toml uv.lock ./` then `RUN uv sync --frozen --no-dev --no-install-project` | **dependencies first.** This layer is rebuilt only when the lockfile changes, so a code edit does not re-download the world. `--frozen` = use the lock exactly; `--no-dev` = no test tools |
| `COPY src ./src` then `RUN uv sync --frozen --no-dev --no-editable` | now the code. `--no-editable` installs the project *into* the venv, so stage 2 needs only `.venv` |
| `FROM python:3.12-slim-bookworm AS runtime` | a **fresh** stage: no uv, no build tools, no caches. Smaller image, smaller attack surface |
| `RUN groupadd --system app && useradd --system --gid app --no-create-home --shell /usr/sbin/nologin app` | an unprivileged user with no login shell |
| `COPY --from=builder /app/.venv /app/.venv` | bring across only the finished virtualenv |
| `ENV PATH="/app/.venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1` | use the venv's `uvicorn`; flush logs immediately (otherwise they appear minutes late); no stray `.pyc` |
| `USER app` | from here on the container is **not root**. A bug in the app should not own the container |
| `EXPOSE 8000` | documentation: the port the app listens on (it publishes nothing by itself) |
| `HEALTHCHECK ... CMD ["python", "-c", "...urlopen('http://127.0.0.1:8000/healthz'...)"]` | `slim` has no `curl`, so use Python. Hits `/healthz`, which **never calls Claude** |
| `CMD ["uvicorn", "ask_service.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]` | exec form (signals reach uvicorn, so shutdown is graceful). `0.0.0.0` so the port is reachable from outside the container. `--proxy-headers` trusts the load balancer's `X-Forwarded-*`. **No `--reload`** |

And [`deploy/.dockerignore`](deploy/.dockerignore) keeps `.git`, `.venv`, tests and above all **`.env`**
out of the build context, so a local secret can never be copied into an image by accident.

> [!WARNING]
> **Secrets are not in the Dockerfile on purpose.** `ANTHROPIC_API_KEY` and `SERVICE_API_KEYS`
> arrive at *runtime* (`docker run -e ...`, a Kubernetes Secret, the platform's secret store).
> **Exercise 7** builds a linter that flags `ENV`/`ARG` secrets, an unpinned base image, a missing
> `USER`, a missing `HEALTHCHECK`, and the cache-busting `COPY . .` before the install.

## 10. CI/CD: from pull request to a running image

![From pull request to production](assets/m14-deploy-pipeline.svg)

1. A pull request triggers CI.
2. CI runs lint, unit tests and **offline** evals on a fake client: no secrets, no spend.
3. Only a green CI run is allowed to build the container image.
4. The image is tagged with the commit SHA and pushed to the registry.
5. Staging runs the exact image bytes that production will run.
6. After a smoke test, a human approves and 5% of real traffic moves over.
7. Watch error rate, latency and token spend against the baseline.
8. Healthy? Promote the canary to 100%.
9. Unhealthy? Roll back to the previous image. The bad version never reached everyone.

[`deploy/ci.example.yml`](deploy/ci.example.yml) is that pipeline as a GitHub Actions workflow. It
sits inside this module, so it is **inert** (GitHub only runs files in `.github/workflows/`); copy it
there in the customer's repo. Read it block by block:

| Block | What it does and why |
|---|---|
| `on: pull_request / push / tags / workflow_dispatch` | PRs get checks; `main` also builds; a **version tag** triggers a release; a human can run live evals |
| `permissions: contents: read` | **least privilege**: the default token can only read. Jobs request more explicitly |
| `concurrency` | a newer push to a PR cancels the older run |
| job `test` | `uv sync --frozen`, ruff, `pytest`, then **offline evals** gated on a pass rate. No API key exists in this job, so it *cannot* spend money |
| job `image` | needs `test`. `packages: write` only here. PRs build the image but do **not** push it |
| job `deploy-staging` | runs on `main`, in the `staging` **Environment** (secrets scoped per environment) |
| job `deploy-production` | runs on a version tag, in the `production` Environment. Configure **required reviewers** there: a human approves |
| job `live-evals` | manual (`workflow_dispatch`): real API calls cost real money, so they never run on PRs. Uses a key with a **monthly spend limit** |

> [!WARNING]
> **Not verified here.** The action versions (`actions/checkout@v4`, `astral-sh/setup-uv@v5`,
> `docker/build-push-action@v6`, `docker/setup-buildx-action@v3`, `docker/login-action@v3`) were written
> from memory: check the latest release of each. In real life **pin third-party actions to a full
> commit SHA**, because a tag can be moved. The deploy steps are `echo` placeholders: how you roll
> out (Kubernetes, ECS, Cloud Run, a VM) is the customer's platform.

Evals deserve a line of their own: PRs run the **offline** set (replayed model outputs, so the check
is deterministic and free); a **nightly or manual** job runs a small *live* sample with a spend cap.
Module 11 covers building the eval itself.

## 11. Rollout: canary, flags, rollback

You cannot test your way to certainty with a model in the loop, so **limit the blast radius**
instead. Ship to a few users, watch, then widen:

![A canary rollout, stage by stage](assets/m14-canary-stages.svg)

1. Stage 1: 5% of users, chosen by hashing their id, get the new version.
2. Error rate and cost per request look fine, so widen to 25%. The first 5% stay in.
3. Promote to 100%, but keep the old version deployable for a while.
4. If the canary is clearly worse than the baseline, `canary_verdict` says rollback.

```mermaid
stateDiagram-v2
    [*] --> Staging: image built
    Staging --> Canary5: smoke test passes
    state "Canary 5%" as Canary5
    state "Canary 25%" as Canary25
    state "Full rollout" as Full
    state "Rolled back" as RolledBack
    Canary5 --> Canary5: verdict hold
    Canary5 --> Canary25: verdict promote
    Canary25 --> Full: verdict promote
    Canary5 --> RolledBack: verdict rollback
    Canary25 --> RolledBack: verdict rollback
    Full --> [*]
    RolledBack --> [*]: previous image serves 100 percent
```

**Sticky buckets.** Choose the cohort by *hashing the user (or API-key) id*, never with
`random() < 0.05`: dice would give one user a different version on every refresh, and you could not
interpret the metrics. A stable hash is also *monotonic*: everyone in the 5% is still in the 25%.
(**Exercise 8**: `in_canary`.)

**The rollback rule is written down before the rollout.** Something like: *"Canary needs at least
200 requests. If its error rate exceeds twice the baseline's (and at least 1 point above), roll
back; otherwise promote."* That sentence is `canary_verdict`. Real pipelines add latency, cost per
request and, for LLM features, an eval score.

| Tool | Use it for |
|---|---|
| **Canary** (traffic split by hash) | "is the new *build* healthy?" |
| **Feature flag** | turning a *behaviour* on for some users without a deploy: a new prompt, a different model (`in_canary(user, 5, salt="new-prompt")`) |
| **Kill switch** | a flag that turns the LLM feature **off** and falls back to the old path: the fastest "rollback" you will ever have |
| **Blue/green** | run old and new side by side and flip the router: instant rollback, double the capacity while both run |

> [!TIP]
> Give every experiment its own **salt**. Otherwise the same unlucky 5% of users are the guinea
> pigs for every change you ever make.

## 12. Operations: the runbook and the alerts

You will not be the one on call forever. Hand the customer something they can *use*.

**Alerts** (starting points: tune to the customer's SLOs, and page only on what needs a human):

| Signal | Starting threshold | Why |
|---|---|---|
| `/healthz` failing | 3 consecutive checks | the process is down or wedged |
| 5xx rate (excluding your own 429s) | > 2% for 5 min | users are failing |
| `upstream_auth_error` (502) | **any** occurrence | our Claude key is broken: page now |
| 429 rate (`rate_limited`) | > 1% sustained | you are near an org limit: queue, slow down, ask for more |
| p95 latency (non-streaming) | > 2x baseline for 10 min | a model, network or prompt-size regression |
| time to first token (streaming), p95 | > 3 s | the thing users actually feel |
| tokens or dollars per hour | > 3x the same hour last week | a loop, a prompt-size bug, or abuse. Cost is a production signal |

**Runbook** (symptom to first action):

| Symptom | Likely cause | First action |
|---|---|---|
| Every call is **503** | Anthropic overloaded or an incident | check their status page; keep serving 503; do **not** add retries; consider the kill switch |
| Every call is **502 `upstream_auth_error`** | our key revoked, expired or wrong in this environment | check the secret in the platform; rotate; redeploy config |
| Many **429** | burst above the org rate limit, or too many workers | cap concurrency, queue requests, check for a loop |
| Latency up, no errors | prompts got longer, a slow dependency, or a cold start | compare `input_tokens` over time, check the canary |
| Streams cut short, `200` everywhere | a proxy timeout or buffering, not Claude | check the load balancer idle timeout and `X-Accel-Buffering` |
| Answers cut mid-sentence | `max_tokens` too small (`truncated: true`) | raise it, or stream |
| Bill jumped | a retry storm, a cache that stopped hitting, abuse by one key | group usage by `key_id` and `model`, look for the culprit |
| New release is worse | the canary caught it | **roll back first, investigate second** |

**Log one structured line per request**, with: `request_id`, `anthropic_request_id`, `key_id`
(the fingerprint), `route`, `status`, `latency_ms`, `model`, `input_tokens`, `output_tokens`,
`error_code`, `version` and `canary` (true/false). **Do not log** keys, `Authorization` headers, or
full prompts by default (they hold customer data). Every field above is something a runbook step
refers to. Module 12 goes deeper on cost, logging and redaction.

## 13. Things that changed / common traps

> [!WARNING]
> Plenty of tutorials predate these. Each one is a real way to have a bad Friday.

| Trap | What to do |
|---|---|
| A **sync** client inside an `async def` route | blocks the event loop for everyone. Use `def` routes, or `AsyncAnthropic` |
| `uvicorn --reload` in the image | development only: it watches files and restarts. Never in production |
| Running as **root** in the container | add a `USER`. Many platforms refuse root images anyway |
| `--workers 4` "for speed" | each worker has its own client and connection pool, so concurrency against your **rate limit** multiplies. Prefer one process per container and scale containers, with a concurrency cap |
| A health check that **calls Claude** | a model outage then restarts every container, which makes it worse. Liveness must not depend on Claude |
| **Stacked retries** | the caller retries x your handler retries x the SDK retries (default 2) x the load balancer retries. 3x3x3 attempts against an overloaded API. Retry in one place |
| The SDK's default **timeout is 10 minutes** | fine for a batch job, awful for a web request. Pass `timeout=` explicitly |
| Streaming behind a buffering proxy | set `X-Accel-Buffering: no` / `proxy_buffering off`, mind idle timeouts |
| Old FastAPI recipes (`@app.on_event("startup")`, Flask + gunicorn, hand-written SSE) | use lifespan handlers and, as of this FastAPI, the built-in `fastapi.sse` |
| `ENV ANTHROPIC_API_KEY=...` "just for now" | it is in every layer forever. Inject at runtime |
| `temperature` / `top_p` / prefill in a request model | current models reject them: do not expose them to callers |

---

## 🧪 Run the lessons

Each lesson is a script that runs **offline** (a fake model; the network is faked too) and never
starts a server or Docker.

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python modules/14_serving_and_deploy/lesson_01_first_endpoint.py` | `/healthz` and `/ask` called in-process, a 422 body, the generated OpenAPI paths, and the client swapped with `dependency_overrides` |
| 2 | `uv run python modules/14_serving_and_deploy/lesson_02_streaming_sse.py` | the raw SSE text from FastAPI and from hand-written framing, a stream that dies badly, and the fix |
| 3 | `uv run python modules/14_serving_and_deploy/lesson_03_errors_and_retries.py` | the real SDK retrying a 529 invisibly, then an outage and a bad key, with a naive and a mapped error handler |
| 4 | `uv run python modules/14_serving_and_deploy/lesson_04_deploy_and_rollout.py` | the Dockerfile annotated, a bad Dockerfile to review, dice vs. hashed canary buckets, and a rollout decision |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Everything above exercise 1 (the pydantic models, `Settings`,
`StageStats`, `get_client`, `parse_dockerfile`) is **given**. Implement the stubs top to bottom:

```bash
uv run academy test 14        # stops at the first failure, with a readable message
```

| # | Function | Teaches |
|---|---|---|
| 1 | `map_anthropic_error` | typed errors to the status your **caller** should see; no upstream text leaks; subclass-first ordering |
| 2 | `require_api_key` | a FastAPI dependency; `compare_digest`; 401 vs 403; fail closed |
| 3 | `load_settings` | 12-factor config; `SecretStr`; errors that name the variable and never the value |
| 4 | `answer_question` | the `/ask` logic as a plain function; `_request_id`; no retry loop |
| 5 | `stream_events` | a streaming generator; mid-stream failure becomes an `error` event |
| 6 | `create_app` | the app factory: DI, auth, error handler, request ids, SSE, docs off in prod |
| 7 | `lint_dockerfile` | reviewing a Dockerfile like a platform team: pinning, root, secrets, health, cache |
| 8 | `in_canary`, `canary_verdict` | sticky hashed buckets and a deterministic promote / hold / rollback rule |

> [!TIP]
> The tests drive your app with `TestClient` and a `FakeAnthropic`, so they are instant and
> identical on every run. Read [`test_exercises.py`](test_exercises.py) once: it is also how you
> would test the real service in CI. When you are done (or truly stuck), compare with
> [`solutions.py`](solutions.py). `make solutions` proves the reference answers pass every test.

## ✅ Checkpoint: can you answer these without looking?

<details>
<summary><b>1.</b> Anthropic returns a 401 to your service. What status does <i>your</i> caller get, and what else do you do?</summary>

A **502** (with a stable code such as `upstream_auth_error`), not a 401. The caller's key was fine;
*your* upstream key is broken, and forwarding a 401 would send them off to fix the wrong thing. You
also **page someone**: a 401 from Anthropic means the service is down for everyone until the key is
fixed.
</details>

<details>
<summary><b>2.</b> Why does the app take <code>client</code> as an argument instead of creating one?</summary>

So tests (and offline lessons) can hand in a `FakeAnthropic`. The same code path then runs with no
key, no network and no bill, and you can script failures (`api_error(529)`) that are hard to trigger
for real. In production you pass the real `anthropic.Anthropic(...)`.
</details>

<details>
<summary><b>3.</b> A streaming request has sent three words and then Claude returns a 529. What happens, and why can't you return a 503?</summary>

The `200` status line and headers were sent before the first word, and HTTP has no way to change a
status after that. So the generator catches the typed error and sends an `event: error` (with the
mapped code), then stops. A generator that just raises leaves the caller with a truncated answer and
a `200`.
</details>

<details>
<summary><b>4.</b> Why is <code>random.random() &lt; 0.05</code> the wrong way to pick a canary cohort?</summary>

The same user gets the new version on one request and the old one on the next, so you cannot tell what
the canary did, and users see inconsistent behaviour. Hash a stable id instead: each user is always
in or out, the cohort is uniform, and raising 5% to 25% keeps the original 5% inside.
</details>

<details>
<summary><b>5.</b> Name three reasons a health check must not call Claude.</summary>

(1) A Claude outage would fail every health check, so the orchestrator restarts healthy containers,
turning an upstream incident into your own outage. (2) It costs money on every probe, many times a
minute. (3) It is slow and rate-limited, so a flaky check can take the service out of rotation.
Liveness answers "is *this process* alive?" and nothing more.
</details>

<details>
<summary><b>6.</b> What is wrong with <code>ENV ANTHROPIC_API_KEY=sk-ant-...</code> in a Dockerfile, even in a private registry?</summary>

It is baked into a layer, so anyone who can pull the image (CI, other teams, a leaked registry
credential) can read it with `docker history` or by running the image. Secrets belong in the
platform's secret store, injected as environment variables at *runtime*.
</details>

## 🧭 FDE field notes

- **Ask for the platform constraints in week one**, not week four: allowed base images, registry,
  how secrets are injected, SSO/identity, log format, network egress to `api.anthropic.com` (often
  firewalled), and who is on call. Each one changes your Dockerfile or your auth dependency. See
  [fde/07-deploying-in-customer-environments.md](../../fde/07-deploying-in-customer-environments.md).
- **Ship the runbook with the code.** The best handoff is a tested service plus one page: "if
  *this* alert fires, do *that*". The customer's on-call engineer should never need your phone number.
- **Make rollback boring.** If rolling back takes a meeting, people will not do it. A kill switch
  and a previous-image redeploy, both rehearsed once, are worth more than another feature.
- **Treat spend as an SLO.** A tokens-per-hour alert catches a retry storm or a runaway prompt
  before the invoice does. Put `input_tokens` and `output_tokens` in every log line from day one.
- **Never trust the quiet green dashboard on a streaming feature.** Statuses are all `200`. Count
  `error` events, time to first token and truncated answers explicitly.
- **Read the customer's Dockerfile and pipeline before writing yours.** Matching their conventions
  gets your service adopted; a perfect but foreign setup gets rewritten.

## ➡ Next

[Engagement 01 · Support-ticket triage copilot](../../engagements/01_support_triage/README.md): the
capstone. You will use everything so far, including this module's service shape, to take one customer
problem from discovery through evals to a deployed, handed-off solution.
