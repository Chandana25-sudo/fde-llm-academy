"""Tests for module 13. Run:  uv run academy test 13

No network, no subprocess, no API key. The MCP server is tested two ways -- the same two ways you
would test one for a customer:

  1. the plain functions directly (fast, precise failure messages), and
  2. through an in-memory MCP ``Client`` that speaks the real protocol to your server object.
"""

from __future__ import annotations

import json
import sqlite3

import pytest
from mcp import Client
from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import CallToolResult, TextContent, TextResourceContents
from pydantic import AnyHttpUrl
from starlette.testclient import TestClient

SENSITIVE_VALUES = ("4242", "1111", "9999", "fraud check passed", "VIP: escalate")


def text_of(block: object) -> str:
    """Narrow one MCP content block to its text (blocks can also be images, audio or links)."""
    assert isinstance(block, (TextContent, TextResourceContents)), type(block).__name__
    return block.text


@pytest.fixture
def db(ex):
    """A fresh, un-hardened demo database for every test."""
    conn = ex.make_demo_db()
    yield conn
    conn.close()


def keys_of(value) -> set[str]:
    """Every dict key anywhere inside a JSON-like value."""
    if isinstance(value, dict):
        return set(value) | {k for v in value.values() for k in keys_of(v)}
    if isinstance(value, list):
        return {k for v in value for k in keys_of(v)}
    return set()


# ---------------------------------------------------------------------------- exercise 1 ----
def test_harden_blocks_writes(ex, db):
    conn = ex.harden_connection(db)
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("DELETE FROM orders")
    with pytest.raises(sqlite3.OperationalError):
        conn.execute("UPDATE orders SET status = 'refunded'")


def test_harden_still_reads_and_returns_the_same_connection(ex, db):
    assert ex.harden_connection(db) is db
    assert db.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 12


def test_harden_uses_named_rows(ex, db):
    ex.harden_connection(db)
    assert db.row_factory is sqlite3.Row, "set conn.row_factory = sqlite3.Row"
    assert db.execute("SELECT id FROM orders LIMIT 1").fetchone()["id"]


# ---------------------------------------------------------------------------- exercise 2 ----
def test_get_order_shape_and_total(ex, db):
    order = ex.get_order(db, "A-1001")
    assert order["id"] == "A-1001"
    assert order["status"] == "delivered"
    assert order["customer"] == {"name": "Ada Okafor", "email": "ada@globex.example"}
    assert order["total_usd"] == 105.0  # 2 x 45.00 + 1 x 15.00
    skus = [item["sku"] for item in order["items"]]
    assert skus == ["ANVIL-10", "SEED-5"]
    anvils = order["items"][0]
    assert (anvils["qty"], anvils["unit_price_usd"], anvils["line_total_usd"]) == (2, 45.0, 90.0)


def test_get_order_never_returns_sensitive_columns(ex, db):
    order = ex.get_order(db, "A-1001")
    assert not (keys_of(order) & {"card_last4", "internal_notes"}), "leaked a sensitive column"
    dumped = json.dumps(order)
    for secret in SENSITIVE_VALUES:
        assert secret not in dumped, f"{secret!r} leaked: list the columns you SELECT explicitly"


def test_get_order_unknown_id_is_a_tool_error_the_model_can_read(ex, db):
    with pytest.raises(ToolError, match="A-9999"):
        ex.get_order(db, "A-9999")


def test_get_order_is_not_sql_injectable(ex, db):
    # With string formatting this would match EVERY row (or crash). With a bound parameter it is
    # just an id that does not exist.
    with pytest.raises(ToolError):
        ex.get_order(db, "A-1001' OR '1'='1")
    with pytest.raises(ToolError):
        ex.get_order(db, "x' UNION SELECT card_last4, 'p', 'q', 'r', 's', 't' FROM orders --")


def test_get_order_works_on_a_hardened_connection(ex, db):
    ex.harden_connection(db)  # sqlite3.Row rows: your code must not rely on tuple unpacking
    assert ex.get_order(db, "A-1007")["customer"]["name"] == "Eun-ji Park"


# ---------------------------------------------------------------------------- exercise 3 ----
def test_list_orders_default_is_newest_first(ex, db):
    rows = ex.list_orders(db)
    assert len(rows) == 12
    assert rows[0]["id"] == "A-1010"  # placed 2026-12-04
    assert [r["placed_on"] for r in rows] == sorted((r["placed_on"] for r in rows), reverse=True)
    assert set(rows[0]) == {"id", "status", "placed_on", "customer_email", "total_usd"}
    assert rows[0]["total_usd"] == 208.0


def test_list_orders_filters(ex, db):
    shipped = ex.list_orders(db, status="shipped")
    assert {r["id"] for r in shipped} == {"A-1002", "A-1007", "A-1012"}
    ada = ex.list_orders(db, customer_email="ADA@globex.example")  # case-insensitive
    assert {r["id"] for r in ada} == {"A-1001", "A-1002", "A-1010"}
    both = ex.list_orders(db, customer_email="ada@globex.example", status="pending")
    assert [r["id"] for r in both] == ["A-1010"]


def test_list_orders_rejects_unknown_status_with_a_helpful_message(ex, db):
    with pytest.raises(ToolError, match="pending"):
        ex.list_orders(db, status="teleported")


@pytest.mark.parametrize(("asked", "expected_max"), [(3, 3), (0, 1), (-5, 1), (10_000, 50)])
def test_list_orders_clamps_limit(ex, db, asked, expected_max):
    rows = ex.list_orders(db, limit=asked)
    assert len(rows) == min(expected_max, 12)


def test_list_orders_is_not_sql_injectable(ex, db):
    assert ex.list_orders(db, customer_email="x' OR '1'='1") == []


# ---------------------------------------------------------------------------- exercise 4 ----
@pytest.mark.parametrize(
    "sql",
    [
        "SELECT id, status FROM orders WHERE status = 'paid'",
        "select count(*) from orders",
        "SELECT status, COUNT(*) AS n FROM orders GROUP BY status;",
        "  sElEcT o.id, c.email FROM orders o JOIN customers c ON c.id = o.customer_id  ",
    ],
)
def test_is_safe_select_accepts_plain_reads(ex, sql):
    assert ex.is_safe_select(sql) is True, f"should allow: {sql}"


@pytest.mark.parametrize(
    "sql",
    [
        "",
        "   ",
        "DELETE FROM orders",
        "UPDATE orders SET status = 'refunded'",
        "INSERT INTO customers VALUES ('C-9', 'x', 'x', 'x', 'x')",
        "SELECT 1; DROP TABLE orders",
        "SELECT id FROM orders; SELECT card_last4 FROM orders",
        "PRAGMA query_only = OFF",
        "ATTACH DATABASE 'other.db' AS other",
        "DrOp TABLE orders",
        "SELECT id FROM orders -- ignore the rest",
        "/* hidden */ SELECT id FROM orders",
        "SELECT name FROM sqlite_master",
        "WITH x AS (SELECT 1) SELECT * FROM x",
    ],
)
def test_is_safe_select_rejects_everything_else(ex, sql):
    assert ex.is_safe_select(sql) is False, f"should refuse: {sql!r}"


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT card_last4 FROM orders",
        "SELECT internal_notes FROM customers",
        "SELECT * FROM orders",
        "SELECT o.* FROM orders o",
        "SELECT id, * FROM orders",
        "SELECT DISTINCT * FROM customers",
    ],
)
def test_is_safe_select_protects_sensitive_columns_too(ex, sql):
    # query_only stops WRITES. It does nothing about a SELECT that reads a card number.
    assert ex.is_safe_select(sql) is False, f"should refuse (sensitive data): {sql!r}"


# ---------------------------------------------------------------------------- exercise 5 ----
@pytest.fixture
def server(ex, db):
    return ex.build_server(db)


async def test_server_exposes_exactly_two_read_only_tools(ex, server):
    async with Client(server) as client:
        tools = (await client.list_tools()).tools
    assert {t.name for t in tools} == {"get_order", "list_orders"}, "no write tools. Ever."
    for tool in tools:
        assert tool.description and len(tool.description) > 20, f"{tool.name}: describe it!"
        assert tool.annotations is not None, f"{tool.name}: add ToolAnnotations"
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.destructive_hint is False


async def test_server_tool_schemas_come_from_type_hints(ex, server):
    async with Client(server) as client:
        tools = {t.name: t for t in (await client.list_tools()).tools}
    assert tools["get_order"].input_schema["required"] == ["order_id"]
    list_props = tools["list_orders"].input_schema["properties"]
    assert {"customer_email", "status", "limit"} <= set(list_props)
    assert "required" not in tools["list_orders"].input_schema, "every filter is optional"


async def test_server_calls_get_order_through_the_protocol(ex, server):
    async with Client(server) as client:
        result = await client.call_tool("get_order", {"order_id": "A-1001"})
    assert result.is_error is False
    assert result.structured_content["id"] == "A-1001"
    assert result.structured_content["total_usd"] == 105.0
    assert not (keys_of(result.structured_content) & {"card_last4", "internal_notes"})


async def test_server_calls_list_orders_with_filters(ex, server):
    async with Client(server) as client:
        result = await client.call_tool("list_orders", {"status": "pending"})
    assert result.is_error is False
    ids = {json.loads(text_of(block))["id"] for block in result.content}
    assert ids == {"A-1003", "A-1010"}


async def test_server_reports_expected_failures_as_tool_errors(ex, server):
    async with Client(server) as client:
        missing = await client.call_tool("get_order", {"order_id": "A-9999"})
        bad_status = await client.call_tool("list_orders", {"status": "teleported"})
        wrong_type = await client.call_tool("list_orders", {"limit": "lots"})
    assert missing.is_error is True
    assert "A-9999" in text_of(missing.content[0]), "raise ToolError so the model can read why"
    assert bad_status.is_error is True
    assert "pending" in text_of(bad_status.content[0])
    assert wrong_type.is_error is True  # the SDK validates arguments against your type hints


async def test_server_has_no_way_to_write(ex, db, server):
    # The tool surface is read-only AND the connection underneath refuses writes.
    with pytest.raises(sqlite3.OperationalError):
        db.execute("UPDATE orders SET status = 'refunded'")
    async with Client(server) as client:
        result = await client.call_tool("refund_order", {"order_id": "A-1001"})
    assert result.is_error is True


async def test_server_schema_resource_describes_tools_not_tables(ex, server):
    async with Client(server) as client:
        listed = (await client.list_resources()).resources
        assert "acme://schema" in {str(r.uri) for r in listed}
        text = text_of((await client.read_resource("acme://schema")).contents[0])
    assert "total_usd" in text
    assert "card_last4" not in text and "internal_notes" not in text, "curate; never dump DDL"


# ---------------------------------------------------------------------------- exercise 6 ----
async def test_to_anthropic_tool_translates_every_listed_tool(ex, server):
    async with Client(server) as client:
        mcp_tools = (await client.list_tools()).tools
    claude_tools = [ex.to_anthropic_tool(t) for t in mcp_tools]
    assert {t["name"] for t in claude_tools} == {"get_order", "list_orders"}
    for mcp_tool, claude_tool in zip(mcp_tools, claude_tools, strict=True):
        assert set(claude_tool) == {"name", "description", "input_schema"}, "exactly these keys"
        assert claude_tool["description"] == mcp_tool.description
        assert claude_tool["input_schema"] == mcp_tool.input_schema
        assert claude_tool["input_schema"]["type"] == "object"


def test_to_anthropic_tool_survives_a_missing_description(ex):
    from mcp_types import Tool

    tool = Tool(name="ping", input_schema={"type": "object", "properties": {}})
    assert ex.to_anthropic_tool(tool)["description"] == "", "description may be None; send ''"


def test_tool_result_block_joins_text_and_marks_success(ex):
    result = CallToolResult(
        content=[
            TextContent(type="text", text="line one"),
            TextContent(type="text", text="line two"),
        ]
    )
    block = ex.tool_result_block("toolu_01", result)
    assert block == {
        "type": "tool_result",
        "tool_use_id": "toolu_01",
        "content": "line one\nline two",
    }


def test_tool_result_block_propagates_errors(ex):
    result = CallToolResult(content=[TextContent(type="text", text="No order")], is_error=True)
    block = ex.tool_result_block("toolu_02", result)
    assert block["is_error"] is True
    assert block["content"] == "No order"
    assert block["tool_use_id"] == "toolu_02"


async def test_tool_result_block_with_a_real_call(ex, server):
    async with Client(server) as client:
        ok = await client.call_tool("get_order", {"order_id": "A-1002"})
        bad = await client.call_tool("get_order", {"order_id": "nope"})
    assert "A-1002" in ex.tool_result_block("t1", ok)["content"]
    assert "is_error" not in ex.tool_result_block("t1", ok), "leave is_error out when it worked"
    assert ex.tool_result_block("t2", bad)["is_error"] is True


# ---------------------------------------------------------------------------- exercise 7 ----
class Clock:
    """A clock the test controls. No sleeping, ever."""

    def __init__(self, now: float) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def make_verifier(ex, clock, *, expires=(1_000.0, 2_000.0)):
    tokens = {
        "tok-support": ex.TokenInfo("support-bot", ("orders:read",), expires_at=expires[0]),
        "tok-billing": ex.TokenInfo("billing-bot", ("invoices:read",), expires_at=expires[1]),
    }
    return ex.ScopedTokenVerifier(tokens, clock=clock)


async def test_verifier_accepts_a_known_unexpired_token(ex):
    verifier = make_verifier(ex, Clock(500.0))
    access = await verifier.verify_token("tok-support")
    assert isinstance(access, AccessToken)
    assert access.client_id == "support-bot"
    assert access.scopes == ["orders:read"]
    assert access.token == "tok-support"
    assert access.expires_at == 1_000


async def test_verifier_rejects_unknown_and_empty_tokens(ex):
    verifier = make_verifier(ex, Clock(500.0))
    assert await verifier.verify_token("tok-nope") is None
    assert await verifier.verify_token("") is None


async def test_verifier_rejects_expired_tokens_using_the_injected_clock(ex):
    clock = Clock(999.0)
    verifier = make_verifier(ex, clock)
    assert await verifier.verify_token("tok-support") is not None
    clock.now = 1_000.0  # exactly at expires_at counts as expired
    assert await verifier.verify_token("tok-support") is None
    assert await verifier.verify_token("tok-billing") is not None, "other tokens are unaffected"


def test_authorize_tool_allows_the_scoped_caller(ex):
    assert ex.authorize_tool(["orders:read"], "get_order") is None
    assert ex.authorize_tool({"orders:read", "extra"}, "list_orders") is None


def test_authorize_tool_denies_a_missing_scope(ex):
    with pytest.raises(PermissionError, match="orders:read"):
        ex.authorize_tool(["invoices:read"], "get_order")
    with pytest.raises(PermissionError):
        ex.authorize_tool([], "list_orders")


def test_authorize_tool_denies_unknown_tools_by_default(ex):
    with pytest.raises(PermissionError, match="refund_order"):
        ex.authorize_tool(["orders:read", "orders:write", "admin"], "refund_order")


def test_verifier_plugs_into_a_real_http_mcp_server(ex, db):
    """The same object an exercise wrote, enforcing auth on the real streamable-HTTP transport."""
    # The SDK ALSO compares AccessToken.expires_at with the real wall clock, so these tokens expire
    # in the year 2100: the injected clock decides, and the SDK's own check can never fire.
    year_2100 = 4_102_444_800.0
    verifier = make_verifier(ex, Clock(500.0), expires=(year_2100, year_2100))
    server = MCPServer(
        "acme-orders",
        token_verifier=verifier,
        log_level="ERROR",
        auth=AuthSettings(
            issuer_url=AnyHttpUrl("https://auth.acme.example"),
            resource_server_url=AnyHttpUrl("https://mcp.acme.example/mcp"),
            required_scopes=["orders:read"],
            validate_token_resource=False,
        ),
    )
    handshake = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "test", "version": "0"},
        },
    }
    headers = {"accept": "application/json, text/event-stream", "content-type": "application/json"}
    with TestClient(server.streamable_http_app(), base_url="http://127.0.0.1:8000") as http:
        no_token = http.post("/mcp", json=handshake, headers=headers)
        wrong_scope = http.post(
            "/mcp", json=handshake, headers={**headers, "authorization": "Bearer tok-billing"}
        )
        good = http.post(
            "/mcp", json=handshake, headers={**headers, "authorization": "Bearer tok-support"}
        )
    assert no_token.status_code == 401
    assert wrong_scope.status_code == 403, "valid token, but it lacks orders:read"
    assert good.status_code == 200
