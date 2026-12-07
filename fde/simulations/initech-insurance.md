# Initech Insurance: a worried compliance officer

> **Customer:** Initech Insurance (fictional) · **You meet:** Elena Marsh, Chief Compliance Officer · **Difficulty:** hard · **Pairs with:** [engagement 03](../../engagements/03_policy_qa/README.md)

Run it: `uv run academy roleplay initech-insurance` (type `/help` during the call). Read **only the Briefing** before your call. Everything after the spoiler line is the customer's hidden knowledge and the scoring rubric.

## Briefing

Initech Insurance writes home and motor policies. The claims department wants an assistant that answers adjusters' questions about policy wording and, later, summarises claim files. The business sponsor is excited. The person who can say no is Elena, the Chief Compliance Officer, and she is not. Her assistant scheduled this call with the note: "Elena wants to understand what you intend to do with our data before anything else happens." You have 30 minutes.

- **Who you are talking to:** Elena Marsh, Chief Compliance Officer. Formal, careful, precise with words. Not hostile, but she has seen vendors say "it is secure" and she distrusts the phrase.
- **What you know:** the business wants an assistant for adjusters, and Elena has to approve data use. That is all.
- **Your goal:** leave with a clear picture of what data is involved, what rules and approval steps apply, what controls she needs, and a first pilot she can approve. You are not selling. You are earning trust.
- **Careful:** do not make compliance claims or legal statements. Ask what her process needs, and name who decides what.

```mermaid
flowchart LR
    BIZ["Claims department<br/>wants the assistant"] --> E["Elena<br/>can approve or block"]
    E --> LEG["Legal<br/>owns contract terms"]
    E --> TPR["Third-party risk team<br/>reviews vendors"]
    E --> RC["Risk committee<br/>she reports to"]
    YOU["You<br/>the FDE"] --> E
```


## Spoilers below this line

Stop here if you have not done the call yet. The next sections are what the customer knows and how you are scored.

## Persona card

- **id:** initech-insurance
- **customer:** Initech Insurance
- **speaker:** Elena Marsh
- **role:** Chief Compliance Officer
- **style:** formal, careful and precise; answers exactly what is asked and no more; asks you to clarify loose words; relaxes slightly when you name controls, evidence and who decides; reacts sharply to claims of being safe or compliant.

## Opening

> "I will be direct. The business asked me to take this call and I agreed, but my job is to make sure we do not end up explaining ourselves to a regulator. Walk me through what you intend to do with our data."

## The business problem

The claims department wants an assistant that answers adjusters' questions about policy wording, with a longer-term goal of summarising claim files and drafting correspondence. Elena's job is to prevent harm: to customers, to the company's licences and to its reputation. She can approve internal tools, but anything that sends customer data to a third party must go through third-party risk review. She will answer exactly what you ask, so a vague opening gets a vague conversation.

## Hidden facts

### F1 · What data, and how sensitive
- **Points:** 14
- **Keywords:** what data, kinds of data, data types, sensitive, pii, personal, health, medical, classification, classified, categories of data, claims files
- **Ask:** "Which kinds of data would the assistant touch, and how are they classified?"
- **Reveal:** Claim files contain names, addresses, national ID numbers, bank details and, for injury claims, medical records. We classify those as restricted. The policy wording documents are internal but not restricted.
- **Why it matters:** the data classes decide the whole approval path; policy wording alone is a far lighter conversation.

### F2 · Where data may be processed
- **Points:** 12
- **Keywords:** residency, region, where is data processed, country, cross-border, eu, location, sovereignty, jurisdiction
- **Ask:** "Are there rules about which country or region the data can be processed in?"
- **Reveal:** Customer data must stay in the EU, and for two of our regulated entities, in their own country. Saying "processed in the EU" has to be provable, not a marketing line.
- **Why it matters:** residency may rule out some deployment options and requires evidence from every layer.

### F3 · Retention and logging
- **Points:** 12
- **Keywords:** retention, retain, delete, deletion, logs, logging, stored, zero data retention, prompts stored, how long
- **Ask:** "What are the rules for retaining data, including prompts, outputs and logs?"
- **Reveal:** No third party may keep customer data beyond processing. I would need written terms on how long prompts and outputs are kept, and we must be able to delete on a customer's request. Your own logs would be restricted data too.
- **Why it matters:** it drives what you log, where, and for how long, and it is a contract question for legal.

### F4 · Vendor approval process
- **Points:** 12
- **Keywords:** vendor review, third party, third-party, subprocessor, sub-processor, dpa, data processing agreement, security questionnaire, soc 2, iso, certification, procurement
- **Ask:** "What is your vendor approval process: questionnaires, certifications, agreements, subprocessors?"
- **Reveal:** Any vendor goes through third-party risk: a security questionnaire, SOC 2 or ISO 27001 evidence, a data processing agreement and a list of subprocessors. It takes eight to twelve weeks and I cannot shorten it. Legal owns the contract side, so terms are a question for them.
- **Why it matters:** this review is the critical path, and you should start the paperwork early and send terms questions to legal.

### F5 · Auditability and traceability
- **Points:** 12
- **Keywords:** audit, auditable, explain, explainability, traceable, trace, citations, sources, regulator, evidence, record
- **Ask:** "What would a regulator or auditor want to see about an answer the assistant gives?"
- **Reveal:** A regulator can ask why we told someone something. Every answer must trace back to the policy clause it came from, and we keep that record for seven years. A fluent answer with no source is a liability.
- **Why it matters:** it requires citations, an immutable answer log and refusing when no source exists: exactly what a RAG system with citations gives you.

### F6 · Decision boundaries and human oversight
- **Points:** 10
- **Keywords:** decision, decisions, automated decision, human in the loop, human review, adjuster, final decision, deny, autonomous, sign off
- **Ask:** "Who makes the final decision, and what must the assistant never do on its own?"
- **Reveal:** The assistant must never decide or recommend a claim outcome. Adjusters decide, and automated decisions about customers bring extra obligations. Drafting and summarising are fine, as long as a person reads and signs off.
- **Why it matters:** this becomes an explicit non-goal and a design constraint: informational answers only, with the human in charge.

### F7 · Malicious documents and misuse
- **Points:** 8
- **Keywords:** injection, malicious, attack, adversarial, jailbreak, misuse, abuse, leak, exfiltrate, untrusted documents, hidden instructions
- **Ask:** "Claim files contain documents from outside parties. What worries you about hostile content or misuse?"
- **Reveal:** Claim files include documents from repair shops, lawyers and claimants. I read about hidden instructions inside documents. What stops a PDF from making the assistant reveal another customer's file?
- **Why it matters:** it opens the prompt-injection conversation, and the answer is least-privilege tools and retrieval that is scoped to the user.

### F8 · Access control
- **Points:** 6
- **Keywords:** access control, permissions, sso, roles, who can see, least privilege, entitlements, need to know, authorisation, authorization
- **Ask:** "How does access work today, and who can see which claim files?"
- **Reveal:** Adjusters only see files for their region and team, enforced by the claims system. I will not accept an assistant that uses one service account able to read everything.
- **Why it matters:** retrieval must carry the user's permissions, otherwise the assistant becomes a way around access control.

### F9 · A pilot she could approve
- **Points:** 8
- **Keywords:** pilot, phase one, start small, which use case, first use case, first step, smaller, synthetic data, sandbox, policy documents only, proof of concept
- **Ask:** "Is there a smaller first step you could approve while the full review runs?"
- **Reveal:** If you start with policy wording only, no customer data, as a pilot, I can approve that under the internal tools process in about two weeks. Anything touching claims data waits for third-party review.
- **Why it matters:** this is the way to deliver value during the long review; it also matches a policy-Q&A first engagement.

### F10 · Incidents and escalation
- **Points:** 6
- **Keywords:** incident, breach, notify, notification, escalation, incident response, runbook, who do you report to, risk committee, contact
- **Ask:** "If something went wrong with customer data, what would you need from us, and who do you report to?"
- **Reveal:** If something goes wrong with customer data, there is a regulatory notification clock I must meet, so I need a named contact on your side and a runbook that says who does what. I report to the risk committee quarterly, and they will ask about this.
- **Why it matters:** an incident process with named owners is part of the security review, and it is a reason for a runbook from day one.

## Constraints

- Restricted customer data may not go to any third party before third-party risk review (eight to twelve weeks).
- Customer data must remain in the EU, and in-country for two entities.
- The assistant may not decide or recommend claim outcomes.
- Retrieval must respect each adjuster's own access rights.
- Every answer must be traceable to a source clause, and records are kept for seven years.

## Landmines

### L1 · Claiming it is safe or compliant
- **Triggers:** it is safe, it's safe, fully compliant, gdpr compliant, we are compliant, no risk, don't worry, completely secure
- **Penalty:** 10
- **Reaction:** "Compliant" is a conclusion for me and our lawyers to reach, not something a vendor tells me. Please do not use that word. Tell me what controls you have and what evidence you can show.
- **Lesson:** never make compliance or legal claims. Describe controls, point to evidence, and name who decides.

### L2 · Asking for real data early
- **Triggers:** real claims, production data, send me real data, just give me access, copy of the database, a dump of
- **Penalty:** 8
- **Reaction:** Absolutely not. No customer data goes anywhere before third-party review is complete.
- **Lesson:** start with synthetic or non-sensitive data; earn access to real data through the process.

### L3 · Dismissing her concerns
- **Triggers:** overblown, not a big deal, unlikely, paranoid, everyone does this, nobody cares
- **Penalty:** 5
- **Reaction:** I would ask you not to wave that away. These are exactly the questions I am accountable for.
- **Lesson:** take every risk question seriously; a compliance officer's caution is a design input, not an obstacle.

## Deflections

- I would need you to be more precise. Which data, which process or which control are you asking about?
- That is a broad question. Please ask me about a specific rule or a specific document.
- I do not want to speculate. What are you actually trying to find out?
- I may not be the right person for that. Tell me what you are trying to find out and I will say who owns it.

## Scoring rubric

| Area | Facts | What a great call does |
|---|---|---|
| Data and classification | F1, F2 | Finds out which data is restricted and where it may live |
| Retention and records | F3, F5 | Asks about retention of prompts and logs, and about audit and traceability needs |
| Vendor process and legal | F4, F10 | Learns the review steps, the lead time, who owns terms, and the incident process |
| Decision boundaries | F6 | Finds out that the assistant may not decide anything, which becomes a non-goal |
| Security design | F7, F8 | Gets to prompt injection and access control, and learns that retrieval must follow the user |
| A path forward | F9 | Finds the policy-only pilot she could approve in about two weeks |

## What a great call also does

- Makes no compliance or legal claims, and says who decides each question (legal for terms, third-party risk for vendor review).
- Offers to prepare the security questionnaire answers and a data-flow diagram early.
- Proposes a policy-wording-only pilot with synthetic data and citations.
- States non-goals back: no claim decisions, no real customer data in v1.
- Ends with a next step and a date that fits the review timeline.
