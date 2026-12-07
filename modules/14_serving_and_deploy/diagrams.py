"""Animated diagrams for module 14. Build with:
uv run python scripts/build_diagrams.py --only 14_serving_and_deploy
"""

from academy.diagrams import (
    Actor,
    Chip,
    Chips,
    Flow,
    Go,
    Layer,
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
        name="m14-production-layers",
        title="What 'production-ready' is made of",
        subtitle="Each layer stands on the one below it. Skip the bottom ones and the top ones wobble.",
        layers=[
            Layer(
                "Operations",
                "runbook, alerts, dashboards",
                "green",
                "Operations: when it breaks at 2 a.m., a runbook and an alert beat heroics.",
            ),
            Layer(
                "Rollout",
                "canary, feature flags, rollback",
                "amber",
                "Rollout: ship to 5% first, with a flag and a one-step way back.",
            ),
            Layer(
                "Pipeline",
                "lint, tests, offline evals, image build",
                "teal",
                "Pipeline: every change is checked the same way, by a machine, before it ships.",
            ),
            Layer(
                "Container",
                "Dockerfile, non-root user, HEALTHCHECK",
                "teal",
                "Container: the same bytes run on a laptop, in staging and in production.",
            ),
            Layer(
                "Service",
                "FastAPI: auth, validation, error mapping, SSE",
                "sky",
                "Service: the code you wrote, with the client injected so tests can fake it.",
            ),
            Layer(
                "Config and secrets",
                "environment variables, SecretStr, never in the image",
                "violet",
                "Config and secrets: everything that differs per environment comes from outside.",
            ),
        ],
    ),
    Flow(
        name="m14-request-path",
        title="A request's path through the service",
        subtitle="Auth first, validation second, Claude third. Failures leave through one door.",
        col_w=190,
        row_h=120,
        nodes=[
            Node("client", "Caller", 0, 0.5, "sky", sub="your app"),
            Node("auth", "Auth", 1.3, 0, "sky", sub="require_api_key"),
            Node("route", "Route", 2.6, 0.5, "sky", sub="/ask + AskRequest"),
            Node("claude", "Claude API", 4.0, 0.5, "violet", sub="messages.create"),
            Node("errors", "Error handler", 3.3, 1.6, "rose", sub="map_anthropic_error"),
        ],
        steps=[
            Go("client", "auth", "The caller sends JSON and an X-API-Key header.", label="POST"),
            Pulse(
                "auth",
                "Auth runs FIRST. A missing or wrong key is a 401, and Claude is never called.",
            ),
            Go(
                "auth",
                "route",
                "A valid key lets the request through to the route.",
                label="key ok",
            ),
            Pulse(
                "route", "Pydantic validates the body before your code runs. Bad input is a 422."
            ),
            Go(
                "route",
                "claude",
                "The route calls Claude through the injected client. The SDK retries 429s and 5xx.",
                label="create",
            ),
            Go(
                "claude",
                "route",
                "Claude answers: text blocks, a stop_reason and a usage count.",
                label="reply",
                dashed=True,
            ),
            Go(
                "route",
                "client",
                "The service returns a small JSON answer with an X-Request-ID header.",
                label="200 JSON",
                dashed=True,
            ),
            Go(
                "claude",
                "errors",
                "If Claude still fails after the SDK's retries, the exception handler takes over.",
                label="529",
                dashed=True,
            ),
            Go(
                "errors",
                "client",
                "It answers with the status YOUR caller should see (503 here), never the raw upstream error.",
                label="503",
                dashed=True,
            ),
        ],
    ),
    Sequence(
        name="m14-sse-streaming",
        title="Streaming an answer with Server-Sent Events",
        subtitle="One long HTTP response. The status line goes out first, so late failures become events.",
        gap=330,
        actors=[
            Actor("client", "Caller", "sky", sub="browser or app"),
            Actor("svc", "Your service", "sky", sub="POST /ask/stream"),
            Actor("claude", "Claude API", "violet", sub="messages.stream"),
        ],
        steps=[
            Msg(
                "client",
                "svc",
                "POST /ask/stream + X-API-Key",
                "The caller opens ONE long-lived HTTP request.",
            ),
            Msg(
                "svc",
                "claude",
                "messages.stream(...)",
                "Your service opens a streaming request to Claude.",
            ),
            Note(
                "svc",
                "200 OK  text/event-stream",
                "Headers go out first. The 200 is committed before any text exists.",
            ),
            Msg(
                "claude",
                "svc",
                "text_delta 'Par'",
                "Claude sends small events as it generates.",
                dashed=True,
            ),
            Msg(
                "svc",
                "client",
                "event: delta  {text: 'Par'}",
                "Your service relays each piece immediately, as one SSE event.",
                dashed=True,
            ),
            Msg("claude", "svc", "text_delta 'is.'", "The next piece arrives...", dashed=True),
            Msg(
                "svc",
                "client",
                "event: delta  {text: 'is.'}",
                "...and is relayed straight away. The caller sees words, not a spinner.",
                dashed=True,
            ),
            Msg(
                "svc",
                "client",
                "event: done  {stop_reason, usage}",
                "A final done event carries stop_reason and usage, then the connection closes.",
                dashed=True,
            ),
            Note(
                "svc",
                "failure now => event: error",
                "If Claude fails mid-answer, 200 is already sent. All you can send is an error event.",
                color="rose",
            ),
        ],
    ),
    Flow(
        name="m14-deploy-pipeline",
        title="From pull request to production",
        subtitle="Every step is automatic except the human approval. Rollback is a first-class step.",
        col_w=180,
        row_h=110,
        nodes=[
            Node("pr", "Pull request", 0, 0, "sky"),
            Node("ci", "CI", 1.3, 0, "amber", sub="lint, tests, evals"),
            Node("build", "Build image", 2.6, 0, "amber", sub="docker build"),
            Node("registry", "Registry", 3.9, 0, "teal", shape="db"),
            Node("staging", "Staging", 3.9, 1.4, "amber", sub="smoke test"),
            Node("canary", "Canary 5%", 2.6, 1.4, "green", sub="real traffic"),
            Node("prod", "100% rollout", 1.3, 1.4, "green"),
            Node("rollback", "Roll back", 2.6, 2.8, "rose", sub="previous image"),
        ],
        steps=[
            Go("pr", "ci", "A pull request triggers CI.", label="push"),
            Pulse(
                "ci",
                "CI runs lint, unit tests and OFFLINE evals on a fake client: no secrets, no spend.",
            ),
            Go(
                "ci",
                "build",
                "Only a green CI run is allowed to build the container image.",
                label="green",
            ),
            Go(
                "build",
                "registry",
                "The image is tagged with the commit SHA and pushed to the registry.",
                label="push",
            ),
            Go(
                "registry",
                "staging",
                "Staging runs the exact image bytes that production will run.",
                label="deploy",
            ),
            Go(
                "staging",
                "canary",
                "After a smoke test, a human approves and 5% of real traffic moves over.",
                label="5%",
            ),
            Pulse("canary", "Watch error rate, latency and token spend against the baseline."),
            Go("canary", "prod", "Healthy? Promote the canary to 100%.", label="promote"),
            Go(
                "canary",
                "rollback",
                "Unhealthy? Roll back to the previous image. The bad version never reached everyone.",
                label="regress",
                dashed=True,
            ),
        ],
    ),
    Chips(
        name="m14-canary-stages",
        title="A canary rollout, stage by stage",
        subtitle="Users are bucketed by hashing their id, so each user sees the same version every time.",
        rows=[
            Row(
                "stage 1",
                [Chip("old version 95%", "sky"), Chip("new version 5%", "amber")],
                "Stage 1: 5% of users, chosen by hashing their id, get the new version.",
            ),
            Row(
                "stage 2",
                [Chip("old version 75%", "sky"), Chip("new version 25%", "amber")],
                "Error rate and cost per request look fine, so widen to 25%. The first 5% stay in.",
            ),
            Row(
                "stage 3",
                [Chip("new version 100%", "green"), Chip("old version kept warm", "slate")],
                "Promote to 100%, but keep the old version deployable for a while.",
            ),
            Row(
                "bad canary",
                [
                    Chip("canary errors 4.2%", "rose"),
                    Chip("baseline 1.0%", "green"),
                    Chip("verdict: rollback", "rose"),
                ],
                "If the canary is clearly worse than the baseline, canary_verdict says rollback.",
            ),
        ],
    ),
]
