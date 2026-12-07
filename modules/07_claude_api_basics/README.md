# Module 07 · Claude API basics

> **Phase:** LLM  ·  **Time:** ~6 h  ·  **Needs:** modules 02–05 (types, errors, HTTP, tests)  ·  **API key:** not required (offline mode)
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline. ✅ The tests are your progress bar.

## 🎯 By the end of this module you can

- explain, on a whiteboard, what happens during one `messages.create()` call
- read a response without crashing on it (content **blocks**, `stop_reason`, `usage`)
- build a multi-turn chat and say *why* it needs you to keep the history
- stream a reply and know when you must
- handle API failures with the SDK's typed errors instead of `except Exception`
- turn a `usage` object into dollars — the first question every customer asks

> [!NOTE]
> **Why an FDE cares:** this is the layer you will debug at 6 pm on a customer call. "It cut off
> mid-sentence" is `stop_reason == "max_tokens"`. "It forgot what I said" is a missing history list.
> "The bill is huge" is an un-cached system prompt re-sent 50,000 times. Knowing the *mechanics*
> is what makes you the person who can fix it live.

---

## 1. The big picture

The Claude API is **plain request/response over HTTPS**. You send a list of messages, you get one
message back. Watch one full round trip (it loops):

![One API call, end to end](assets/m07-one-api-call.svg)

1. Your code sends **one** request: a `model`, a `max_tokens` limit, and the `messages` list.
2. Claude reads the **whole** list from the top — it has no memory of earlier calls.
3. It generates the reply.
4. You get back a **list of content blocks**, a `stop_reason`, and a `usage` count.
5. Your job: check `stop_reason` first, then read the blocks you care about.

> [!TIP]
> **TypeScript analogy.** `client.messages.create(...)` is an `await fetch(...)` whose JSON body is
> already parsed into typed objects. `block.type == "text"` is a discriminated-union check
> (`block.type === "text"` in TS). In Python the SDK call is *synchronous* by default; module 04
> covers the `async` version.

## 2. Anatomy of a request

```python
reply = client.messages.create(
    model="claude-opus-5-5",  # which model
    max_tokens=1024,  # CEILING on the reply length (not a target)
    system="You are terse.",  # optional: standing instructions (NOT inside `messages`)
    messages=[  # the conversation so far
        {"role": "user", "content": "Capital of France?"},
    ],
)
```

| Field | What it is | Gotcha |
|---|---|---|
| `model` | Model ID string | Use the exact ID. Never invent a date suffix. |
| `max_tokens` | Hard cap on output tokens | Too small → the answer is **cut off** (`stop_reason == "max_tokens"`). Don't lowball. |
| `system` | Standing instructions | Separate from `messages`. Leave the key **out** when you have none — don't send `None`. |
| `messages` | Alternating `user` / `assistant` turns | Must start with `user`. You own this list. |

**Which model?** (prices are $ per million tokens; they change — check the docs before quoting a customer)

| Model | ID | Input | Output | Reach for it when |
|---|---|---|---|---|
| Opus 5.5 | `claude-opus-5-5` | $4 | $20 | the default: hardest reasoning, agents, quality matters most |
| Sonnet 5.5 | `claude-sonnet-5-5` | $2 | $10 | high-volume production where cost matters |
| Haiku 5.5 | `claude-haiku-5-5` | $0.10 | $0.50 | classification, routing, simple extraction at scale |

## 3. Anatomy of a response

```mermaid
flowchart TD
    M["Message"] --> C["content: a LIST of blocks"]
    M --> S["stop_reason: why it stopped"]
    M --> U["usage: token counts"]
    C --> T["text block<br/>has .text"]
    C --> TH["thinking block<br/>has .thinking"]
    C --> TU["tool_use block<br/>has .name .input .id"]
    U --> UI["input_tokens"]
    U --> UO["output_tokens"]
    U --> UC["cache_read / cache_creation<br/>(module 12)"]
```

The classic first-week bug:

```python
reply.content[0].text  # ❌ crashes when block 0 is a thinking or tool_use block
extract_text(reply)  # ✅ joins every block whose .type == "text"
```

> [!WARNING]
> Current Claude models think before answering (adaptive thinking), so a response often starts with
> a `thinking` block. Code that assumes `content[0]` is text works in the demo and breaks in
> production. **Exercise 1** fixes this for good.

## 4. `stop_reason` — the router for your code

Always look at *why* the model stopped before you trust the text.

```mermaid
flowchart LR
    R(["reply arrives"]) --> Q{"stop_reason?"}
    Q -->|end_turn| OK["✅ done: use the text"]
    Q -->|stop_sequence| OK
    Q -->|max_tokens| TR["⚠️ cut off: raise max_tokens<br/>or stream"]
    Q -->|tool_use| TL["🔧 run the tool(s), send results back<br/>(module 09)"]
    Q -->|pause_turn| RS["⏯ send the reply back to continue"]
    Q -->|refusal| RF["🚫 safety decline: don't retry blindly,<br/>show a helpful message"]
```

**Exercise 2** turns this diagram into code.

## 5. Conversations: *you* are the memory

The API is stateless. To "continue a chat" you send the **entire history again**, plus the new
message. Watch the list grow (this is also why long chats cost more per turn):

![The history grows on every call](assets/m07-history-grows.svg)

```python
history.append({"role": "user", "content": text})
reply = client.messages.create(model=MODEL, max_tokens=1024, messages=history)
history.append({"role": "assistant", "content": extract_text(reply)})
```

> [!IMPORTANT]
> If the call **fails**, remove the user message you just appended. Otherwise the next call sends
> two `user` turns in a row. This one-line rollback separates a demo from something that survives
> a flaky network. It is part of **Exercise 4**.

## 6. Streaming

Without streaming, the user stares at a spinner until the *whole* answer exists. With streaming,
the first words appear almost immediately — and long outputs no longer risk HTTP timeouts.

![Streaming events](assets/m07-streaming-events.svg)

```python
with client.messages.stream(model=MODEL, max_tokens=1024, messages=[...]) as stream:
    for piece in stream.text_stream:  # just the text
        print(piece, end="", flush=True)
    final = stream.get_final_message()  # the complete Message, with usage and stop_reason
```

**Rule of thumb:** stream anything a human watches, and anything with a large `max_tokens`.

## 7. Errors: what the SDK retries, what you handle

The SDK already retries the failures that retrying can fix — **2 times by default, with backoff**.
You do **not** write a retry loop around `messages.create`.

![Error routing](assets/m07-error-routing.svg)

| Status | Meaning | SDK retries? | You should |
|---|---|---|---|
| 400 | your request is malformed | no | fix the bug; log the message |
| 401 | bad / missing credentials | no | check the key; an old exported key overrides a new login |
| 403 | key lacks permission | no | check workspace / org permissions |
| 404 | wrong model ID or endpoint | no | fix the string |
| 429 | rate limited | **yes** | if it persists, queue and slow down |
| 5xx / 529 | server trouble / overloaded | **yes** | show "try again"; alert if sustained |
| network | connection dropped / timed out | **yes** | same as 5xx |

The exception classes form a family tree. **Catch the most specific class first** — a subclass
caught after its parent is never reached:

```mermaid
graph TD
    A["AnthropicError"] --> B["APIError"]
    B --> C["APIConnectionError"]
    C --> D["APITimeoutError"]
    B --> E["APIStatusError"]
    E --> F["BadRequestError · 400"]
    E --> G["AuthenticationError · 401"]
    E --> H["PermissionDeniedError · 403"]
    E --> I["NotFoundError · 404"]
    E --> J["RateLimitError · 429"]
    E --> K["InternalServerError · 5xx"]
    K --> L["OverloadedError · 529"]
```

> [!TIP]
> `except Exception` hides your own bugs (a `KeyError` in *your* code is not an API outage).
> **Exercise 7** has you re-raise anything that is not an Anthropic error, on purpose.

## 8. What does it cost?

```
cost = ( input_tokens × input_price  +  output_tokens × output_price ) / 1,000,000
```

Cached input is billed at a small fraction of the normal input price (5-10% depending on the
model; this module uses a round 10%, and [module 12](../12_production_llm/README.md) has the per-model numbers),
and writing to the cache costs about 125%. Module 12 shows how to use that. Rough feel for Opus 5.5 ($4 in / $20 out per million):

| Call | Input | Output | Cost |
|---|---|---|---|
| short question | 200 | 100 | ≈ $0.003 |
| support ticket + answer | 2,000 | 500 | ≈ $0.018 |
| 50-page doc summary | 40,000 | 1,000 | ≈ $0.18 |

At 100,000 calls a day, "≈ $0.018" is **$1,800/day**. This is the arithmetic you do *before* the
customer asks. **Exercise 5** builds the calculator.

## 9. Things that changed (so old tutorials will mislead you)

> [!WARNING]
> Many blog posts and Stack Overflow answers predate these. If code you copy contains any of
> them, it will fail on current models.

| Old habit | Now |
|---|---|
| `temperature=0.2`, `top_p`, `top_k` | **Removed** — not even parameters of `create()` any more. Steer with the prompt, `output_config={"effort": ...}`, or structured outputs (module 08). |
| Assistant "prefill" (start the assistant message to force a format) | **Removed** (returns 400). Use structured outputs or a system-prompt instruction. |
| `thinking={"type": "enabled", "budget_tokens": N}` | **Removed** on current models; use `thinking={"type": "adaptive"}` (or omit it) and tune `effort`. |
| `reply.content[0].text` | Use `extract_text()` — block 0 may be thinking. |
| Writing your own retry loop | The SDK retries 429/5xx/network for you. |

---

## 🧪 Run the lessons

Each lesson is a script that runs **offline** (hand-written example responses with the real
response *shape*) or **live** (if you have API credentials). Run them in order and read the output.

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python modules/07_claude_api_basics/lesson_01_hello_claude.py` | a full `Message` object, taken apart |
| 2 | `uv run python modules/07_claude_api_basics/lesson_02_conversation.py` | the history list growing turn by turn |
| 3 | `uv run python modules/07_claude_api_basics/lesson_03_streaming.py` | text arriving in pieces |
| 4 | `uv run python modules/07_claude_api_basics/lesson_04_errors_and_cost.py` | the real SDK retrying a 429 over a fake network |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Each function is a stub that raises `NotImplementedError`.
Implement them top to bottom, running the tests as you go:

```bash
uv run academy test 7        # stops at the first failure, with a readable message
```

| # | Function | Teaches |
|---|---|---|
| 1 | `extract_text` | content blocks are a list; never trust `content[0]` |
| 2 | `next_action` | `stop_reason` as a router |
| 3 | `ask` | one call; leaving `system` out when there isn't one |
| 4 | `Conversation` | statelessness; history; rollback on failure |
| 5 | `cost_usd` | usage → dollars, including cache tokens |
| 6 | `stream_text` | the streaming context manager |
| 7 | `classify_error` | typed exceptions; subclass-before-parent ordering |

> [!TIP]
> The tests use a **fake client** (`FakeAnthropic`), so they are instant, free, and identical on
> every run. Reading [`src/academy/fakes.py`](../../src/academy/fakes.py) once is worth 20 minutes —
> it is also how you'll test real customer code.

When you are done (or truly stuck), compare with [`solutions.py`](solutions.py).
`make solutions` proves the reference answers pass every test.

## ✅ Checkpoint — can you answer these without looking?

<details>
<summary><b>1.</b> A user says "it forgot what I said two messages ago." Where do you look first?</summary>

At the `messages` list you send. The API remembers nothing; if the earlier turns aren't in the
list for *this* call, Claude cannot know them. (Or the history was trimmed/rolled back wrongly.)
</details>

<details>
<summary><b>2.</b> An answer ends mid-sentence. What happened, and what are two fixes?</summary>

`stop_reason == "max_tokens"`: the output hit your ceiling. Raise `max_tokens`, and/or stream (large
limits need streaming to avoid timeouts). Also check that thinking tokens are not eating the budget.
</details>

<details>
<summary><b>3.</b> Why shouldn't you wrap <code>messages.create</code> in your own retry loop?</summary>

The SDK already retries 408/409/429/5xx and network errors with backoff (`max_retries=2`). A second
loop multiplies retries (3 × 3 attempts), hammers a struggling API, and still can't fix a 400.
</details>

<details>
<summary><b>4.</b> Why catch <code>RateLimitError</code> and <code>APIStatusError</code> in that order?</summary>

`RateLimitError` is a subclass of `APIStatusError`. Python takes the first matching `except`, so the
general class listed first would swallow the specific one and your rate-limit handling never runs.
</details>

<details>
<summary><b>5.</b> A customer sends 2,000 input + 500 output tokens per call, 50,000 calls/day on Opus 5.5. Daily cost?</summary>

Per call: 2,000 × $4/M + 500 × $20/M = $0.008 + $0.010 = **$0.018**. × 50,000 = **$900/day**
(~$27k/month). That number is why module 12 exists.
</details>

## 🧭 FDE field notes

- **Reproduce with the raw response.** When a customer says "the AI is wrong," ask for the `Message`
  (or its `_request_id`) — `stop_reason`, `usage`, and the blocks explain most "weird" behaviour.
- **Log `usage` on every call** from day one. Cost questions arrive earlier than you expect.
- **Never hard-code a key.** Credentials come from the environment (`ANTHROPIC_API_KEY`, or the
  browser sign-in). If a customer pastes a key in chat, tell them to rotate it.
- **Their network is not yours.** Corporate proxies and gateways exist: `ANTHROPIC_BASE_URL` and
  an `APIConnectionError` are your first suspects on a "can't connect" call.
- **Say "it depends on max_tokens" less, and `stop_reason` more.** Precise vocabulary builds trust.

## ➡ Next

[Module 08 · Prompting & structured output](../08_prompting_and_structured_output/README.md) — how
to make Claude return data your code can rely on, instead of prose you have to parse.
