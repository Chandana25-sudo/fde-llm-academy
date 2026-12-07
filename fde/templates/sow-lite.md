# Template · SOW-lite (statement of work, plain English)

> **When to use:** after the [one-page scope](one-page-scope.md) is agreed, when the customer needs something a bit more formal: deliverables, acceptance, who does what.
> **Who reads it:** sponsor, procurement or project manager, your own account team.
> **Important:** this is a working agreement in plain language, not a contract. Commercial terms, liability and legal wording belong to your company's legal and contracts people. Ask them what, if anything, replaces or wraps this page.

```mermaid
flowchart LR
    D["Discovery"] --> S["Scoping"]
    S --> B["Build"]
    B --> E["Eval"]
    E --> P["Deploy"]
    P --> H["Handoff"]
    H --> X["Expand"]
    classDef here fill:#fde68a,stroke:#b45309,color:#111
    class S here
```

Copy everything below the line.

---

# `<Project>` · working agreement · v`<1>`

**Between:** `<Customer>` and `<Your company>` · **Period:** `<start>` to `<end>` · **Scope page:** `<link to one-page scope>`

## 1. Purpose (one sentence)

`<We will deliver X so that Y by Z.>`

## 2. Deliverables and acceptance

| # | Deliverable | Done means (acceptance test) | Accepted by |
|---|---|---|---|
| D1 | `<Working service in the customer's test environment>` | `<Runs the 200-example eval set; accuracy >= 85%>` | `<sponsor>` |
| D2 | `<Eval suite and report>` | `<Customer can re-run it with one command>` | `<data lead>` |
| D3 | `<Runbook and 2 training sessions>` | `<Customer on-call engineer resolves 2 staged incidents>` | `<ops lead>` |

## 3. Timeline

| Milestone | Date | Depends on |
|---|---|---|
| Kickoff and access granted | `<date>` | `<customer: accounts, sample data>` |
| Pilot start | `<date>` | `<security review passed>` |
| Handoff | `<date>` | `<acceptance of D1 to D3>` |

## 4. Who does what

| We provide | You provide |
|---|---|
| `<Build, evals, documentation, training>` | `<Named product owner, 4 hours per week>` |
| `<Weekly written status>` | `<Access, sample data, reviewer time within 3 working days>` |

## 5. Not included

`<Anything on the non-goals list, plus: ongoing support after handoff, new channels, changes to your ticketing configuration.>`

## 6. Changes

Either side can propose a change in writing. We reply with the effect on date, cost and risk within `<2>` working days. Nothing changes until both sides say yes in writing.

## 7. Commercial terms and legal

`<Owned by: account team and legal. Reference: contract or order form number.>`

---

### Worked example note (Globex Logistics, invoice extraction)

The line that mattered was D2's acceptance test. The first draft said "eval report delivered". The ops manager asked, "And if I want to run it myself next quarter?" It became "customer can re-run with one command", which changed the build: the eval had to be a script with a README, not a notebook.

Back to [the engagement lifecycle](../02-the-engagement-lifecycle.md)
