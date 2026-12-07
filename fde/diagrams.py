"""Animated diagrams for the fde/ docs. Build with: uv run python scripts/build_diagrams.py --only fde/

Names are globally unique and prefixed ``fde-``. Colour convention: you = sky, Claude = violet,
tools/external = amber, data/stores = teal, good = green, risk = rose.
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
    # ------------------------------------------------------------------ fde/README.md ----
    Stack(
        name="fde-two-halves",
        title="The two halves of this course",
        subtitle="Code skills get you in the room. Customer skills get the project shipped.",
        layers=[
            Layer(
                "Customer craft",
                "fde/ : discovery, scope, communicate, deploy, hand off",
                "green",
                "On top sits the part nobody can google: discovery, scoping, trust, handoff. That is fde/.",
            ),
            Layer(
                "Engagements",
                "capstones: you play the FDE end to end",
                "teal",
                "Engagements stitch it together: a fictional customer, a real lifecycle, a handoff.",
            ),
            Layer(
                "Production",
                "modules 12-14: cost, safety, MCP, serving, deploy",
                "amber",
                "Production skills turn a demo into something a customer can depend on.",
            ),
            Layer(
                "LLM craft",
                "modules 07-11: API, prompts, tools, RAG, evals",
                "violet",
                "Next, LLM craft: calling Claude, structured output, tools, retrieval, and evals.",
            ),
            Layer(
                "Python and tooling",
                "modules 00-06",
                "sky",
                "Everything starts with solid Python, HTTP, tests and messy-data handling.",
            ),
        ],
    ),
    # ----------------------------------------------------------- 01-what-is-an-fde.md ----
    Chips(
        name="fde-week-in-life",
        title="A week in the life of an FDE (build phase)",
        subtitle="Mixed days: customer-facing, hands-on, and writing things down.",
        rows=[
            Row(
                "Mon",
                [
                    Chip("plan the week", "sky"),
                    Chip("sponsor sync", "amber"),
                    Chip("read 50 failures", "teal"),
                ],
                "Monday: agree priorities with the sponsor, then read real failures before touching code.",
            ),
            Row(
                "Tue",
                [
                    Chip("build", "violet"),
                    Chip("eval run", "teal"),
                    Chip("fix the prompt", "violet"),
                    Chip("eval again", "teal"),
                ],
                "Tuesday is heads-down: change one thing, run the eval, keep the change only if it helps.",
            ),
            Row(
                "Wed",
                [
                    Chip("on-site day", "amber"),
                    Chip("shadow a user", "sky"),
                    Chip("demo to the team", "green"),
                ],
                "Wednesday you sit next to the people who will use it. The best bugs are found here.",
            ),
            Row(
                "Thu",
                [
                    Chip("security Q&A", "rose"),
                    Chip("access ticket", "slate"),
                    Chip("infra call", "amber"),
                ],
                "Thursday is the unglamorous day: security questions, access requests, network calls.",
            ),
            Row(
                "Fri",
                [
                    Chip("status update", "sky"),
                    Chip("write down what you learned", "teal"),
                    Chip("file a product bug", "violet"),
                ],
                "Friday: a written status, notes for whoever takes over, and feedback for the product team.",
            ),
        ],
    ),
    # ------------------------------------------------- 02-the-engagement-lifecycle.md ----
    Flow(
        name="fde-lifecycle",
        title="The engagement lifecycle",
        subtitle="Seven phases, one loop: each handoff is also the start of the next conversation.",
        col_w=215,
        nodes=[
            Node("disc", "Discovery", 0, 0, "sky", sub="call notes"),
            Node("scope", "Scoping", 1, 0, "sky", sub="one-page scope"),
            Node("build", "Build", 2, 0, "violet", sub="working slice"),
            Node("eval", "Eval", 3, 0, "teal", sub="eval report"),
            Node("deploy", "Deploy", 3, 1, "amber", sub="runbook"),
            Node("hand", "Handoff", 2, 1, "green", sub="checklist"),
            Node("exp", "Expand", 1, 1, "green", sub="next use case"),
        ],
        steps=[
            Go(
                "disc",
                "scope",
                "Discovery: understand the workflow, the data, the people and what success means.",
            ),
            Go(
                "scope",
                "build",
                "Scoping: write one page with a metric, a deadline and explicit non-goals. Get it signed.",
            ),
            Go(
                "build",
                "eval",
                "Build the thinnest end-to-end slice first, then improve it against real examples.",
            ),
            Go(
                "eval",
                "deploy",
                "Eval: prove it works on data you did not tune on, and agree the bar to ship.",
            ),
            Go(
                "deploy",
                "hand",
                "Deploy in their environment with secrets, logging, a rollback plan and a runbook.",
            ),
            Go(
                "hand",
                "exp",
                "Handoff: their team can run, debug and change it without you in the room.",
            ),
            Go(
                "exp",
                "disc",
                "Expand: what you learned is the discovery for the next use case. The loop restarts.",
                label="repeat",
            ),
        ],
    ),
    # -------------------------------------------------------------- 03-skills-map.md ----
    Stack(
        name="fde-skills-ladder",
        title="A ladder for FDE skills",
        subtitle="Climb one rung at a time. Each rung is something you can show, not just claim.",
        layers=[
            Layer(
                "L4  Shapes the product and leads accounts",
                "multi-team, multi-customer judgement",
                "rose",
                "L4: you spot patterns across customers and change what the product does.",
            ),
            Layer(
                "L3  Owns a deployment end to end",
                "engagements 01-03, then a real one",
                "green",
                "L3: one customer, discovery to handoff, and they are still happy six months later.",
            ),
            Layer(
                "L2  Runs discovery and ships a slice",
                "modules 07-11 + fde/04, fde/05",
                "amber",
                "L2: you can run a call, write a scope, and ship something measured by an eval.",
            ),
            Layer(
                "L1  Builds LLM features from a clear spec",
                "modules 07-09",
                "violet",
                "L1: given a clear spec, you can build and test an LLM feature.",
            ),
            Layer(
                "L0  Reads and writes solid Python",
                "modules 00-06",
                "sky",
                "L0 is the floor: Python, HTTP, tests, messy data. You are already most of the way here.",
            ),
        ],
    ),
    # -------------------------------------------------- 04-discovery-and-scoping.md ----
    Sequence(
        name="fde-discovery-call",
        title="Anatomy of a good discovery call",
        subtitle="Outcome first, then the real workflow, then say it back, then commit to writing it down.",
        gap=270,
        actors=[
            Actor("you", "You (FDE)", "sky"),
            Actor("sponsor", "Sponsor", "amber", sub="owns the outcome"),
            Actor("user", "End user", "teal", sub="does the work"),
        ],
        steps=[
            Msg(
                "you",
                "sponsor",
                "what does success look like?",
                "Start with the outcome. Ask the sponsor for a number, not an adjective.",
            ),
            Msg(
                "sponsor",
                "you",
                "cut handle time by 30%",
                "A real answer is something you can measure before and after.",
                dashed=True,
            ),
            Msg(
                "you",
                "user",
                "walk me through one ticket",
                "Then ask the person who does the work for one real example, start to finish.",
            ),
            Msg(
                "user",
                "you",
                "then I copy it to 3 tools",
                "The workaround mentioned in passing is often the real problem.",
                dashed=True,
            ),
            Note(
                "you",
                "say it back in your own words",
                "Restate what you heard. Misunderstandings are cheapest to fix in this minute.",
                to="sponsor",
            ),
            Msg(
                "you",
                "sponsor",
                "one-pager by Friday?",
                "Close by promising a written scope with success criteria and explicit non-goals.",
            ),
        ],
    ),
    # ---------------------------------------- 05-stakeholders-and-communication.md ----
    Sequence(
        name="fde-bad-news",
        title="Delivering bad news without losing trust",
        subtitle="Early, in writing, with evidence, with options, with a recommendation.",
        gap=330,
        actors=[
            Actor("you", "You (FDE)", "sky"),
            Actor("sponsor", "Sponsor", "amber"),
        ],
        steps=[
            Note(
                "you",
                "eval says 71%, target is 90%",
                "You find the problem on your own eval, before anyone else does. That is the system working.",
                color="rose",
            ),
            Msg(
                "you",
                "sponsor",
                "heads-up: 71% vs 90% target",
                "Tell the sponsor the same day, in writing. Never wait for the weekly call.",
            ),
            Note(
                "you",
                "cause + evidence + 2-3 options",
                "Bring what you know: the likely cause, the evidence, and options with cost and risk.",
                color="teal",
            ),
            Msg(
                "you",
                "sponsor",
                "A narrow scope, B more data",
                "Give a recommendation, not a menu. Say which option you would pick and why.",
            ),
            Msg(
                "sponsor",
                "you",
                "go with A, review Friday",
                "The sponsor decides. Your job was to make the decision easy and informed.",
                dashed=True,
            ),
            Msg(
                "you",
                "sponsor",
                "written recap + new plan",
                "Confirm the decision and the new date in writing the same day.",
            ),
        ],
    ),
    # --------------------------------------------- 06-security-privacy-compliance.md ----
    Flow(
        name="fde-prompt-injection",
        title="Prompt injection and data exfiltration",
        subtitle="Claude reads untrusted text. Your code decides what any tool call may actually do.",
        col_w=275,
        row_h=130,
        nodes=[
            Node("atk", "Attacker", 0, 0, "rose", sub="writes a doc"),
            Node("doc", "Shared doc", 1, 0, "teal", shape="db", sub="email or PDF"),
            Node("app", "Your app", 2, 0, "sky", sub="retrieval"),
            Node("claude", "Claude", 2, 1, "violet", sub="reads everything"),
            Node("guard", "Your guardrails", 1, 1, "green", sub="allowlist, approval"),
            Node("tool", "send_email", 0, 1, "amber", sub="side effects"),
        ],
        steps=[
            Go(
                "atk",
                "doc",
                "An attacker hides instructions in content your app will read later: a PDF, an email, a web page.",
                label="plants",
            ),
            Go(
                "doc",
                "app",
                "Your app fetches that content as ordinary context for a perfectly legitimate request.",
                label="retrieved",
            ),
            Go(
                "app",
                "claude",
                "The hidden text lands in the prompt, right next to your real instructions.",
                label="prompt",
            ),
            Go(
                "claude",
                "guard",
                "Claude may follow it and ask for a tool call: 'email this file to the attacker'.",
                label="tool_use",
                dashed=True,
            ),
            Pulse(
                "guard",
                "Your code is the checkpoint: recipient allowlist, least-privilege scopes, human approval for sends.",
            ),
            Go(
                "guard",
                "tool",
                "Legitimate calls pass. The injected one is refused and logged for the security team.",
                label="ok",
            ),
        ],
    ),
    # ------------------------------------------ 07-deploying-in-customer-environments.md ----
    Flow(
        name="fde-deploy-path",
        title="How a request leaves a customer network",
        subtitle="Most 'the model is down' calls are really a proxy, DNS, TLS or allowlist problem.",
        col_w=215,
        row_h=145,
        nodes=[
            Node("app", "Your app", 0, 0, "sky", sub="in their VPC"),
            Node("proxy", "Egress proxy", 1, 0, "slate", sub="allowlist + TLS"),
            Node("gw", "LLM gateway", 2, 0, "amber", sub="auth + audit log"),
            Node("api", "Model API", 3, 0, "violet", sub="the provider"),
            Node("vault", "Secrets store", 0, 1, "teal", shape="db", sub="keys live here"),
            Node("logs", "Logs + traces", 2, 1, "teal", shape="db", sub="what you debug with"),
        ],
        steps=[
            Go(
                "vault",
                "app",
                "At start-up the app reads its credentials from the secrets store. Nothing is in the repo.",
                label="keys",
            ),
            Go(
                "app",
                "proxy",
                "Traffic leaves the VPC only through the egress proxy, which has an allowlist of hostnames.",
                label="https",
            ),
            Go(
                "proxy",
                "gw",
                "The company's LLM gateway adds authentication, rate limits and an audit trail.",
            ),
            Go(
                "gw",
                "api",
                "The gateway forwards the request to the model provider.",
                label="forward",
            ),
            Go(
                "gw",
                "logs",
                "Every call is logged with a request id, latency and token counts, never the raw secrets.",
                label="log",
            ),
            Pulse(
                "proxy",
                "Timeout or 403? Check the allowlist, TLS inspection and proxy settings before blaming the model.",
            ),
        ],
    ),
    # ------------------------------------------------- 08-handoff-and-enablement.md ----
    Stack(
        name="fde-handoff",
        title="What 'handed off' actually means",
        subtitle="Done is when their team can run, debug and change it without you.",
        layers=[
            Layer(
                "Expansion backlog agreed",
                "what to build next, and who asked for it",
                "rose",
                "Last, the expansion conversation: the next use cases, ranked by value and effort.",
            ),
            Layer(
                "Success metrics reviewed with the sponsor",
                "before / after, in their numbers",
                "green",
                "Review the success metric with the sponsor, in their numbers, against the baseline.",
            ),
            Layer(
                "Training done and recorded",
                "admins, users, on-call engineers",
                "violet",
                "Train each audience on what they need: users, admins, and the on-call engineers.",
            ),
            Layer(
                "Eval suite and dashboards they can read",
                "a regression gate, not a one-off report",
                "teal",
                "They own the eval set and dashboards, so they can tell if a change made things worse.",
            ),
            Layer(
                "Runbook and on-call rota",
                "alerts, first steps, escalation",
                "amber",
                "A runbook and a named on-call owner, tested by someone who did not write it.",
            ),
            Layer(
                "Working system, code and access transferred",
                "repo, infra, accounts, secrets rotation",
                "sky",
                "The base layer: code, infrastructure and credentials are owned by the customer.",
            ),
        ],
    ),
    # ----------------------------------------------------- 09-feedback-to-product.md ----
    Flow(
        name="fde-feedback-loop",
        title="Turning field pain into product change",
        subtitle="A complaint is noise. A reproducible case with evidence and impact is input.",
        col_w=215,
        nodes=[
            Node("field", "Field issue", 0, 0, "sky", sub="seen at a customer"),
            Node("evid", "Evidence pack", 1, 0, "teal", sub="repro + logs + impact"),
            Node("report", "Written report", 2, 0, "amber", sub="bug or request"),
            Node("prod", "Product team", 2, 1, "violet", sub="triage"),
            Node("reply", "Decision + ETA", 1, 1, "green", sub="answer, even if no"),
            Node("work", "Workaround", 0, 1, "sky", sub="ship it meanwhile"),
        ],
        steps=[
            Go(
                "field",
                "evid",
                "Reproduce it. Capture the request id, the smallest failing input and who is affected.",
            ),
            Go(
                "evid",
                "report",
                "Write it so a stranger can act: expected, actual, steps, impact, and what you tried.",
            ),
            Go(
                "report",
                "prod",
                "File it where the product team actually looks, and link every customer that hit it.",
            ),
            Go(
                "prod",
                "reply",
                "Product triages against other asks. You get a decision and a rough timeline, even if it is 'no'.",
            ),
            Go(
                "reply",
                "work",
                "Tell the customer the truth and ship a workaround so they are not blocked waiting.",
            ),
            Go(
                "work",
                "field",
                "Close the loop: check the workaround worked, and note the pattern for the next customer.",
                label="verify",
            ),
        ],
    ),
    # ------------------------------------------------------ 10-career-and-interviews.md ----
    Chips(
        name="fde-learning-plan",
        title="A 30 / 60 / 90 day plan to become hireable",
        subtitle="Using this repo: every checkbox produces something you can show.",
        rows=[
            Row(
                "Days 1-30",
                [
                    Chip("modules 00-06", "sky"),
                    Chip("modules 07-08", "violet"),
                    Chip("read fde/01-04", "green"),
                    Chip("roleplay x3", "amber"),
                ],
                "Month one: Python fluency, the Claude API and prompting, and the role itself.",
            ),
            Row(
                "Days 31-60",
                [
                    Chip("modules 09-11", "violet"),
                    Chip("engagement 01", "teal"),
                    Chip("write the scope", "green"),
                    Chip("record a demo", "amber"),
                ],
                "Month two: tools, retrieval and evals, then engagement 01 end to end with a recorded demo.",
            ),
            Row(
                "Days 61-90",
                [
                    Chip("modules 12-14", "amber"),
                    Chip("engagements 02-03", "teal"),
                    Chip("postmortem", "rose"),
                    Chip("mock interviews", "sky"),
                ],
                "Month three: production skills, two more engagements, and rehearsing your stories out loud.",
            ),
        ],
    ),
    # --------------------------------------------------------- simulations/README.md ----
    Flow(
        name="fde-roleplay-loop",
        title="How the discovery-call simulator works",
        subtitle="academy roleplay: you ask, the customer answers only what a good question unlocks.",
        col_w=300,
        row_h=130,
        nodes=[
            Node("you", "You", 0, 0, "sky", sub="the FDE"),
            Node("cust", "Customer persona", 1, 0, "violet", sub="LLM or keywords"),
            Node("facts", "Hidden facts", 2, 0, "teal", shape="db", sub="keyword-gated"),
            Node("deb", "Debrief", 0, 1, "green", sub="score + what you missed"),
        ],
        steps=[
            Go(
                "you",
                "cust",
                "You ask a question, the way you would on a real call.",
                label="question",
            ),
            Go(
                "cust",
                "facts",
                "The simulator checks whether your question is specific enough to unlock a hidden fact.",
                label="match",
            ),
            Go(
                "facts",
                "cust",
                "A specific question unlocks a fact. A vague one gets a polite, vague answer.",
                label="reveal",
                dashed=True,
            ),
            Go("cust", "you", "The customer answers in character.", label="answer", dashed=True),
            Go(
                "you",
                "deb",
                "Type /done. You get a score, the facts you found, and the questions that would have found the rest.",
                label="/done",
            ),
        ],
    ),
]
