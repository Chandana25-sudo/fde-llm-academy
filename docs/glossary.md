# Glossary

Plain-words definitions, roughly alphabetical. *(Module)* shows where it is taught.

| Term | Meaning |
|---|---|
| **Agent** | An LLM in a loop that can call tools until it decides it is done. *(09)* |
| **Air-gapped** | A network with no internet access. Common in regulated customers. *(fde/07)* |
| **BM25** | A classic keyword-ranking formula; the strong baseline for search. *(10)* |
| **Chunk** | A piece of a document sized for retrieval. *(10)* |
| **Citation** | A pointer from an answer to the source passage that supports it. *(10)* |
| **Content block** | One item in a response's `content` list: text, thinking, tool_use, … *(07)* |
| **Context window** | The most tokens a model can read and write in one request. *(07)* |
| **Cosine similarity** | A score for how closely two vectors point the same way. *(10)* |
| **DACI** | Decision framework: Driver, Approver, Contributors, Informed. *(fde/05)* |
| **Discovery** | The early customer conversations that define the real problem. *(fde/04)* |
| **Effort** | `output_config.effort`: how hard Claude thinks; trades quality for cost and speed. *(07)* |
| **Embedding** | A list of numbers that represents meaning, so similar things are close. *(10)* |
| **Engagement** | A customer project from discovery to handoff. *(engagements)* |
| **Eval** | A repeatable test of model behaviour on a labelled set. *(11)* |
| **FDE** | Forward Deployed Engineer: embedded with customers, builds and ships for their context. *(fde/01)* |
| **Few-shot** | Putting worked examples in the prompt. *(08)* |
| **Golden set** | A trusted, labelled dataset used to evaluate. *(11)* |
| **Grounding** | Making answers rely on supplied sources, not on memory. *(10)* |
| **Guardrail** | A limit that keeps a system safe: step caps, allowlists, approvals. *(09)* |
| **Hallucination** | A confident answer that is not supported by facts or sources. *(10)* |
| **Idempotent** | Safe to run twice with the same result. Vital for loads and retries. *(06, 12)* |
| **JSON Schema** | A machine-readable description of data shape. Tool inputs use it. *(02, 09)* |
| **LLM-as-judge** | Using a model to grade another model's output. *(11)* |
| **MCP** | Model Context Protocol: a standard way to expose tools and data to models. *(13)* |
| **max_tokens** | The ceiling on how many tokens a reply may contain. *(07)* |
| **Non-determinism** | The same input can give different outputs. Explain this to customers early. *(fde/05)* |
| **p95 latency** | The time 95% of requests beat; the slow tail users feel. *(12)* |
| **Prompt caching** | Re-using a repeated prompt prefix at a fraction of the price. *(12)* |
| **Prompt injection** | Untrusted text that tries to give the model new instructions. *(08, 12)* |
| **Pydantic** | Python data validation; "the zod of Python". *(02)* |
| **RAG** | Retrieval-augmented generation: fetch relevant text, then answer from it. *(10)* |
| **Rate limit (429)** | The API asking you to slow down. The SDK retries it. *(07)* |
| **Regression gate** | A CI check that fails if quality drops below a baseline. *(11)* |
| **Runbook** | A how-to for operating and fixing a system at 3 a.m. *(fde/07)* |
| **SOW** | Statement of work: what will be delivered, by when, for whom. *(fde/04)* |
| **SSE** | Server-Sent Events: one-way streaming over HTTP, used for token streaming. *(14)* |
| **stop_reason** | Why generation ended: end_turn, max_tokens, tool_use, refusal, … *(07)* |
| **Structured output** | A reply that matches a schema you defined, parsed into an object. *(08)* |
| **System prompt** | Standing instructions sent separately from the conversation. *(07)* |
| **Token** | A chunk of text (roughly ¾ of a word) that models read and bill by. *(07)* |
| **Tool use** | Claude asking your code to run a function and return the result. *(09)* |
| **uv** | A fast Python package and project manager. *(00)* |
| **Usage** | The token counts in a response; the basis of cost. *(07)* |
