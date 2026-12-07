# Module 04 · HTTP & async Python

> **Phase:** Python  ·  **Time:** ~7 h  ·  **Needs:** modules 01–03 (Python basics, types & Pydantic, files & errors)  ·  **API key:** not required (offline mode)
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline over a fake network. ✅ The tests are your progress bar — and none of them ever sleeps.

## 🎯 By the end of this module you can

- call an HTTP API with `httpx` (sync and async) and tell a **bad status** from a **broken network**
- explain `await`, the event loop and *coroutines are lazy* — and where that differs from JS promises
- fan out N calls with `asyncio.gather`, keep results in input order, and cap the work in flight with a `Semaphore`
- put a deadline on any operation and cancel it without leaking anything
- write **retry with exponential backoff + jitter** by hand, honour `Retry-After`, and know when to reach for `tenacity`
- build a rate-limited worker pool that survives 1,000 documents, 429s and a flaky customer API
- test all of it **without waiting**, by injecting `sleep`, `clock` and `rng`

> [!NOTE]
> **Why an FDE cares:** it is week two at Globex. They hand you 40,000 support tickets and ask for
> summaries by morning. One Claude call takes ~3 s, so a plain `for` loop needs **33 hours**. Fire
> all 40,000 at once with `gather` and the API answers `429 Too Many Requests` to nearly all of
> them. The job that works is in between: bounded concurrency, paced requests, retries that back
> off, and one bad ticket that never kills the run. That is this module — and it is the code you
> will write in the first week of almost every LLM engagement.

---

## 1. HTTP in ten minutes (`httpx`)

HTTP is request in, response out. `httpx` is Python's modern HTTP client: **one library, a sync
API and an async API that look the same**. (`requests` is the old one: no async, no default timeout.)

```python
import httpx

with httpx.Client(base_url="https://crm.example.test", timeout=10.0) as client:
    response = client.get("/customers/42", params={"expand": "contacts"})
    response.raise_for_status()  # opt-in: raises httpx.HTTPStatusError on 4xx / 5xx
    customer = response.json()
```

> [!TIP]
> **TypeScript analogy.** `client.get(...)` is `fetch(...)` with the body already parsed on
> `.json()`. Like `fetch` — and unlike `axios` — a `404` is **not** an exception until you ask
> for one with `raise_for_status()`.

| | `fetch` | `requests` | `httpx` |
|---|---|---|---|
| async | yes | no | **yes** (`httpx.AsyncClient`) |
| default timeout | none | **none** (can hang forever) | **5 seconds** |
| follows redirects | yes | yes | **no** (pass `follow_redirects=True`) |
| non-2xx raises | no | no | no (`raise_for_status()`) |

**Reuse one client.** It keeps connections open (pooling) and holds your base URL, headers and
timeout. Calling `httpx.get(...)` in a loop opens a fresh connection every time.

Failures come in **two families**, and good retry code treats them differently:

```mermaid
graph TD
    E["httpx.HTTPError"] --> RE["RequestError<br/>the request never got an answer"]
    E --> HS["HTTPStatusError<br/>the server answered 4xx or 5xx<br/>only raised by raise_for_status"]
    RE --> TE["TransportError"]
    TE --> TO["TimeoutException"]
    TE --> NE["NetworkError"]
    TO --> CT["ConnectTimeout"]
    TO --> RT["ReadTimeout"]
    TO --> PT["PoolTimeout"]
    NE --> CE["ConnectError"]
    NE --> RDE["ReadError"]
```

A `404` never heals; a `ReadTimeout` often does.

### Test it without a network: `MockTransport`

An `httpx` client talks to a *transport*. Swap the real one for a Python function and you can
script any server behaviour — including the nasty ones:

```mermaid
sequenceDiagram
    participant T as Your test
    participant C as httpx.Client
    participant M as MockTransport handler
    T->>C: client.get customers 42
    C->>M: Request object
    M-->>C: Response 200 with json
    C-->>T: parsed result
```

```python
def handler(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/busy":
        return httpx.Response(429, headers={"Retry-After": "2"})
    return httpx.Response(200, json={"ok": True})


client = httpx.Client(transport=httpx.MockTransport(handler), base_url="https://api.example.test")
```

Every lesson and test in this module uses it. (It is `msw` for Python, in four lines.)

## 2. The async mental model

You already know this from JavaScript: **one thread, one event loop, many tasks taking turns**.
`await` means *"I'm waiting on I/O; run someone else meanwhile."* Watch two requests overlap on a
single thread (it loops):

![One thread, many requests in flight](assets/m04-event-loop.svg)

1. The loop starts task A and runs it until its first `await`.
2. A fires its request, then awaits the answer.
3. `await` hands control **back** to the loop. A is parked; the thread is free.
4. Instead of idling, the loop runs task B.
5. B fires its request. Two requests are in flight on **one** thread.
6. B parks too. The loop now waits for I/O.
7. The network answers A first, so the loop marks A runnable.
8. A resumes exactly where it paused, as if `await` had just returned.
9. A finishes; B will resume the same way later.

| JavaScript | Python (`asyncio`) | Watch out |
|---|---|---|
| `async function f() {}` | `async def f(): ...` | |
| `f()` **starts running** and returns a `Promise` | `f()` returns a **coroutine** — *nothing has run yet* | the #1 trap: forget `await` and your code silently does nothing |
| `await p` | `await coro` | only legal inside `async def` |
| `Promise.all([a(), b()])` | `await asyncio.gather(a(), b())` | results come back in **argument order** |
| `Promise.allSettled(...)` | `gather(..., return_exceptions=True)` | exceptions come back as *values* |
| `Promise.race(...)` | `asyncio.wait(tasks, return_when=FIRST_COMPLETED)` | |
| `setTimeout(fn, 500)` / `sleep(500)` | `await asyncio.sleep(0.5)` | **seconds**, not milliseconds |
| `AbortSignal.timeout(ms)` | `async with asyncio.timeout(s):` | cancels the block |
| `controller.abort()` | `task.cancel()` | raises `CancelledError` inside the task |
| `p-limit` (npm) | `asyncio.Semaphore(n)` | built in |
| the loop is already running | `asyncio.run(main())` | you start the loop yourself, once, at the top |

```python
import asyncio


async def fetch(name: str) -> str:
    await asyncio.sleep(0.1)  # stands in for `await client.get(...)`
    return name.upper()


async def main() -> None:
    coro = fetch("a")  # a recipe. Nothing has run.
    print(await coro)  # now it runs


asyncio.run(main())  # JS has a loop already; Python makes you start one
```

A task moves through a small lifecycle. `create_task(coro)` schedules it; it only ever switches
at an `await`:

```mermaid
stateDiagram-v2
    [*] --> Scheduled: create_task
    Scheduled --> Running: the loop picks it
    Running --> Waiting: hits an await
    Waiting --> Running: the awaited thing is ready
    Running --> Done: returns a value
    Running --> Failed: raises
    Waiting --> Cancelled: task.cancel
    Done --> [*]
    Failed --> [*]
    Cancelled --> [*]
```

> [!WARNING]
> **A blocking call freezes the whole program.** `time.sleep(5)`, `requests.get(...)` or a long
> CPU loop inside `async def` stops *every* task, because there is only one thread. Lesson 2 shows
> a heartbeat task going silent. Use `await asyncio.sleep`, `httpx.AsyncClient`, or push the
> blocking work to a thread with `await asyncio.to_thread(fn)`.

## 3. `gather`: the speed-up, and its two failure modes

Six calls of one second each. Three ways to run them:

![One at a time vs gather vs Semaphore](assets/m04-three-strategies.svg)

1. **One at a time** (`for` + `await`): safe and slow — 6 s. For 1,000 documents, ~17 minutes.
2. **`gather` with no limit**: 1 s, but six requests hit the API in the same instant. At 1,000
   documents that is a 429 storm.
3. **`gather` + `Semaphore(2)`**: never more than two in flight — 3 s. *You* choose the speed the API can bear.

```python
results = await asyncio.gather(*(fetch(url) for url in urls))  # results[i] belongs to urls[i]
```

Order is guaranteed by position: slow-then-fast still comes back slow-then-fast, so you can
`zip(urls, results)` safely. What happens when something **fails** is where people get bitten:

| You write | When one call raises | The others |
|---|---|---|
| `gather(a, b, c)` | `gather` raises that first exception | **keep running** in the background (nobody cancels them) |
| `gather(a, b, c, return_exceptions=True)` | nothing raises; the exception is a *value* in the list | all finish — this is `Promise.allSettled` |
| `async with TaskGroup() as g:` | siblings are **cancelled**, you get an `ExceptionGroup` (`except*`) | cancelled — all-or-nothing |

For a batch of customer documents you almost always want the middle row: *collect everything,
then triage the failures.* Lesson 3 runs all three.

## 4. Bounded concurrency: the Semaphore and the worker pool

A semaphore is a counter of free slots. `async with sem:` takes a slot and gives it back — even
if the body raises:

```python
sem = asyncio.Semaphore(10)


async def limited(url: str):
    async with sem:  # at most 10 bodies are in here at once
        return await fetch(url)


results = await asyncio.gather(*(limited(u) for u in urls))
```

Creating 1,000 tasks is cheap — a parked task costs only a few kilobytes. The semaphore decides how
many are *doing the expensive thing* at once:

```mermaid
flowchart LR
    D["1,000 documents<br/>in a list"] --> T["1,000 tasks<br/>cheap: most are just parked"]
    T --> S{"Semaphore N<br/>free slot?"}
    S -->|"wait"| S
    S -->|"yes"| C["the expensive call<br/>rate limit · retry · timeout"]
    C --> R["Settled: value or error<br/>stored at its own index"]
    R --> O["result list<br/>in input order"]
```

**Exercises 3 and 4** build this: `gather_limited` (the semaphore + order guarantee) and `fetch_all`
(an HTTP fan-out that never lets one bad URL sink the batch).

> [!TIP]
> Pass `gather_limited` *factories* (`lambda: fetch(url)`), not ready-made coroutines. A coroutine
> that is created but never started triggers a "was never awaited" warning when the batch aborts.
> A factory creates it only once there is a free slot.

## 5. Timeouts and cancellation

**Every network call needs a deadline.** Without one, a single stuck connection holds a worker
forever and a whole batch stalls at 999/1000. There are two layers:

| Layer | What it limits | Tool |
|---|---|---|
| per phase | connect, read, write, pool wait — each separately | `httpx.Timeout(30.0, connect=3.0)` |
| whole operation | the total wall-clock time of a block | `async with asyncio.timeout(30):` |

A server that dribbles one byte every four seconds never trips a 5 s *read* timeout, which is why
the second layer exists.

```python
try:
    async with asyncio.timeout(30):  # Python 3.11+
        reply = await call_the_slow_thing()
except TimeoutError:
    ...  # the awaited work was CANCELLED, not abandoned
```

Cancellation is **cooperative**: the deadline injects `CancelledError` at the task's current
`await`, so `finally:` blocks run and connections close. Two rules follow:

1. **Never swallow `CancelledError`.** It is a `BaseException`, so `except Exception` correctly
   lets it through. A bare `except:` would break your ability to stop a task.
2. **Distinguish *your* deadline from someone else's `TimeoutError`.** `asyncio.timeout(...)` as `cm`
   gives you `cm.expired()`. **Exercise 6** (`with_timeout`) is about exactly this.

## 6. Retries: backoff, jitter and `Retry-After`

Retrying is how you survive the normal turbulence of the internet — and how you make an outage
worse if you do it badly. First decide **what** is worth retrying:

```mermaid
flowchart TD
    A["a call failed"] --> B{"what kind of failure?"}
    B -->|"network error or timeout"| Y["transient: retry"]
    B -->|"408 · 409 · 429"| Y
    B -->|"500 · 502 · 503 · 504 · 529"| Y
    B -->|"400 · 401 · 403 · 404 · 422"| N["permanent: do NOT retry<br/>fix the request"]
    B -->|"KeyError in your own code"| N2["a bug: do NOT retry<br/>fail loudly"]
    Y --> C{"attempts left?"}
    C -->|"no"| F["raise the last error unchanged"]
    C -->|"yes"| H{"Retry-After header?"}
    H -->|"yes"| W1["wait max of jitter and Retry-After"]
    H -->|"no"| W2["wait random 0 to min of cap and base times 2 to the n"]
    W1 --> A2["try again"]
    W2 --> A2
```

Then decide **how long to wait**. Three options, same five failures:

![Backoff schedules](assets/m04-backoff-schedule.svg)

1. **Retry at once**: every client hammers the struggling server immediately, which keeps it struggling.
2. **Exponential** (`1, 2, 4, 8, 16 s`): gives the server room to recover. But 1,000 clients that failed together *retry together*, in a synchronised wave.
3. **Exponential + full jitter**: wait a *random* time between `0` and the ceiling. The herd spreads out. This is the default to reach for.

```
ceiling = min(max_delay, base_delay * 2**n)      # n = 0 for the first retry
wait    = random() * ceiling                      # "full jitter"
```

And when the server tells you how long to wait, believe it:

![A 429 handled properly](assets/m04-retry-after.svg)

1. The worker sends its request.
2. `429 Too Many Requests` with `Retry-After: 2` — a transient error, worth retrying.
3. Wait `max(jitter, 2 s)`. The task parks; every other worker keeps going.
4. The timer fires and the worker wakes up.
5. Attempt two, a polite distance later.
6. `200 OK` — return the value. (A `400` would never have been retried.)

### The hand-written version (about 8 lines)

```python
async def retry(fn, attempts=4, base=0.5, cap=30.0):
    for n in range(attempts):
        try:
            return await fn()
        except Exception:
            if n == attempts - 1:
                raise
            await asyncio.sleep(random.random() * min(cap, base * 2**n))
```

That is the idea. **Exercise 5** is the production version, and every extra rule is a lesson:
only retry *transient* errors, honour `Retry-After`, take `sleep` and `rng` as **arguments** (so a
test can assert the schedule instead of waiting through it), and let `CancelledError` pass.

### The library version

`tenacity` is installed, and it is what most codebases use. It also lets you inject `sleep`:

```python
from tenacity import AsyncRetrying, retry_if_exception, stop_after_attempt, wait_random_exponential

async for attempt in AsyncRetrying(
    stop=stop_after_attempt(5),
    wait=wait_random_exponential(multiplier=0.5, max=30),  # = exponential + full jitter
    retry=retry_if_exception(is_transient),
    reraise=True,  # raise the real error, not RetryError
):
    with attempt:
        result = await call()
```

(Or `@retry(...)` as a decorator on an `async def`.) Write it by hand once so the library is not magic.

> [!WARNING]
> **Retries are only safe on idempotent operations** — doing it twice has the same effect as once.
> `GET`, `PUT` and `DELETE` are; a `POST /payments` is not, unless the API supports an idempotency
> key. An LLM call is safe to repeat *correctness-wise*, but not free: a client timeout does not
> necessarily stop the server from generating (and billing) the reply.

## 7. Rate limits and the 1,000-document job

LLM APIs meter you three different ways, and **only one is solved by a semaphore**:

| Limit | What it caps | Fix |
|---|---|---|
| concurrency | requests in flight at once | `Semaphore(n)` |
| requests per minute (RPM) | calls started per minute — *fast* calls beat a concurrency cap | `RateLimiter` (**Exercise 7**) |
| tokens per minute (TPM) | input + output tokens per minute — a few huge documents can use it up | smaller batches, trimmed inputs, estimated token budgets |

When you exceed one, you get a `429` and usually a `retry-after` header (the response headers
also report your remaining quota — see the API docs for the exact `anthropic-ratelimit-*` names).

The finished fan-out worker is the layers from this module, stacked:

![The resilience stack](assets/m04-resilience-stack.svg)

1. One shared client with a connection pool at the bottom.
2. A timeout, so one stuck connection cannot stall a worker forever.
3. A rate limiter, which paces *every attempt*, retries included.
4. Retries with backoff and jitter absorb the 429s and 5xx that still slip through.
5. A semaphore caps concurrency.
6. `batch_map` turns each failure into data so one bad document cannot abort the run.
7. The job: every document processed, results lined up with the input.

**Exercise 8** (`batch_map`) assembles it, and **lesson 5** runs it against the *real* async
Anthropic client over a fake network: unbounded `gather` loses 988 of 1,000 documents, a plain
`Semaphore(10)` loses none, and a slightly-too-eager `Semaphore(16)` plus backoff still finishes.

```python
client = anthropic.AsyncAnthropic()  # same API as module 07, with `await`; share ONE per process
reply = await client.messages.create(model=MODEL, max_tokens=1024, messages=[...])
```

> [!IMPORTANT]
> **"But module 07 said not to write a retry loop around `messages.create`."** For a *single call*
> that still holds: the SDK already retries 408/409/429/5xx and network errors (`max_retries=2`,
> tunable on the client). What changes at fan-out scale: (a) your retries are *uncoordinated* — 50
> workers each retry on their own while a pacing limiter would stop you causing the 429s in the
> first place; (b) **your other HTTP calls** (the customer's CRM, a document store) get **no**
> retries from `httpx` at all; (c) you want one place that counts retries and reports them.
> Use the SDK's retries *and* your own pacing — don't stack two retry loops on the same call.

For bulk work nobody is waiting on (overnight summaries, back-fills), also look at the Message
Batches API — built for exactly that, usually cheaper (check the docs for current terms).

## 8. Testing async code without waiting

Production retry code sleeps. Tests must not. The trick is the habit this module drills:
**time and randomness are arguments.**

```python
class FakeTime:
    def __init__(self):
        self.sleeps = []

    async def sleep(self, seconds):
        self.sleeps.append(seconds)  # record, don't wait


async def test_backoff_doubles():
    time = FakeTime()
    await retry_async(flaky, attempts=4, base_delay=0.5, sleep=time.sleep, rng=lambda: 1.0)
    assert time.sleeps == [0.5, 1.0, 2.0]  # a schedule becomes a list you can assert on
```

`pytest-asyncio` is configured in `auto` mode, so an async test is just `async def test_...` — no
decorators. Module 05 turns this into a full toolbox (fixtures, parametrize, fakes for Claude).

## 9. Things that changed (so old tutorials will mislead you)

> [!WARNING]
> Async Python changed a lot between 3.6 and 3.12. Code you copy may use the old spellings.

| Old habit | Now |
|---|---|
| `asyncio.get_event_loop().run_until_complete(main())` | `asyncio.run(main())` |
| `asyncio.wait_for(coro, 5)` for everything | `async with asyncio.timeout(5):` wraps a whole block (3.11+); `wait_for` is still fine for one awaitable |
| `asyncio.TimeoutError` | an alias of the built-in `TimeoutError` since 3.11 — catch `TimeoutError` |
| `asyncio.ensure_future(...)` / `loop.create_task(...)` and forgetting it | `asyncio.create_task(...)`, **keep the reference**, or use `TaskGroup` |
| `requests.get(...)` inside `async def` | blocks the loop. `httpx.AsyncClient`, or `await asyncio.to_thread(...)` |
| `@asyncio.coroutine` + `yield from` | removed. Just `async def` / `await` |
| `requests` with no timeout | `httpx` defaults to 5 s — and **never** pass `timeout=None` on purpose |

**Common traps**, in the order they will bite you:

1. **Forgetting `await`** — you get a coroutine object (and a "never awaited" warning) instead of a value.
2. **A blocking call in async code** — one `time.sleep` stalls every task.
3. **`gather` over everything** — no concurrency cap, so you cause the 429s you then have to retry.
4. **Swallowing `CancelledError`** — `except BaseException:` or a bare `except:` makes a task unstoppable.
5. **One client per request** — create it once, share it, close it (`async with` or `await client.aclose()`).
6. **Retrying a permanent error or a bug** — burns quota and hides the real failure.
7. **Seconds vs milliseconds** — `asyncio.sleep(500)` sleeps for eight minutes.

---

## 🧪 Run the lessons

Each lesson runs **offline** over a fake network. Run them in order and read the output.

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python modules/04_http_and_async/lesson_01_httpx_basics.py` | status vs network failures, query strings, timeouts |
| 2 | `uv run python modules/04_http_and_async/lesson_02_async_mental_model.py` | lazy coroutines, sequential vs `gather` timings, a heartbeat frozen by `time.sleep` |
| 3 | `uv run python modules/04_http_and_async/lesson_03_gather_and_semaphore.py` | result order, the three failure modes, peak concurrency, cancellation |
| 4 | `uv run python modules/04_http_and_async/lesson_04_timeouts_and_retries.py` | `asyncio.timeout`, a jittered backoff table, `tenacity`, `Retry-After` |
| 5 | `uv run python modules/04_http_and_async/lesson_05_fan_out_1000_documents.py` | the real async SDK client fanning out 1,000 documents three ways |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Each function is a stub that raises `NotImplementedError`.
The helpers (`HttpFailure`, `Settled`, `is_transient`, ...) are given complete. Work top to bottom:

```bash
uv run academy test 4        # stops at the first failure, with a readable message
```

| # | Function | Teaches |
|---|---|---|
| 1 | `get_json` | sync `httpx`: params, `is_success`, `Retry-After`, letting network errors through |
| 2 | `aget_json` | the same call with `await` |
| 3 | `gather_limited` | `Semaphore` + `gather`; input-order results; factories not coroutines |
| 4 | `fetch_all` | `allSettled` semantics: one bad URL never sinks the batch |
| 5 | `retry_async` | backoff + full jitter, `Retry-After`, injected `sleep`/`rng`, never swallow cancellation |
| 6 | `with_timeout` | `asyncio.timeout`, cleanup on cancel, `cm.expired()` |
| 7 | `RateLimiter` | requests-per-second pacing with an injected `clock`; atomic slot reservation |
| 8 | `batch_map` | everything at once: bounded, paced, retried, ordered, never aborting |

> [!TIP]
> Notice that no test sleeps, and none touches the network. `FakeTime` records `sleep()` calls, and
> `httpx.MockTransport` plays the server. Read the top of
> [`test_exercises.py`](test_exercises.py): those two helpers are how you will test customer code.

When you are done (or truly stuck), compare with [`solutions.py`](solutions.py).
`make solutions` proves the reference answers pass every test.

## ✅ Checkpoint — can you answer these without looking?

<details>
<summary><b>1.</b> In JavaScript <code>fetchDoc(url)</code> starts the request immediately. What does <code>fetch_doc(url)</code> do in Python, and what is wrong with <code>results = [fetch_doc(u) for u in urls]</code>?</summary>

It returns a **coroutine object** and runs nothing. `results` is a list of un-run recipes (and Python
warns "coroutine was never awaited"). You need `await asyncio.gather(*(fetch_doc(u) for u in urls))`.
</details>

<details>
<summary><b>2.</b> You <code>gather</code> 1,000 Claude calls and 700 come back as 429. What do you change?</summary>

Stop causing them: cap in-flight work with a `Semaphore` (and a rate limiter if the limit is per
minute). Then absorb the rest: retry **transient** errors with exponential backoff + jitter, honour
`Retry-After`, and collect failures per item (`return_exceptions=True` / `Settled`) so the job finishes.
</details>

<details>
<summary><b>3.</b> Why add random jitter to a backoff schedule?</summary>

Without it, clients that failed together retry together, in synchronised waves that keep knocking
the server over (a "thundering herd"). Random waits spread the retries out.
</details>

<details>
<summary><b>4.</b> Why is <code>except Exception</code> in a retry loop correct, and <code>except BaseException</code> a bug?</summary>

`asyncio.CancelledError` is a `BaseException`. Catching it means a cancelled or timed-out task keeps
running (and retrying), so you can no longer stop it. `except Exception` lets cancellation through.
</details>

<details>
<summary><b>5.</b> The API allows 60 requests per minute. You use <code>Semaphore(10)</code> and each call takes 0.2 s. Are you safe?</summary>

No. 10 in flight × 5 calls per second each = up to 50 requests per **second** = 3,000 per minute.
A concurrency cap is not a rate limit; you need a `RateLimiter` paced at 1 request per second.
</details>

<details>
<summary><b>6.</b> How do you unit-test "the third retry waits about 2 seconds" without waiting 2 seconds?</summary>

Make `sleep` (and `rng`) parameters. Production passes `asyncio.sleep` and `random.random`; the test
passes a fake that appends to a list, then asserts on the list.
</details>

## 🧭 FDE field notes

- **Start small and measure.** Begin at concurrency 5–10, watch the 429 rate, raise it until 429s
  appear, then back off ~30%. The right number is a property of *this customer's* plan, not a constant.
- **Log every retry** (attempt, wait, status) and report the **retry rate** at the end of a batch.
  A rising retry rate is the earliest sign of a quota problem — and the number a customer's IT team will ask for.
- **Make batch jobs resumable.** Write each result as it completes (a file or table keyed by document id). When item 997 of 1,000 crashes at 3 a.m., you restart and redo three items, not a thousand. Module 06's idempotent loads are the other half of this.
- **The customer's own API is usually the weak link**, not Claude. Ask for *their* rate limits before you
  run anything at volume, and use the same semaphore + backoff on their endpoints.
- **Always set a timeout, everywhere.** `timeout=None` is how a Friday-evening job hangs until Monday.
- **Do the arithmetic out loud**: `ceil(docs / concurrency) × latency`. "40,000 tickets, 3 s each, 20 at a time ≈ 100 minutes" sets expectations, and it is the first thing a customer will ask.

## ➡ Next

[Module 05 · Testing with pytest](../05_testing/README.md) — you just wrote code that depends on
time, randomness and the network, and tested it with fakes. Module 05 turns that habit into a
full toolbox: fixtures, parametrize, monkeypatch, golden files, and the test pyramid for LLM apps.
