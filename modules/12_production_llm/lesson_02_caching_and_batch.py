"""Lesson 2 -- prompt caching and the Batch API, as they look on the wire.

    uv run python modules/12_production_llm/lesson_02_caching_and_batch.py

This lesson uses ``mock_api``: the REAL anthropic SDK over a scripted fake network, so you see
exactly what would be sent and how the real SDK parses the answers. (It never touches the internet,
and it behaves the same whether or not you have API credentials.)
"""

import hashlib
import json

import httpx2
from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
from anthropic.types.messages.batch_create_params import Request

from academy import config
from academy.fakes import message_json, mock_api
from academy.llm import text_of
from academy.runner import console, header, note, run, step

POLICY = "".join(f"Rule {i}: refunds over $100 need a manager's approval.\n" for i in range(1, 120))
SYSTEM = [{"type": "text", "text": POLICY, "cache_control": {"type": "ephemeral"}}]


def reply(text: str, request_id: str, **usage: int) -> httpx2.Response:
    body = message_json(text)
    body["usage"] = {"input_tokens": 0, "output_tokens": 40, **usage}
    return httpx2.Response(200, json=body, headers={"request-id": request_id})


def fingerprint(prefix: str) -> str:
    """Stand-in for 'the bytes of the cacheable prefix': any change gives a different value."""
    return hashlib.sha256(prefix.encode()).hexdigest()[:10]


def main() -> None:
    header(
        "Lesson 2 - Caching and batches", "What the request looks like, and what usage tells you."
    )

    # ------------------------------------------------------------------------------------ 1
    step("1. Mark the stable prefix with cache_control; read the result in usage")
    api = mock_api(
        reply(
            "Yes, up to $100.", "req_011CAAA", input_tokens=38, cache_creation_input_tokens=2_900
        ),
        reply("A manager decides.", "req_011CBBB", input_tokens=41, cache_read_input_tokens=2_900),
    )
    for question in ("Can I refund $80 myself?", "And $400?"):
        r = api.client.messages.create(
            model=config.SONNET,
            max_tokens=256,
            system=SYSTEM,  # type: ignore[arg-type]
            messages=[{"role": "user", "content": question}],
        )
        u = r.usage
        write = u.cache_creation_input_tokens or 0  # a missing field arrives as None, not 0
        read = u.cache_read_input_tokens or 0
        console.print(
            f"  {r._request_id}  input={u.input_tokens:<3} cache_write={write:<5} "
            f"cache_read={read:<5} output={u.output_tokens}"
        )
    sent = api.requests[1]["system"][0]
    console.print(f"  on the wire: system[0].cache_control = {json.dumps(sent['cache_control'])}")
    note(
        "Call 1 paid the write; call 2 read the same 2,900 tokens back. Put the changing part AFTER the marker."
    )

    # ------------------------------------------------------------------------------------ 2
    step("2. The silent invalidator: one changing byte in the prefix and every call is a miss")
    stable = [fingerprint(POLICY) for _ in range(2)]
    stamped = [fingerprint(f"Today is 2026-12-07 10:00:0{s}.\n{POLICY}") for s in (1, 2)]
    console.print(
        f"  stable prefix   : {stable[0]}  {stable[1]}   -> {'HIT' if stable[0] == stable[1] else 'miss'}"
    )
    console.print(
        f"  with a timestamp: {stamped[0]}  {stamped[1]}   -> {'HIT' if stamped[0] == stamped[1] else 'MISS'}"
    )
    note(
        "Timestamps, request ids, a shuffled tool list, unsorted JSON: all silent. Watch cache_read in usage."
    )

    # ------------------------------------------------------------------------------------ 3
    step("3. The Batch API: submit now, collect later, pay half")
    requests = [
        Request(
            custom_id=f"ticket-{n}",
            params=MessageCreateParamsNonStreaming(
                model=config.HAIKU,
                max_tokens=64,
                messages=[{"role": "user", "content": f"Classify ticket {n}"}],
            ),
        )
        for n in (1, 2, 3)
    ]
    batch_json = {
        "id": "msgbatch_mock_01", "type": "message_batch", "processing_status": "in_progress",
        "request_counts": {"processing": 3, "succeeded": 0, "errored": 0, "canceled": 0, "expired": 0},
        "ended_at": None, "created_at": "2026-12-07T01:00:00Z", "expires_at": "2026-12-08T01:00:00Z",
        "cancel_initiated_at": None, "results_url": None,
    }  # fmt: skip
    api = mock_api(batch_json)
    batch = api.client.messages.batches.create(requests=requests)
    console.print(
        f"  created {batch.id} status={batch.processing_status}; custom_ids sent: "
        f"{[r['custom_id'] for r in api.requests[0]['requests']]}"
    )

    done = {**batch_json, "processing_status": "ended", "ended_at": "2026-12-07T01:20:00Z",
            "results_url": "https://api.example.test/v1/messages/batches/msgbatch_mock_01/results",
            "request_counts": {"processing": 0, "succeeded": 2, "errored": 1, "canceled": 0, "expired": 0}}  # fmt: skip
    overloaded = {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}
    lines = [  # results arrive in ANY order, and some may have failed
        {
            "custom_id": "ticket-3",
            "result": {"type": "succeeded", "message": message_json("shipping")},
        },
        {
            "custom_id": "ticket-1",
            "result": {"type": "succeeded", "message": message_json("billing")},
        },
        {"custom_id": "ticket-2", "result": {"type": "errored", "error": overloaded}},
    ]
    jsonl = "\n".join(json.dumps(line) for line in lines).encode()
    api = mock_api(
        done, httpx2.Response(200, content=jsonl, headers={"content-type": "application/x-jsonl"})
    )
    answers, retry = {}, []
    for item in api.client.messages.batches.results("msgbatch_mock_01"):
        if item.result.type == "succeeded":
            answers[item.custom_id] = text_of(item.result.message)
        else:
            retry.append(item.custom_id)
    console.print(f"  arrival order: {[ln['custom_id'] for ln in lines]}")
    console.print(f"  by custom_id : {dict(sorted(answers.items()))}   to resubmit: {retry}")
    note(
        "Never match results to requests by position. Key by custom_id, and resubmit the failures."
    )


if __name__ == "__main__":
    run(main)
