# Handoff checklist: Acme Support triage copilot

> Start from the FDE template: [`handoff-checklist.md`](../../../fde/templates/handoff-checklist.md).
> A handoff is done when the customer can run, change and pay for the system without you.
> Tick a box only when you have SEEN it work. Write `N/A: <why>` instead of leaving a box empty.

## Code and repository

<!-- PROMPT: Add the items that apply to this build. Examples are below; adapt them. -->

- [ ] The repo is in the customer's organisation and the build passes there
- [ ] A new engineer can run the test suite offline in under 10 minutes
- [ ] TODO: add two more items specific to this project

## Evals and quality

- [ ] The labelled set and the baseline report are committed
- [ ] The regression gate runs in CI and the customer has seen it fail on purpose
- [ ] TODO: who owns growing the labelled set, and how often?

## Operations

- [ ] The runbook is complete and was reviewed by the person who will be on call
- [ ] Alerts exist for error rate, escalation rate and cost per ticket
- [ ] TODO: rollback was rehearsed on (date)

## Security and data

- [ ] No keys in the repo; the customer rotated the keys we used during the project
- [ ] The PII redaction rules were reviewed by the customer's security team
- [ ] TODO: log retention agreed and configured

## People

- [ ] A hands-on training session was held (date and attendees)
- [ ] The customer owner has run a prompt change through the eval gate without help
- [ ] TODO: open questions and follow-ups, each with an owner

## Sign-off

<!-- PROMPT: Who accepted the handoff, on which date, and what is the 30-day support
     arrangement after it? -->

TODO
