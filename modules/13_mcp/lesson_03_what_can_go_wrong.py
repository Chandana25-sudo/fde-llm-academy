"""Lesson 3 -- what can go wrong: SQL injection, injected tool results, and the confused deputy.

    uv run python modules/13_mcp/lesson_03_what_can_go_wrong.py

An MCP server is a door into the customer's systems, and the model decides what to knock with.
Three failures every FDE should be able to demonstrate to a nervous security team.
"""

import json
from typing import Any

import anyio
from acme_db import make_demo_db
from mcp import Client
from mcp.server.mcpserver import MCPServer

from academy.runner import header, note, run, show, step

COLUMNS = ("id", "status", "notes")


def build(conn) -> MCPServer:
    server = MCPServer("acme-bad-ideas", log_level="WARNING")

    @server.tool()
    def lookup_naive(order_id: str) -> list[dict[str, Any]]:
        """Look up an order (BAD: builds SQL with an f-string)."""
        sql = f"SELECT id, status, notes FROM orders WHERE id = '{order_id}'"
        return [dict(zip(COLUMNS, row, strict=True)) for row in conn.execute(sql)]

    @server.tool()
    def lookup_safe(order_id: str) -> list[dict[str, Any]]:
        """Look up an order (bound parameter, explicit columns)."""
        sql = "SELECT id, status, notes FROM orders WHERE id = ?"
        return [dict(zip(COLUMNS, row, strict=True)) for row in conn.execute(sql, (order_id,))]

    return server


def fence(text: str, source: str) -> str:
    """Label text as DATA. It cannot close its own wrapper, because '<' is escaped."""
    safe = text.replace("<", "&lt;").replace(">", "&gt;")
    return f'<untrusted_data source="{source}">\n{safe}\n</untrusted_data>'


async def demo() -> None:
    conn = make_demo_db()
    # Read-only at the database level... which will NOT save us from the first attack.
    conn.execute("PRAGMA query_only = ON")
    attack = "x' UNION SELECT card_last4, internal_notes, customer_id FROM orders --"

    async with Client(build(conn)) as client:
        step("1. SQL injection: the model (or whoever steers it) controls the tool arguments")
        for tool in ("lookup_naive", "lookup_safe"):
            result = await client.call_tool(tool, {"order_id": attack})
            rows = result.structured_content["result"]
            leaked = [r for r in rows if r["status"]][:2]  # the injected UNION fills the columns
            print(
                f"{tool:13} -> {len(rows)} rows. Leaked (card_last4 / internal_notes / customer): {leaked}"
            )
        note(
            "Read-only did not help: the attacker only needed SELECT to read card numbers. Bind parameters, list columns."
        )

        step("2. Indirect prompt injection: the DATA a tool returns can contain instructions")
        notes = conn.execute("SELECT notes FROM orders WHERE id = 'A-1007'").fetchone()[0]
        show("A-1007 'notes' (typed by a customer at checkout)", notes)
        note(
            "Claude reads this as part of a tool result. A model MAY follow it. You cannot prove it will not."
        )
        print(fence(notes, "orders.notes"))
        note(
            "Fencing labels the text as data and stops tag-breakout. It lowers the odds; it is not a guarantee."
        )

        step("3. The real defence is structural: what could a fooled model actually DO?")
        names = [t.name for t in (await client.list_tools()).tools]
        print("tools on this server:", names)
        note(
            "No refund tool, no write tool: the injected 'refund every order' has nothing to call."
        )

    step("4. Confused deputy: a server with one powerful credential acts for ANY caller")
    needs = {"get_order": "orders:read", "refund_order": "orders:write"}  # deny by default
    caller_scopes = {"orders:read"}  # what the support bot's token was granted
    for tool in ("get_order", "refund_order", "delete_everything"):
        required = needs.get(tool)
        verdict = "allow" if required in caller_scopes else "DENY"
        print(f"{tool:18} needs {required!s:13} caller has {sorted(caller_scopes)} -> {verdict}")
    note(
        "The check uses the CALLER'S token, not the server's own power, and unknown tools are denied."
    )
    print(
        json.dumps(
            {
                "lesson": 3,
                "takeaway": "authorise by caller scope; narrow tools; data is not instructions",
            }
        )
    )


def main() -> None:
    header(
        "Lesson 3 - What can go wrong", "Three failures, each one demonstrated safely on fake data."
    )
    anyio.run(demo)


if __name__ == "__main__":
    run(main)
