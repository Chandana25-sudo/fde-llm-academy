# 07 · Deploying in customer environments

> **Time:** ~45 min  ·  **Pairs with:** [module 12 · production LLM](../modules/12_production_llm/README.md), [module 14 · serving and deploy](../modules/14_serving_and_deploy/README.md), [module 13 · MCP](../modules/13_mcp/README.md)  ·  **Templates:** [runbook](templates/runbook.md), [risk register](templates/risk-register.md)

## 🎯 After this you can

- ask the six questions that tell you what a customer's environment really allows, before you design anything
- trace one request from your app to the model and back, and name every hop that can break it
- work down an "it cannot reach the API" ladder in order instead of guessing
- explain how secrets, SSO and least privilege fit into a deployment the customer's security team will approve
- decide what to log, what never to log, and what a runbook entry must contain
- roll back a bad prompt, model or config change in minutes, and say how you know it worked

> [!NOTE]
> **Why it matters:** it is week six. The demo on your laptop was great. Production is a container
> inside the customer's private network, behind a proxy you do not control, and the first request
> hangs for 60 seconds and fails. The model is fine. A hostname is missing from an allowlist that
> lives in a change ticket that takes five business days. The engineer who knows the ladder in
> section 3 fixes it in ten minutes by asking the right person the right question. The one who does
> not spends a week blaming the prompt.

---

## 1. Know the shape of the environment first

"Deploy it for us" can mean four very different things. Find out which one in discovery
([04](04-discovery-and-scoping.md)), not in week six.

| Shape | What it looks like | What bites you |
|---|---|---|
| **Customer cloud account** | Your app runs in a private network (a "VPC") the customer owns; outbound traffic is restricted | egress allowlists, no inbound access for you, their IAM rules, their change process |
| **On-premises** | Servers in their data centre; you get a jump host, maybe a VPN | slow provisioning, old OS images, no container registry you can reach |
| **Air-gapped** | No route to the internet at all | no hosted model API; the model must run inside; every package and image arrives through an approved import |
| **Your hosted service** | They call an endpoint you run | their security review of *you*; data residency; who is the processor ([06](06-security-privacy-compliance.md)) |

> [!WARNING]
> **Air-gapped means the hosted API is not an option.** If the first discovery call says "nothing
> leaves the building", the project may need a model hosted inside the perimeter, a different
> scope, or a polite "this is not the right project yet". Say so on day one. This course's offline
> mode is practice for exactly that constraint: the logic works with no network, so you can test it
> anywhere.

Ask these six questions before you design:

1. Where will this run, and who can log in to it? (Can *you*? From where?)
2. How does outbound traffic leave? (Direct, an egress proxy, a company LLM gateway?)
3. How do people sign in, and how do services authenticate to each other?
4. Where do secrets live today, and who rotates them?
5. What is the change process, and how long does a change take to approve?
6. Who is on call for this when it breaks at 2 a.m.? (If the answer is "you", renegotiate.)

```mermaid
flowchart LR
    subgraph corp ["Customer network"]
        U["Users<br/>browser or chat"]
        subgraph vpc ["Customer VPC"]
            APP["Your app"]
            DATA["Customer data"]
            SEC["Secrets store"]
        end
        PX["Egress proxy<br/>allowlist + TLS inspection"]
        GW["LLM gateway<br/>auth, quotas, audit"]
    end
    subgraph ext ["Outside the customer network"]
        API["Model API"]
    end
    U --> APP
    APP --> DATA
    SEC --> APP
    APP --> PX
    PX --> GW
    GW --> API
```

Every arrow crossing a box edge is a place where someone else owns a rule you cannot change.

## 2. The path of one request

Watch one call leave a customer network. It loops.

![How a request leaves a customer network](assets/fde-deploy-path.svg)

1. At start-up the app reads its credentials from the **secrets store**. Nothing is in the repo.
2. Traffic leaves the VPC only through the **egress proxy**, which has an allowlist of hostnames.
3. The company's **LLM gateway** adds authentication, rate limits and an audit trail.
4. The gateway forwards the request to the **model provider**.
5. Every call is **logged** with a request id, latency and token counts, never the raw secrets.
6. Timeout or 403? Check the allowlist, TLS inspection and proxy settings **before blaming the model**.

> [!TIP]
> **TypeScript analogy.** This is the `fetch` that works in `localhost` and fails behind a
> corporate proxy, plus `NODE_EXTRA_CA_CERTS` for the company's inspecting certificate. The
> failure is almost never in your code.

Many organizations route all model traffic through a gateway. The SDK supports this with a base URL
(module [07](../modules/07_claude_api_basics/README.md) mentions it: `ANTHROPIC_BASE_URL`). You
point the client at the gateway, and the gateway's own credentials and headers apply. Ask for the
gateway's documentation on day one: auth scheme, supported models, rate limits, logging policy.

## 3. "It cannot reach the API": the debugging ladder

Work **top to bottom**. Each rung rules out one owner. Stop at the first failure and take the
evidence to that owner.

| # | Check | How | What a failure usually means | Who to ask |
|---|---|---|---|---|
| 1 | **DNS** | resolve the hostname from the same machine or container that runs your app | name not found: private DNS zone, split-horizon DNS, missing record | network team |
| 2 | **TCP connect** | try to open port 443 to that host | hangs, then timeout: no route, firewall, or a missing proxy setting | network team |
| 3 | **Proxy environment** | check `HTTPS_PROXY`, `HTTP_PROXY`, `NO_PROXY` inside the container, not on your laptop | works from the host, fails in the container: the proxy variables did not travel | you, then platform team |
| 4 | **TLS inspection** | look for certificate errors that mention an unknown issuer | the proxy re-signs traffic with a company certificate your container does not trust | security / platform team |
| 5 | **Allowlist** | the proxy answers 403 or a block page; the body is HTML, not JSON | the hostname is not on the egress allowlist | whoever owns the proxy |
| 6 | **Gateway auth** | 401 or 403 with a JSON body from the *gateway* | wrong key, wrong header, wrong tenant, expired token | gateway owner |
| 7 | **Rate limits and quotas** | 429s, or slowness that grows with load | a per-team quota you did not know existed | gateway owner |
| 8 | **The model API itself** | a real API error body with a request id | now (and only now) it is the provider: status page, support ticket | provider, with the request id |

A tiny script that tests rungs 1 and 2 saves hours. Run it **inside** the deployed container:

```python
import socket
import sys

host = sys.argv[1]  # the hostname your gateway or provider documents
print("DNS:", [info[4][0] for info in socket.getaddrinfo(host, 443)][:3])
with socket.create_connection((host, 443), timeout=5):
    print("TCP 443: connected")
```

> [!IMPORTANT]
> Know how your HTTP client treats proxy and certificate settings. Many clients read the standard
> proxy environment variables and a CA-bundle variable by default; some do not. Check the one you
> ship (module [04](../modules/04_http_and_async/README.md) covers `httpx`) and write the answer in
> the runbook.

When you escalate, send a message the other team can act on without a meeting:

> "From pod `triage-app` in the prod namespace, DNS resolves the gateway hostname, TCP 443 connects,
> but the TLS handshake fails with 'unknown issuer'. Same call from the bastion works. I think the
> pod image lacks the inspection CA. Can someone confirm which CA bundle we should mount?"

## 4. SSO, secrets and least privilege

Two different problems that people blur together:

| | Humans signing in | Services calling services |
|---|---|---|
| **Typical mechanism** | the customer's identity provider (SSO), groups mapped to roles | service accounts, short-lived tokens, workload identity |
| **Your job** | the app trusts their SSO; you do not build a login form | the app gets only the credentials it needs, from a secrets store |
| **Gotcha** | "who can see which tickets" is a *data* rule, not just a login rule | one shared admin key used by everything |

Rules that make security reviews short:

- **No secrets in the repo, image or logs.** Not in `.env` files committed "just for now".
- **Secrets come from the customer's secrets store at start-up** (or are injected by their platform).
- **One credential per environment and per purpose**, so one leak has a small blast radius.
- **Rotation is a runbook step**, not a heroic act. Test a rotation once before you leave.
- **Least privilege for tools.** A triage assistant that reads tickets does not need permission to
  close accounts. Give each tool the narrowest scope that works ([06](06-security-privacy-compliance.md)
  covers injection; [module 13](../modules/13_mcp/README.md) shows how tools are exposed).
- **Respect the user's permissions, not the app's.** If Dana cannot open that ticket in the source
  system, the assistant must not summarise it for Dana.

If someone pastes a real key into a chat or ticket, say it kindly and fast: "Thanks for sharing, but
please rotate that key now, and send future ones through the secrets store."

## 5. Observability: what you will wish you had logged

You cannot debug what you cannot see, and you often cannot log in to the box. Decide the log
contract **before** go-live (module [12](../modules/12_production_llm/README.md) goes deeper).

| Log this | Why | Never log |
|---|---|---|
| request id from the provider response | the one thing support needs to investigate | API keys, tokens, auth headers |
| your own correlation id, per user action | tie a complaint to a trace | raw customer documents by default |
| model id, prompt version, config version | "what was running when it broke?" | personal data the customer did not agree to retain |
| latency, token counts, `stop_reason`, retries | cost and quality questions arrive early | full prompts unless the customer approves, with a retention limit |
| outcome: parsed OK, validation failed, tool refused, human override | the quality signal in production | |

Three dashboards are enough on day one: **volume and errors**, **latency and cost**, and **quality
signals** (validation failures, refusals, thumbs-down, human overrides). Add alerts only for things
a person should act on, with a link to the runbook entry.

## 6. Runbooks and on-call

A runbook is for the stranger at 3 a.m. who has never seen your code. Use the
[runbook template](templates/runbook.md). Each entry follows the same shape:

| Part | Example |
|---|---|
| **Symptom** | "Triage suggestions stopped appearing; error rate above 20% for 10 minutes" |
| **Likely causes** | quota exhausted, gateway down, expired credential, provider incident |
| **First checks (5 minutes)** | open the dashboard; look at the status codes; run the connectivity script |
| **Fix or mitigate** | rotate the credential; switch to the fallback model; turn the feature flag off |
| **Escalate to** | gateway owner (name, channel); provider support with a request id |
| **Verify** | the eval smoke set passes; error rate returns to baseline |

Ownership questions to settle **in writing** before handoff:

- Who is paged, and what hours does the rota cover?
- What is the response target for each severity? (Be honest. "Best effort in business hours" is a
  valid answer if it is written down and the customer agreed.)
- What happens when the provider is down? Degrade (queue, fall back, route to a human) or fail?

A fire drill beats a review. Have a customer engineer follow the runbook, with you silent, against a
staged failure. Every place they stumble is a missing sentence.

## 7. Change management

Enterprises have a change process because outages hurt. Treat it as a design input, not an obstacle.

- **Learn the calendar.** Change windows, freezes (quarter end, peak season), approval lead times.
- **Make changes small and reversible.** A change you can undo in five minutes gets approved
  faster than one you cannot.
- **Treat prompts, model ids, schemas and retrieval indexes as code.** Version them, review them,
  deploy them through the same pipeline. A prompt edit in a dashboard with no history is a
  production incident waiting for a reason.
- **Ship behind a flag** and ramp: a few users, then a team, then everyone.
- **Pin the model id** and test on a newer one before you move. Never let "latest" change under
  the customer.
- **Write the change request for the reviewer:** what changes, why, risk, test evidence, rollback.

> "I would like to deploy Thursday in the 10:00 window, to the pilot group of 12 agents only. The
> change is one prompt revision; the eval score is 91% against 89% today. If error rate passes 5%
> or the pilot agents report bad suggestions, we flip the flag and the previous version serves
> again within five minutes."

## 8. Rollback: decide before you need it

```mermaid
flowchart TD
    A["Alert or user report"] --> B{"Is harm ongoing?"}
    B -->|"yes"| C["Stop the bleeding<br/>flag off or route to a human"]
    B -->|"no"| D["Gather evidence<br/>request ids, first bad time"]
    C --> D
    D --> E{"Did anything change<br/>in the last 24 hours?"}
    E -->|"prompt, model, config or data"| F["Roll back that one thing"]
    E -->|"nothing"| G["Look upstream<br/>provider status, gateway, quotas"]
    F --> H["Verify with the eval smoke set"]
    G --> H
    H --> I["Write the timeline<br/>postmortem template"]
```

For a rollback to work in five minutes, these must be **independently versioned and switchable**:

| Thing | How you roll it back |
|---|---|
| Prompt and few-shot examples | previous version in the repo or config store, selected by a version field |
| Model id | a config value, not a string buried in code |
| Retrieval index or data snapshot | keep the previous index alive until the new one is proven |
| Feature itself | a flag that turns the AI path off and falls back to the old manual process |
| Application code | the normal pipeline's previous release |

Rollback is the first move; root cause comes after. Afterwards write the
[postmortem](templates/postmortem.md) without blame, and add the new risk to the
[risk register](templates/risk-register.md).

---

## ✅ Checkpoint

<details>
<summary><b>1.</b> Your app works from the bastion host but times out from the deployed container. Which rungs do you check first?</summary>

Rungs 1 to 4: DNS from inside the container, TCP connect, the proxy environment variables (they
often exist on the host but not in the container), and TLS inspection. The difference between the
two places points at configuration the container lacks, not at the model.
</details>

<details>
<summary><b>2.</b> The proxy returns an HTML page with status 403. Is that the model provider rejecting you?</summary>

No. A provider error is a JSON body with a request id. HTML means the proxy blocked the request,
usually because the hostname is not on the egress allowlist. Ask the proxy owner to add it.
</details>

<details>
<summary><b>3.</b> Name three things that must be independently rollback-able, and why.</summary>

Any three of: prompt version, model id, retrieval index or data snapshot, the feature flag,
application code. Changing one at a time lets you find and undo the cause. If a prompt change is
bundled with a code release you must roll back both to undo either.
</details>

<details>
<summary><b>4.</b> Why should a customer engineer, not you, run the runbook fire drill?</summary>

Because you carry knowledge the runbook does not. Their stumbles show exactly which sentences are
missing. If you drive, the drill proves only that you can fix it.
</details>

## 🧭 Field notes

- **Ask for a test environment that matches production's network rules**, not just its data. "It
  worked in staging" means nothing if staging had open internet access.
- **Keep an "access and approvals" log** from day one: what you asked for, who owns it, when. It
  doubles as your risk register's source and explains delays to the sponsor.
- **Make the first deployment boring.** One user group, one flag, one dashboard. Excitement belongs
  in the demo, not the cutover.
- **Never be the only person who can redeploy.** If you are, the project is not deployed, it is
  hosted by you.
- **Pin and record versions** (model id, prompt, schema, index) in every log line. It turns "it
  got worse last week" into a diff.

## ➡ Next

[08 · Handoff and enablement](08-handoff-and-enablement.md): once it runs in their environment,
make it theirs.
