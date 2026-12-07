"""Lesson 2 -- a READ-ONLY MCP server over the fictional Acme orders database.

    uv run python modules/13_mcp/lesson_02_acme_orders.py

The customer's ask: "let our support agents ask Claude about orders". The safe answer is a
server that can only READ, enforced by the database, not just by good intentions.
This lesson imports ``acme_db.py`` (the data, given) and builds a small server on top of it.
"""

import logging
import sqlite3
import threading
from typing import Any

import anyio
from acme_db import make_demo_db
from mcp import Client
from mcp.server.mcpserver import MCPServer
from mcp_types import TextContent, TextResourceContents, ToolAnnotations

from academy.runner import header, note, run, step


def text_of(block: object) -> str:
    """Narrow one MCP content block to its text. Blocks can also be images, audio or links."""
    assert isinstance(block, (TextContent, TextResourceContents)), type(block).__name__
    return block.text


READ_ONLY = ToolAnnotations(
    read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False
)


def build_server(conn: sqlite3.Connection) -> MCPServer:
    server = MCPServer("acme-orders-demo", log_level="WARNING")

    @server.tool(annotations=READ_ONLY)
    def status_counts() -> dict[str, Any]:
        """How many Acme orders are in each status (pending, paid, shipped, ...)."""
        rows = conn.execute("SELECT status, COUNT(*) FROM orders GROUP BY status").fetchall()
        return {status: n for status, n in rows}

    @server.tool(annotations=READ_ONLY)
    def latest_orders(limit: int = 3) -> list[str]:
        """The newest Acme orders as short text lines."""
        sql = "SELECT id, status, placed_on FROM orders ORDER BY placed_on DESC LIMIT ?"
        return [f"{i} {s} {d}" for i, s, d in conn.execute(sql, (min(limit, 10),))]

    @server.tool()
    def which_thread() -> str:
        """Report the thread the tool function runs in."""
        return threading.current_thread().name

    return server


async def demo() -> None:
    conn = make_demo_db()

    step("1. Make the DATABASE refuse writes (a tool list is a promise; this is a guarantee)")
    scratch = make_demo_db()
    scratch.execute("UPDATE orders SET status = 'refunded'")  # nothing stops this yet
    print(
        "before: all orders refunded ->",
        scratch.execute("SELECT DISTINCT status FROM orders").fetchall(),
    )
    conn.execute("PRAGMA query_only = ON")
    try:
        conn.execute("UPDATE orders SET status = 'refunded'")
    except sqlite3.OperationalError as exc:
        print("after : the write is refused ->", exc)
    note(
        "For a database FILE, open it read-only too: sqlite3.connect('file:acme.db?mode=ro', uri=True)."
    )

    async with Client(build_server(conn)) as client:
        step("2. List the tools: the annotations tell hosts these are safe to auto-approve")
        for tool in (await client.list_tools()).tools:
            a = tool.annotations
            print(f"{tool.name:14} read_only={a.read_only_hint if a else None}")

        step(
            "3. Structured output vs text: a dict comes back as data, a list as one block per item"
        )
        counts = await client.call_tool("status_counts", {})
        print("status_counts.structured_content:", counts.structured_content)
        latest = await client.call_tool("latest_orders", {"limit": 2})
        print("latest_orders.content blocks    :", [text_of(block) for block in latest.content])

        step("4. The worker-thread gotcha: sync tools do NOT run on the main thread")
        thread = await client.call_tool("which_thread", {})
        print(
            "main thread:",
            threading.current_thread().name,
            "| tool ran in:",
            text_of(thread.content[0]),
        )

    strict = sqlite3.connect(":memory:")  # the default: usable only from the thread that made it
    strict.execute("CREATE TABLE orders (id TEXT, status TEXT, placed_on TEXT)")
    logging.getLogger("mcp").setLevel(logging.CRITICAL)
    async with Client(build_server(strict)) as client:
        broken = await client.call_tool("status_counts", {})
    print("check_same_thread=True ->", broken.is_error, repr(text_of(broken.content[0])))
    note(
        "The model only sees 'Error executing tool'; the real SQLite error is in the server log. That is deliberate."
    )
    note(
        "Fix: check_same_thread=False for a read-only demo; one connection per call (or a pool) in production."
    )


def main() -> None:
    header(
        "Lesson 2 - Acme orders, read-only",
        "Database-level read-only, annotations, and one famous gotcha.",
    )
    anyio.run(demo)


if __name__ == "__main__":
    run(main)
