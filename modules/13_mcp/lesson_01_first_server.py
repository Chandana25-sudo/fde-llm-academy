"""Lesson 1 -- your first MCP server, and a client that talks to it without any network.

    uv run python modules/13_mcp/lesson_01_first_server.py

An MCP *server* is a program that offers three kinds of things to an AI app: tools (things the
model can DO), resources (things the app can READ) and prompts (templates the user can PICK).
Here we build one in ~30 lines and use the SDK's in-memory ``Client`` to talk to it -- the same
protocol messages as a real connection, but no subprocess and no socket. That is also how you
will test the servers you build for customers.
"""

import logging
from typing import Any

import anyio
from mcp import Client
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import TextContent, TextResourceContents

from academy.runner import header, note, run, show, step


def text_of(block: object) -> str:
    """Narrow one MCP content block to its text. Blocks can also be images, audio or links."""
    assert isinstance(block, (TextContent, TextResourceContents)), type(block).__name__
    return block.text


server = MCPServer("acme-helpdesk", instructions="Answers shipping questions.", log_level="WARNING")


@server.tool()
def shipping_estimate(weight_kg: float, express: bool = False) -> dict[str, Any]:
    """Estimate Acme's shipping cost in US dollars for a parcel of `weight_kg` kilograms."""
    cost = 4.0 + 1.5 * weight_kg
    return {
        "weight_kg": weight_kg,
        "express": express,
        "cost_usd": round(cost * (2 if express else 1), 2),
    }


@server.tool()
def track(parcel_id: str) -> str:
    """Where is a parcel? Only ids like P-100 exist in this demo."""
    if parcel_id != "P-100":
        raise ToolError(f"Unknown parcel {parcel_id!r}. Try P-100.")  # an anticipated failure
    return "P-100 is in the Springfield depot."


@server.tool()
def crash() -> str:
    """A tool with a bug in it."""
    raise RuntimeError("db password is hunter2")  # a crash: this text must NEVER reach the model


@server.resource("acme://faq/{topic}")
def faq(topic: str) -> str:
    """Help-center articles, addressed by URI."""
    return {"returns": "Returns are accepted for 30 days."}.get(topic, "No article.")


@server.prompt()
def escalation_email(customer: str, issue: str) -> str:
    """A reusable template the USER picks (think: a slash command)."""
    return f"Write a calm, two-paragraph email to {customer} about: {issue}"


async def demo() -> None:
    async with Client(server) as client:
        step("1. The client asks what the server offers. Type hints became JSON Schema")
        tools = (await client.list_tools()).tools
        print("tools:", [t.name for t in tools])
        show("input_schema of shipping_estimate", tools[0].input_schema)
        note(
            "weight_kg is required, express has a default. Same idea as converting a zod schema to JSON Schema."
        )

        step("2. Call a tool. You get text AND (because we returned a dict) structured data")
        result = await client.call_tool("shipping_estimate", {"weight_kg": 2.0, "express": True})
        print("text      :", text_of(result.content[0]).replace("\n", " "))
        print("structured:", result.structured_content, " is_error:", result.is_error)

        step("3. Resources are read by URI; prompts are rendered with arguments")
        print(
            "template :",
            (await client.list_resource_templates()).resource_templates[0].uri_template,
        )
        print("resource :", text_of((await client.read_resource("acme://faq/returns")).contents[0]))
        prompt = await client.get_prompt(
            "escalation_email", {"customer": "Globex", "issue": "late parcel"}
        )
        print("prompt   :", text_of(prompt.messages[0].content))

        step("4. Failures: ToolError reaches the model verbatim; a crash is hidden from it")
        logging.getLogger("mcp").setLevel(
            logging.CRITICAL
        )  # keep the server's crash traceback out of the demo
        for name, args in [
            ("track", {"parcel_id": "P-999"}),
            ("crash", {}),
            ("shipping_estimate", {}),
        ]:
            failed = await client.call_tool(name, args)
            print(
                f"{name:18} is_error={failed.is_error}  model sees: {text_of(failed.content[0])[:78]!r}"
            )
        note(
            "ToolError: the model sees your message (after a short prefix) and can retry. A crash is a bug, so it is hidden."
        )

    step("5. Two protocol eras: the classic handshake, and the newer stateless one")
    async with Client(server, mode="legacy") as classic, Client(server) as modern:
        print("mode='legacy' negotiated:", classic.protocol_version, "(initialize handshake)")
        print("default mode negotiated :", modern.protocol_version, "(no handshake in-process)")
    note("Most hosts you meet today still speak the handshake era; the SDK handles both.")


def main() -> None:
    header(
        "Lesson 1 - Your first MCP server", "Tools, resources, prompts, and an in-memory client."
    )
    anyio.run(demo)


if __name__ == "__main__":
    run(main)
