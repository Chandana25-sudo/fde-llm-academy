"""Animated diagrams for module 12. Build with: uv run python scripts/build_diagrams.py --only 12_production_llm"""

from academy.diagrams import (
    Actor,
    Chip,
    Chips,
    Flow,
    Go,
    Layer,
    Link,
    Msg,
    Node,
    Note,
    Pulse,
    Row,
    Sequence,
    Stack,
)

DIAGRAMS = [
    Stack(
        name="m12-cost-levers",
        title="The cost levers, in the order you should pull them",
        subtitle="Measure first. Each layer sits on the one below it.",
        layers=[
            Layer(
                "5. Trim what you ask for",
                "max_tokens, output_config effort, count_tokens",
                "amber",
                "Last: cap the output, lower effort on easy work, and count tokens before sending a huge input.",
            ),
            Layer(
                "4. Batch what nobody waits for",
                "client.messages.batches.create(...)",
                "green",
                "Nightly evals, backfills, bulk classification: the Batch API bills every token at 50%.",
            ),
            Layer(
                "3. Cache the repeated prefix",
                "cache_control: ephemeral",
                "sky",
                "A long, stable system prompt or document is re-read from the cache at a small fraction of the price.",
            ),
            Layer(
                "2. Route to the cheapest model that passes",
                "Haiku / Sonnet / Opus, decided by an eval",
                "violet",
                "Classification does not need your most expensive model. Prove it with an eval, then route.",
            ),
            Layer(
                "1. Measure: log usage on every call",
                "you cannot cut what you cannot see",
                "teal",
                "Start here. Log input, output and cache tokens per call, per feature, per customer.",
            ),
        ],
    ),
    Sequence(
        name="m12-cache-hit-vs-miss",
        title="Prompt caching: a miss, then a hit",
        subtitle="The cache matches on exact bytes of the prefix. Same prefix, within the TTL, means a hit.",
        gap=330,
        actors=[
            Actor("app", "Your code", "sky", sub="python"),
            Actor("api", "Claude API", "violet", sub="/v1/messages"),
            Actor("cache", "Prompt cache", "teal", sub="5 min TTL"),
        ],
        steps=[
            Msg(
                "app",
                "api",
                "call 1: system + cache_control",
                "Call 1: a long, stable system prompt is marked with cache_control. Nothing is cached yet.",
            ),
            Msg(
                "api",
                "cache",
                "write the marked prefix",
                "Claude reads the whole prompt and writes the marked prefix to the cache (a one-off 1.25x write).",
            ),
            Msg(
                "api",
                "app",
                "usage: cache_creation 3,000",
                "usage shows cache_creation_input_tokens: you paid the write premium once.",
                dashed=True,
            ),
            Msg(
                "app",
                "api",
                "call 2: same prefix + new question",
                "Call 2 arrives within the TTL with the byte-identical prefix and a different question.",
            ),
            Msg(
                "api",
                "cache",
                "look up the prefix",
                "The cache is a prefix match. One changed byte early in the prompt and everything after it misses.",
            ),
            Msg(
                "cache",
                "api",
                "hit: 3,000 tokens",
                "Hit. Those tokens are not re-processed.",
                dashed=True,
            ),
            Msg(
                "api",
                "app",
                "usage: cache_read 3,000",
                "usage shows cache_read_input_tokens, billed at a small fraction of normal input.",
                dashed=True,
            ),
            Note(
                "app",
                "cache_hit_ratio = read / whole prompt",
                "Track the ratio. If it hovers near zero, something in your prefix changes on every call.",
                to="api",
            ),
        ],
    ),
    Flow(
        name="m12-circuit-breaker",
        title="A circuit breaker protects you from a dependency that is down",
        subtitle="Three states. The timer is injected, so tests never sleep.",
        col_w=230,
        row_h=118,
        nodes=[
            Node("closed", "CLOSED", 0, 0, "green", sub="calls flow"),
            Node("open", "OPEN", 2.2, 0, "rose", sub="fail fast"),
            Node("half", "HALF-OPEN", 1.1, 1.7, "amber", sub="one probe"),
        ],
        links=[Link("half", "open", "probe fails", dashed=True)],
        steps=[
            Pulse(
                "closed",
                "Closed: every call goes through. Failures are counted and a success resets the count.",
            ),
            Go(
                "closed",
                "open",
                "Five failures in a row: the breaker trips. The dependency is unwell, so stop sending it traffic.",
                label="5 fails in a row",
            ),
            Pulse(
                "open",
                "Open: calls fail instantly with CircuitOpenError and the struggling API gets breathing room.",
            ),
            Go(
                "open",
                "half",
                "After reset_timeout the breaker lets exactly ONE probe call through.",
                label="after 30 s",
            ),
            Go(
                "half",
                "closed",
                "If the probe succeeds the circuit closes and normal traffic resumes. If it fails: back to open.",
                label="probe ok",
            ),
        ],
    ),
    Flow(
        name="m12-defence-in-depth",
        title="Defence in depth against prompt injection",
        subtitle="Assume the model WILL be fooled. Design so that being fooled is cheap.",
        col_w=300,
        row_h=135,
        nodes=[
            Node("evil", "Untrusted text\nemail, web, ticket", 0, 0, "rose"),
            Node("fence", "1. Fence it as data\nwrap_untrusted()", 1, 0, "sky"),
            Node("claude", "Claude\nmay still be fooled", 2, 0, "violet"),
            Node("check", "2. Validate output\nschema + allowlist", 2, 1, "sky"),
            Node("gate", "3. Policy gate\nleast privilege + human", 1, 1, "sky"),
            Node("tool", "Tool or side effect\nrefund, email, SQL", 0, 1, "amber"),
        ],
        steps=[
            Pulse(
                "evil",
                "Untrusted text arrives: an email, a web page, a support ticket. Assume an attacker wrote it.",
            ),
            Go(
                "evil",
                "fence",
                "Fence it and label its source. A heuristic detector can log suspicious text, but it is only a tripwire.",
                label="data",
            ),
            Go(
                "fence",
                "claude",
                "Claude reads it. It may still be fooled, so nothing after this point trusts its output.",
                label="prompt",
            ),
            Go(
                "claude",
                "check",
                "Validate the output like any user input: schema, allowlist, size. Reject what does not fit.",
                label="reply",
            ),
            Go(
                "check",
                "gate",
                "Deny by default. Side effects need least-privilege tools and, above a threshold, a human.",
                label="proposal",
            ),
            Go(
                "gate",
                "tool",
                "Only an allowed, validated, approved call reaches the tool, so a fooled model has a small blast radius.",
                label="approved",
            ),
        ],
    ),
    Chips(
        name="m12-log-anatomy",
        title="One structured log line per model call",
        subtitle="Log facts, not prompts. Every field is something you will be asked for on a bad day.",
        rows=[
            Row(
                "who",
                [
                    Chip("request_id req_011C...", "sky"),
                    Chip("trace_id 9f2c...", "sky"),
                    Chip("customer acme-eu", "sky"),
                ],
                "Identity: the id Anthropic returns (_request_id), your own trace id, and WHICH customer. Never the raw prompt.",
            ),
            Row(
                "what",
                [
                    Chip("model claude-sonnet-5-5", "violet"),
                    Chip("prompt_version v14", "violet"),
                    Chip("max_tokens 1024", "violet"),
                ],
                "Request shape: the model, the prompt version and the limits. Enough to reproduce a surprise.",
            ),
            Row(
                "outcome",
                [
                    Chip("stop_reason end_turn", "green"),
                    Chip("outcome ok", "green"),
                    Chip("latency_ms 1840", "green"),
                ],
                "Outcome: why it stopped, whether it worked, how long it took. stop_reason max_tokens is a bug report.",
            ),
            Row(
                "money",
                [
                    Chip("input 412", "amber"),
                    Chip("output 96", "amber"),
                    Chip("cache_read 3000", "amber"),
                    Chip("cost_usd 0.0021", "amber"),
                ],
                "Tokens and dollars on every line, so cost per feature and per customer is one query away.",
            ),
        ],
    ),
]
