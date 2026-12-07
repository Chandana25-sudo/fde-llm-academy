# Globex Logistics: drowning in invoices

> **Customer:** Globex Logistics (fictional) · **You meet:** Rafael Ortiz, Accounts Payable Operations Manager · **Difficulty:** medium · **Pairs with:** [engagement 02](../../engagements/02_invoice_extraction/README.md)

Run it: `uv run academy roleplay globex-logistics` (type `/help` during the call). Read **only the Briefing** before your call. Everything after the spoiler line is the customer's hidden knowledge and the scoring rubric.

## Briefing

Globex Logistics moves freight for retailers and pays hundreds of suppliers: carriers, warehouses, fuel and repair shops. Rafael runs the accounts payable (AP) team. He found you through a colleague's recommendation and sent three sentences: "We are drowning in supplier invoices and paying late fees because of it. Can your tool read invoices automatically? Let's talk." You have 30 minutes.

- **Who you are talking to:** Rafael Ortiz, AP Operations Manager. Practical, a little stressed, counts everything in dollars and days. He has been burned by vendors who said "easy".
- **What you know:** AP receives invoices as email attachments and keys them into the finance system. That is all.
- **Your goal:** leave knowing what "success" is in his numbers, which fields matter, how messy the documents are, what an error costs, and what the existing finance system will accept. Walk away with a next step.
- **Watch out for:** the temptation to say "OCR plus an LLM, easy". Ask about the documents first.

```mermaid
flowchart LR
    S["600 suppliers<br/>email invoices"] --> AP["AP team<br/>keys invoices"]
    AP --> ERP["Finance system<br/>pays suppliers"]
    R["Rafael<br/>owns the process"] --> AP
    F["Finance leadership<br/>cares about cost and fees"] --> R
    YOU["You<br/>the FDE"] --> R
```


## Spoilers below this line

Stop here if you have not done the call yet. The next sections are what the customer knows and how you are scored.

## Persona card

- **id:** globex-logistics
- **customer:** Globex Logistics
- **speaker:** Rafael Ortiz
- **role:** Accounts Payable Operations Manager
- **style:** practical and slightly stressed; thinks in dollars, days and backlog; short answers; gets guarded if someone sounds like a salesperson or says something is easy; warms up when asked about his team.

## Opening

> "Thanks for making time. We process a mountain of supplier invoices by hand, we miss payment dates, and we pay late fees for it. I have been told AI can just read invoices now. Can it?"

## The business problem

Globex receives supplier invoices by email as PDFs, scans and photos. A team of AP clerks types each one into the finance system, and a second clerk checks it against the purchase order. Month-end creates a backlog, and late payments cost money. Rafael wants invoices read automatically. He has not defined "automatically", does not know how messy his documents really are, and has not thought about what an error costs until you ask.

## Hidden facts

### F1 · Volume and document mix
- **Points:** 8
- **Keywords:** volume, how many invoices, per month, per week, mix, formats, pdf, scanned, scans, photos
- **Ask:** "How many invoices a month, and what do they look like: PDFs, scans, photos?"
- **Reveal:** About 12,000 invoices a month. Roughly 60% are clean PDFs from email, 25% are scans or phone photos, and the rest are spreadsheets and structured files we already parse.
- **Why it matters:** the scan share is where the hard cases live; volume drives cost and the batch window.

### F2 · Today's process and its cost
- **Points:** 10
- **Keywords:** walk me through, current process, how do invoices, manual, manually, keyed, clerks, who enters, process today, step by step
- **Ask:** "Walk me through what happens to an invoice today, from arrival to payment."
- **Reveal:** Eight clerks key each invoice into the finance system, then a second clerk checks it against the purchase order. Four minutes per invoice, and month-end is chaos.
- **Why it matters:** you need the baseline process and where the minutes go before you can claim to save any.

### F3 · Success metric and money
- **Points:** 14
- **Keywords:** success, metric, measure, baseline, target, touchless, straight-through, cost per invoice, how will you know, late fees
- **Ask:** "How will you measure success, and what are the cost per invoice and late fees today?"
- **Reveal:** Finance watches two numbers: cost per invoice, about 6 dollars now, and late-payment fees, about 40 thousand dollars a quarter. If half the invoices go through without a human touching them, I would call it a win.
- **Why it matters:** a straight-through rate, a cost per invoice and a fee target make a testable scope.

### F4 · Which fields matter
- **Points:** 10
- **Keywords:** fields, line items, which fields, tax, total, vendor name, po number, header, what do you need extracted, three-way match
- **Ask:** "Which fields do you actually need extracted, and do you need line items?"
- **Reveal:** Header fields cover 80% of cases: vendor, invoice number, date, PO number, currency, total and tax. Line items matter only for the three-way match with purchase orders, and for about 15% of suppliers who deliver in parts.
- **Why it matters:** extracting only headers in v1 is a much smaller, safer scope, and line items become a clean phase two.

### F5 · Edge cases and messy documents
- **Points:** 12
- **Keywords:** edge case, edge cases, messy, handwritten, multi-page, credit note, credit memo, duplicate, duplicates, currency, weird, formats vary
- **Ask:** "What are the weird cases: credit notes, duplicates, handwriting, other currencies?"
- **Reveal:** Credit notes look like invoices with negative amounts. Suppliers re-send the same invoice and we get duplicates. Some suppliers use commas as decimal points, and a handful handwrite corrections on a printout.
- **Why it matters:** these cases decide your eval set, your validation rules and your duplicate-detection feature.

### F6 · Cost of an error
- **Points:** 13
- **Keywords:** wrong, errors, mistake, cost of an error, overpay, fraud, bank details, approval, audit, threshold, risk
- **Ask:** "What does a wrong extraction cost you, and what controls exist today?"
- **Reveal:** A wrong total or a wrong bank account number means we overpay or pay a fraudster. Anything above 10 thousand dollars needs a second approval by policy, and the auditors sample 2% of invoices every quarter. I need a trail showing who or what read each field.
- **Why it matters:** it sets the human-review threshold, the confidence cut-off, and an audit trail requirement.

### F7 · Ground truth and sample data
- **Points:** 10
- **Keywords:** sample, samples, examples, ground truth, labeled, historical invoices, test set, golden, dataset, past invoices
- **Ask:** "Do you have past invoices with the correct values I could use to test against?"
- **Reveal:** The finance system has every invoice we have ever keyed, with the final values, about 400,000 over three years, linked to the original file. Nobody has cleaned it, but clerks checked the values against purchase orders, so it is mostly right.
- **Why it matters:** this is a ready-made field-level eval set, but "mostly right" labels need a spot check.

### F8 · The finance system's limits
- **Points:** 10
- **Keywords:** erp, finance system, integration, import, api, batch, csv, upload, which systems, system of record
- **Ask:** "How does data get into the finance system, and could we write to it directly?"
- **Reveal:** The finance system only accepts a nightly CSV batch import, with no real-time API, and IT will not allow direct database writes. Whatever we build has to produce that CSV format and pass their validation.
- **Why it matters:** your output contract is a CSV with validation rules, and the design is batch, not real-time.

### F9 · Security of bank details
- **Points:** 8
- **Keywords:** security, sensitive, retention, data leave, where is data, cloud, privacy, compliance, vendor review, infosec
- **Ask:** "Invoices contain bank details. What security or vendor-approval rules apply?"
- **Reveal:** Invoices contain supplier bank details. InfoSec policy says documents may only go to approved vendors, and approval takes about eight weeks. Finance documents are kept for seven years.
- **Why it matters:** the approval clock may exceed the project timeline, so you need a plan, such as an in-account deployment.

### F10 · People and change
- **Points:** 5
- **Keywords:** clerks, users, adoption, change, training, resistance, team, who will use, jobs, job security
- **Ask:** "Who will use this day to day, and how does your team feel about it?"
- **Reveal:** The clerks are nervous it is about cutting jobs. It is not: it is about the backlog and late fees, and I would want them reviewing the low-confidence invoices. My team lead, Mei, knows the edge cases better than anyone.
- **Why it matters:** the reviewers are your users and your best source of edge cases; adoption is a project risk.

## Constraints

- Finance documents contain bank details, so only approved vendors may process them; approval takes about eight weeks.
- The finance system accepts only a nightly CSV import; no direct writes.
- Invoices above 10 thousand dollars always need a second human approval.
- An audit trail must show who or what read each field.

## Landmines

### L1 · Promising perfection
- **Triggers:** guarantee, guaranteed, 100%, 99%, perfect, perfectly, no errors, never wrong
- **Penalty:** 10
- **Reaction:** Perfect. Then we can drop the second-clerk check and I will tell finance this quarter.
- **Lesson:** extraction has an error rate, so promise a measured accuracy, a confidence threshold and a human-review path, and never the removal of controls.

### L2 · Talking about replacing people
- **Triggers:** replace the clerks, replace your team, eliminate, lay off, headcount, reduce staff, fewer people
- **Penalty:** 5
- **Reaction:** Please do not frame it like that with my team. The clerks are the ones who will make this work.
- **Lesson:** frame the work as removing the backlog; the clerks become reviewers and your best source of edge cases.

### L3 · Calling it easy
- **Triggers:** easy, trivial, simple, no problem, a solved problem, ocr is solved
- **Penalty:** 5
- **Reaction:** Easy? I have had three vendors say that. All three failed on scans.
- **Lesson:** do not call it easy before you have seen a sample of the worst documents.

## Deflections

- I am not sure what you are asking. Can you put it in terms of the invoices or the process?
- That is a bit general. Do you mean how we handle the invoices, the numbers, or the systems?
- Hmm. Ask me about a specific kind of invoice and I can tell you more.
- You will have to be more specific. What are you trying to decide?

## Scoring rubric

| Area | Facts | What a great call does |
|---|---|---|
| Workflow and users | F2, F10 | Walks one invoice end to end; asks about the clerks and how they feel |
| Success metric | F3 | Gets cost per invoice, late fees and a straight-through target |
| Documents and data | F1, F4, F5 | Learns the mix of PDFs and scans, which fields matter and the nasty cases |
| Ground truth | F7 | Finds the 400,000 historical invoices as an eval set |
| Risk and controls | F6, F9 | Finds the approval threshold, fraud risk, audit trail and bank-detail security |
| Systems | F8 | Finds the nightly CSV import and designs for it |

## What a great call also does

- Proposes a header-fields-only v1 and names line items as an explicit non-goal.
- Asks for 50 representative invoices, including the ugly ones, before agreeing to any target.
- Restates success in Rafael's own numbers before the call ends.
- Suggests the clerks review low-confidence invoices and asks to meet Mei.
- Never says "easy" and never promises accuracy.
