# Runbook: Acme Support triage copilot

> Start from the FDE template: [`runbook.md`](../../../fde/templates/runbook.md). A runbook is
> written for the person who is paged at 2 a.m. and was NOT in the project. Write for them.
> Fill every section: replace each placeholder line with real content and delete the prompt
> comments.

## Overview

<!-- PROMPT: What does the service do, in three sentences? Who owns it on the customer side now?
     Link the repo, the dashboard and the eval baseline. -->

TODO

## Architecture

<!-- PROMPT: Paste or redraw the pipeline (redact -> classify -> rules -> ground -> draft) and name
     each external dependency: model API, helpdesk, knowledge base, secrets store. -->

TODO

## Configuration and secrets

<!-- PROMPT: Every setting and environment variable (model ids, thresholds, KB path, API key
     source). Where do keys live, who can rotate them, and how is a rotation done without
     downtime? NEVER paste a key here. -->

TODO

## Deploy and rollback

<!-- PROMPT: The exact steps to deploy a new version and to roll back in under 10 minutes. How do
     you switch the copilot off for everyone (a feature flag?) without breaking the helpdesk? -->

TODO

## Monitoring and alerts

<!-- PROMPT: Which signals tell you it is healthy: error rate, escalation rate, "no grounded
     answer" rate, p95 latency, cost per ticket. Give a normal range and a threshold for each, and
     who gets paged. -->

TODO

## Common failures

<!-- PROMPT: A table: symptom | likely cause | what to do. Include at least: API errors / rate
     limits, every ticket suddenly escalated, drafts citing wrong articles, cost spike, an
     injection attempt in the wild. -->

TODO

## Changing the prompt or the model

<!-- PROMPT: The procedure for any prompt/model change: run the eval, compare to the baseline,
     the regression gate rules, who approves, how you roll out (shadow mode first?). -->

TODO

## Data handling

<!-- PROMPT: What personal data is redacted, what is logged, for how long, who can read the logs.
     What happens on a deletion request? -->

TODO

## Contacts and escalation

<!-- PROMPT: Names or roles, not personal emails: the Acme owner, the platform on-call, the model
     provider's support route, the security contact. -->

TODO
