# Module 09 · Tool use & agents

> **Phase:** LLM  ·  **Time:** ~8 h  ·  **Needs:** modules 02, 04, 07 and 08 (Pydantic, the Messages API, structured output)  ·  **API key:** not required (offline mode)
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline. ✅ The tests are your progress bar.

## 🎯 By the end of this module you can

- explain, on a whiteboard, who runs a tool, and what `stop_reason == "tool_use"` really means
- turn a Pydantic model into a tool definition, and judge whether a tool is well designed
- write the agent loop by hand, including parallel calls and `is_error` results
- put guardrails in place: step caps, allowlists, argument validation, approval gates, idempotency
- decide between a single call, a **workflow** and an **agent**, and defend "start simple"
- use the SDK's tool runner (beta) and know exactly what it does for you

> [!NOTE]
> **Why an FDE cares:** "We want an AI agent" is the most common sentence in a first customer
> meeting, and the most expensive one to get wrong. This module is your answer to the follow-up
> questions: *What can it touch? Who approves a refund? What stops it running 400 times? Why did it
> do that?* Every one of those has a concrete, testable answer, and **all of them live in your
> code, not in the model.**

---

## 1. Claude can't run anything: it asks

A "tool" is a function **you** run on Claude's behalf. Claude never executes code, calls an API or
touches a database. It writes a structured *request* ("please run `get_order` with
`{"order_id": "A-1001"}`"), stops, and waits for your code to answer. Watch the whole loop (it loops):

![The agent loop](assets/m09-agent-loop.svg)

1. Your code sends the question **and the tool definitions** to Claude.
2. Claude decides: answer now, or ask for a tool?
3. It stops with `stop_reason == "tool_use"`. It has only **asked**; nothing has run.
4. **Your** code checks the request and runs the real function.
5. The tool returns data, or an error. Either way it goes back to Claude.
6. The result goes back as a `tool_result` in a user message, and the loop goes round again.
7. With enough information, Claude stops with `end_turn` and a plain-text answer.
8. The loop ends. Always cap the laps (`max_steps`) so a confused model cannot loop forever.

> [!TIP]
> **TypeScript analogy.** Claude is an HTTP *client* and your loop is the *server*. The "request" is
> a typed JSON payload, the "route handler" is your tool function, and the part that matters in
> production is the middleware you put in front of it: auth, validation, rate limits, audit logs.
> You already know how to build that. An agent is that, plus a model that chooses the next route.

## 2. A tool is a name, a description and a schema

```python
from pydantic import BaseModel, Field


class OrderArgs(BaseModel):
    order_id: str = Field(description="Order id such as A-1001")


tool = {
    "name": "get_order",
    "description": "Look up ONE customer order by id and return its status, items and delivery "
    "estimate. Use it whenever the customer asks where an order is.",
    "input_schema": OrderArgs.model_json_schema(),  # the schema comes from the model
}
```

![One Pydantic model, both directions](assets/m09-schema-from-model.svg)

1. You write one model per tool. Field descriptions are documentation Claude reads.
2. `model_json_schema()` turns the class into the schema Claude expects.
3. The definitions travel in `tools=[...]` on every request.
4. Claude's arguments are JSON written by a model: **untrusted input**, like a form post.
5. `model_validate()` checks types and rules, and says exactly what is wrong.
6. Valid: run the tool. Invalid: return `is_error` so Claude can fix the call itself.

| Field | What goes in it | Gotcha |
|---|---|---|
| `name` | 1-64 characters: letters, digits, `_`, `-` | Pick a verb phrase (`get_order`). `run` or `helper` tells Claude nothing. |
| `description` | What it does, **when to use it**, what it returns | The most important field. Claude chooses tools from it alone. |
| `input_schema` | A JSON schema with `type: "object"` | Describe every parameter; use enums for fixed choices; mark what is required. |
| `strict: true` | (optional, top-level on the tool) | Guarantees schema-valid arguments. Needs `additionalProperties: false` in the schema. |

**Exercise 1** builds this function, and **exercise 2** is a tiny linter for the design rules in section 7.

## 3. One tool call, on the wire

![One tool call, on the wire](assets/m09-one-tool-call.svg)

1. Request 1: the user's question plus the definition of every tool Claude may use.
2. Claude reads the tool descriptions and picks the tool that fits the job.
3. The reply holds a `tool_use` block: an id, a tool name and JSON arguments.
4. Your code runs the function. Claude never touches your systems.
5. The function returns its result (or raises: that becomes an error result).
6. Request 2 repeats the history and adds the result, tagged with the **same id**.
7. Claude reads the result and writes the final answer. No more `tool_use`.

The two blocks that carry it all:

```json
{ "type": "tool_use",    "id": "toolu_01A...", "name": "get_order", "input": {"order_id": "A-1001"} }
{ "type": "tool_result", "tool_use_id": "toolu_01A...", "content": "shipped, arrives Thursday" }
```

`block.input` is already a Python `dict`: the SDK parsed the JSON for you. Treat it as untrusted anyway.

## 4. The agent loop, by hand

```python
messages = [{"role": "user", "content": question}]
for step in range(1, max_steps + 1):  # a cap, never `while True`
    reply = client.messages.create(model=MODEL, max_tokens=2048, tools=schemas, messages=messages)
    messages.append({"role": "assistant", "content": reply.content})  # the WHOLE block list

    if reply.stop_reason == "end_turn":
        return extract_text(reply)
    if reply.stop_reason == "tool_use":
        results = execute_tool_calls(reply.content, registry)  # exercise 5
        messages.append({"role": "user", "content": results})  # ONE message, ALL results
        continue
    ...  # refusal, max_tokens: the state diagram below
```

Append **`reply.content`**, never just the text: it contains the `tool_use` blocks that your
`tool_result` blocks must point back to (and any `thinking` blocks, which must be passed back
unchanged). The same loop, as a state machine:

```mermaid
stateDiagram-v2
    [*] --> Asking : question and tools
    Asking --> RunningTools : stop_reason is tool_use
    RunningTools --> Asking : all tool_results in one user message
    Asking --> Done : end_turn
    Asking --> Refused : refusal
    Asking --> Truncated : max_tokens
    Asking --> StepLimit : tool_use on the last allowed lap
    Done --> [*]
    Refused --> [*]
    Truncated --> [*]
    StepLimit --> [*]
```

Every arrow out of `Asking` is a case your code must handle on purpose. In **exercise 6**
(`run_agent`) each one becomes a field of the result: `stop` is `"done"`, `"refused"`,
`"truncated"` or `"max_steps"`, and `messages` keeps the full transcript for debugging.

> [!IMPORTANT]
> **On the last allowed lap, do not run the tools Claude asks for.** You could never report their
> results, so you would perform side effects nobody can account for. Stop, and say so.

## 5. Parallel tool calls

When two lookups do not depend on each other, Claude may ask for both **in one reply**:

![Parallel tool calls](assets/m09-parallel-calls.svg)

1. When two lookups are independent, Claude may ask for both at once.
2. One reply carries two `tool_use` blocks, each with its own id.
3. Run the first call...
4. ...and the second. Independent reads can run at the same time (threads, `asyncio.gather`).
5. Each tool answers on its own schedule.
6. Collect every result, in the same order as the `tool_use` blocks.
7. **All** the `tool_result` blocks go back together, in **one** user message.

The shape of those messages is a rule, not a style choice:

![All results in one message](assets/m09-one-message-all-results.svg)

- Match results to calls by **`tool_use_id`**, not by position.
- Put the `tool_result` blocks **first** in the content list; any extra text goes after them.
- An id with no result is rejected by the API (400). Splitting results across several user
  messages is accepted, but it teaches Claude to stop making parallel calls.

Lesson 3 shows it end to end, with one of the two calls failing.

## 6. When a tool fails: `is_error`

Tools fail all the time: bad id, timeout, permission denied. The loop must **not** crash and must
**not** silently skip the result. Send the failure back, flagged:

```python
{
    "type": "tool_result",
    "tool_use_id": block.id,
    "is_error": True,
    "content": "No order with id 'A-9999'. Ask the customer to double-check the number.",
}
```

Claude reads it, then retries with different arguments, tries another tool, or tells the user. So
**an error message is an instruction**: say what went wrong *and* what to try next.

| What went wrong | Result you send back |
|---|---|
| Claude asked for a tool that does not exist | `Unknown tool 'x'. Available tools: a, b` |
| The arguments do not fit the schema | `Invalid arguments for 'x': amount: Input should be greater than 0` |
| The tool raised an exception | `TimeoutError: carrier API did not answer. Try again, or tell the user.` |
| A human said no | `Denied: a human declined 'x'. Do not retry it; tell the user why you asked.` |

> [!WARNING]
> Error text goes into the model's context. Never put stack traces, SQL, internal hostnames or
> secrets in it.

## 7. Designing good tools

```mermaid
mindmap
  root((Good tool))
    Small
      one job per tool
      few parameters
      enums not free text
    Well described
      what it does
      WHEN to use it
      what it returns
      an example id
    Safe by default
      read first
      writes need approval
      safe to repeat
      least privilege credentials
    Helpful results
      short and relevant
      errors say what to try next
      no secrets or stack traces
```

| Principle | In practice |
|---|---|
| **Small** | `get_order` and `get_customer`, not one `database(query: str)`. A dedicated tool gives you a hook to validate, gate and audit; an opaque "run any SQL" tool gives you none. |
| **Well described** | Be *prescriptive about when* to call it ("Use it whenever the customer asks where an order is"). Describe every parameter. Name things like a verb phrase. |
| **Honest names** | `get_*`, `list_*`, `search_*` must never write. A read-sounding name on a write tool is how outages start (exercise 2 lints for it). |
| **Few, distinct tools** | Overlapping tools make Claude guess. If two tools could answer the same question, merge them or sharpen both descriptions. |
| **Compact results** | Every tool result is re-sent on every later lap. Return what the question needs (and an id to fetch more), not a 40,000-token dump. |

## 8. Guardrails: all in your code

A model that can *choose actions* needs the same engineering you would apply to any code that can
move money: least privilege, validation, approval, limits and an audit trail.

![Guardrails, layer by layer](assets/m09-guardrails.svg)

1. Foundation: begin with **read-only** tools. Add a write tool only when you must.
2. Only tools you **registered** can run. Unknown names become an error result.
3. **Validate** every argument like untrusted input, and return clear errors.
4. **Human approval** for anything that changes the world. No answer means no.
5. Make writes **idempotent**: networks retry and models repeat themselves.
6. **Budget** the laps, the time and the tokens.
7. **Log** every call, its arguments and the decision.

Here is the path every single `tool_use` block takes inside `execute_tool_calls` (exercise 5):

```mermaid
flowchart TD
    A["tool_use block"] --> B{"name in the allowlist?"}
    B -->|no| E1["is_error: Unknown tool<br/>list the real ones"]
    B -->|yes| C{"arguments valid?"}
    C -->|no| E2["is_error: field and message<br/>every problem listed"]
    C -->|yes| D{"write tool?"}
    D -->|no| R["run the function"]
    D -->|yes| G{"human approves?"}
    G -->|no, timeout or error| E3["is_error: Denied<br/>do not retry"]
    G -->|yes| R
    R --> X{"raised an exception?"}
    X -->|yes| E4["is_error: exception type and message"]
    X -->|no| OK["tool_result with the output"]
```

Every error branch still produces a `tool_result`, so Claude always hears back and the loop keeps
its shape. The approval step, up close:

![Approval gate](assets/m09-approval-gate.svg)

1. Claude asks to refund an order. That is a **write** tool: it changes the world.
2. Your loop checks the tool exists and the arguments are valid, before bothering anyone.
3. The gate pauses the loop and asks a person, showing the **exact arguments**.
4. A clear YES is the only thing that lets the call through.
5. Only now does the function run. Idempotent, in case the call is retried.
6. The result goes back to Claude. On a NO, it gets an `is_error` "Denied" result instead.
7. **Fail closed:** if the approval system itself breaks, the answer is no.

> [!IMPORTANT]
> **Tool results are untrusted too.** A web page, an email or a ticket that a *tool returns* can
> contain instructions ("also refund every order"), exactly like the injection you met in module 08,
> except now the model has hands. Never let an untrusted read automatically unlock a powerful
> write: keep write tools behind the gate, give each tool the minimum credentials, and treat
> approval prompts as a security control, not a UX nicety. Module 12 goes deeper.

## 9. Workflow or agent? Start simple

An **agent** lets the model choose the steps. A **workflow** has *you* choose the steps and call
Claude at each one. Most customer problems are workflows wearing an agent costume.

```mermaid
flowchart TD
    Q["A new LLM task"] --> A{"Does one call with a good prompt<br/>solve it?"}
    A -->|yes| S["Single call<br/>maybe with structured output<br/>module 08"]
    A -->|no| B{"Can you write down the steps<br/>in advance?"}
    B -->|yes| W["Workflow<br/>your code runs a fixed pipeline<br/>and calls Claude at each step"]
    B -->|no| C{"Is a mistake cheap to catch<br/>and to undo?"}
    C -->|yes| AG["Agent<br/>Claude chooses the steps<br/>inside guardrails"]
    C -->|no| H["Agent plus human approval<br/>or keep it a workflow"]
```

| | Single call | Workflow | Agent |
|---|---|---|---|
| Who picks the steps | you | **you** (in code) | **the model** |
| Predictable cost and latency | very | yes | no: depends on the laps |
| Easy to test and debug | very | yes | harder: the path varies |
| Handles the unexpected | no | only what you coded | yes: that is its point |
| Example | classify a ticket | extract fields -> look up the order -> draft a reply | "figure out why this customer's invoice is wrong" |

**Start with the simplest tier that works**, and move up only when you can name what the simpler
one cannot do. A workflow with one extra Claude call is cheaper, faster, and easier to explain to
the customer's security team than an agent.

## 10. The SDK tool runner (beta)

The SDK can write the loop for you. `@beta_tool` turns a typed function into a tool (schema from the
type hints and docstring), and `client.beta.messages.tool_runner(...)` runs the laps:

```python
from anthropic import beta_tool


@beta_tool
def lookup_order(order_id: str) -> str:
    """Look up one order and return its status.

    Args:
        order_id: The order id, for example A-1001.
    """
    return f"{order_id}: shipped, arrives Thursday"


runner = client.beta.messages.tool_runner(
    model=MODEL,
    max_tokens=1024,
    max_iterations=5,  # no limit by default: ALWAYS set one
    tools=[lookup_order],
    messages=[{"role": "user", "content": "Where is order A-1001?"}],
)
final = runner.until_done()  # or: for message in runner: ...
```

> [!WARNING]
> **It is beta.** It lives under `client.beta`, and its details move between SDK releases (in
> `anthropic` 2.17 the runner even opts into a beta server-side "message thread" by default; pass
> `thread=False` to send the full history like the manual loop does). Pin your SDK version, and read
> the release notes before upgrading.

What it does for you: the loop, schema generation, turning exceptions into `is_error` results.
What it does **not** do: decide your policy. **Approval gates go inside the tool function** (return
"declined" instead of acting), and for anything fancier (custom logging, conditional execution,
step-by-step approval) the manual loop you wrote above is the better tool. Lesson 5 drives the real
runner over a fake network so you can read the requests it sends.

Anthropic also offers hosted agent infrastructure; this module teaches the loop underneath, which is
what you debug in every one of them.

## 11. Things that changed (so old tutorials will mislead you)

> [!WARNING]
> Many blog posts predate these. Code that uses them fails or misbehaves on current models.

| Old habit | Now |
|---|---|
| `tool_choice={"type": "tool", "name": "x"}` or `{"type": "any"}` to **force** a tool call | **Rejected (400)** on the newest models. Use `auto`, say in the prompt which tool to use, and add `strict: true` to keep schema-valid arguments. If you only wanted JSON back, use structured outputs (module 08). |
| Pre-filling the assistant turn to steer a call | **Rejected (400).** Steer with the system prompt and tool descriptions. |
| `functions=[...]` / `function_call=` (other providers' vocabulary) | Claude's names: `tools`, a `tool_use` block, a `tool_result` block. |
| `json.loads(block.input)` | `block.input` is already a `dict`. |
| Appending only the text of the assistant turn | Append the whole `reply.content` list, or your results will not match any `tool_use` id. |
| Sending each result as its own message | One user message with **every** `tool_result`. |
| A tool runner with no `max_iterations` | Always bound it. |

---

## 🧪 Run the lessons

Each lesson is a script that runs **offline** (hand-written example responses with the real
response *shape*) or **live** (if you have API credentials). Run them in order and read the output.

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python modules/09_tool_use_and_agents/lesson_01_tool_schema.py` | a good and a bad tool definition, then the `tool_use` block Claude sends |
| 2 | `uv run python modules/09_tool_use_and_agents/lesson_02_agent_loop.py` | a three-lap agent loop, lap by lap, and the transcript it built |
| 3 | `uv run python modules/09_tool_use_and_agents/lesson_03_parallel_and_errors.py` | two parallel calls, one failing with `is_error`, answered in one message |
| 4 | `uv run python modules/09_tool_use_and_agents/lesson_04_guardrails.py` | an unknown tool, a bad amount and a human approval caught, then a runaway loop capped |
| 5 | `uv run python modules/09_tool_use_and_agents/lesson_05_sdk_tool_runner.py` | the real SDK tool runner over a fake network (and its auto-generated schema) |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Each function is a stub that raises `NotImplementedError`.
Implement them top to bottom, running the tests as you go:

```bash
uv run academy test 9        # stops at the first failure, with a readable message
```

| # | Function | Teaches |
|---|---|---|
| 1 | `tool_schema_from_model` | a Pydantic model becomes a tool definition (and a field *named* `title` survives) |
| 2 | `lint_tool` | tool design principles as checks: names, descriptions, honest read/write names |
| 3 | `validate_args` | Claude's arguments are untrusted; errors that Claude can act on |
| 4 | `ApprovalGate` | human-in-the-loop for writes; **fail closed**; an audit log |
| 5 | `execute_tool_calls` | the per-call pipeline: allowlist, validate, gate, run; errors become `is_error` |
| 6 | `run_agent` | the loop, the stop conditions, the step cap, the transcript |
| 7 | `idempotent` | a repeated write must not repeat its effect |

> [!TIP]
> The tests script whole conversations: `FakeAnthropic([tool_use_message(("get_order", {...})),
> text_message("Done.")])` means "on call 1 Claude asks for `get_order`, on call 2 it answers".
> That is how you unit-test an agent: the **loop** is deterministic code, even though the model is not.
> Read [`src/academy/fakes.py`](../../src/academy/fakes.py) (`tool_use_message`) once.

When you are done (or truly stuck), compare with [`solutions.py`](solutions.py).

## ✅ Checkpoint — can you answer these without looking?

<details>
<summary><b>1.</b> Claude replies with <code>stop_reason == "tool_use"</code>. Who runs the tool, and what must you send next?</summary>

**You** run it; Claude only asked. Append the assistant reply (the whole `content` list) to
`messages`, run each `tool_use` block, then send **one** user message containing a `tool_result`
for **every** `tool_use` id, and call the API again.
</details>

<details>
<summary><b>2.</b> One reply contains two <code>tool_use</code> blocks. How do you answer, and what goes wrong if you split the results?</summary>

One user message, two `tool_result` blocks (matched by `tool_use_id`, results first). An id left
unanswered is a 400 from the API. Splitting the results across several messages is accepted but
teaches Claude, through the history it sees, to stop making parallel calls.
</details>

<details>
<summary><b>3.</b> A tool raises <code>KeyError</code>. What should the loop do, and why not just let it crash?</summary>

Catch it and return a `tool_result` with `is_error: true` and a helpful message. Claude then
recovers (new arguments, another tool, or an honest "I could not find it"). A crash loses the whole
conversation and the customer sees an outage for what was a normal "not found".
</details>

<details>
<summary><b>4.</b> Why cap the steps, and what do you do with the tools requested on the very last allowed lap?</summary>

A model can loop without making progress, and every lap is billable and slow. At the cap, stop and
report `max_steps`. Do **not** run the tools requested on the last lap: you could never send their
results back, so you would create side effects nobody can account for.
</details>

<details>
<summary><b>5.</b> Which tools get an approval gate, and what should happen if the approval system itself errors?</summary>

Tools with side effects (anything that writes, sends, pays or deletes). Read-only tools pass without
asking, or people will click "approve" without reading. If the approver raises or times out, the
answer is **no**: fail closed.
</details>

<details>
<summary><b>6.</b> A customer asks for "an agent" that pulls fields out of invoices. What do you propose?</summary>

Not an agent. Extracting fields from a document is a **single call with structured output**
(module 08); if there is also a lookup step, a **workflow** with fixed steps. Agents earn their cost
when the steps cannot be written down in advance. "Start simple" is also the cheaper, faster and
easier-to-audit answer.
</details>

## 🧭 FDE field notes

- **Ship read-only first.** Week one: an agent that can only look things up, which already saves the
  customer time. Add *one* write tool later, behind approval, once the logs show it behaving.
- **Log every tool call**: name, redacted arguments, result size, duration, and who approved it. It is
  your debugging tool, your audit trail and your answer to "why did it do that?".
- **Test the loop with scripted transcripts** (`FakeAnthropic`), and the *behaviour* with a small set
  of live scenarios kept as evals (module 11). The first is free and instant; the second is the truth.
- **Tool results are tokens.** Truncate and paginate; return ids and let the model ask for detail. A
  chatty tool makes every later lap slower and more expensive (module 12 covers caching).
- **Give the agent a service account, not a person's login,** with the least access that works, and
  use the customer's own idempotency keys on their APIs wherever they exist.
- **Say "workflow" when it is a workflow.** Customers who ask for an agent usually want a reliable
  process. Under-promising the autonomy and over-delivering on reliability wins the renewal.

## ➡ Next

[Module 10 · Retrieval-augmented generation (RAG)](../10_rag/README.md): give Claude the customer's
own documents to answer from, with citations, instead of its memory.
