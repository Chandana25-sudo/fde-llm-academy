"""Lesson 4 -- a REMOTE MCP server must check who is calling. Offline, with a fake HTTP client.

    uv run python modules/13_mcp/lesson_04_auth_over_http.py

Over stdio the server is a child process of one user's app, so "who is calling" is obvious.
Over streamable HTTP anybody who can reach the URL can knock. The SDK makes the server an OAuth
*resource server*: it validates bearer tokens that some other authorization server issued.
Here starlette's TestClient plays the network, so nothing leaves your machine.
"""

from mcp.server.auth.provider import AccessToken
from mcp.server.auth.settings import AuthSettings
from mcp.server.mcpserver import MCPServer
from pydantic import AnyHttpUrl
from starlette.testclient import TestClient

from academy.runner import header, note, run, show, step

URL = "https://mcp.acme.example/mcp"  # the server's public identity (the token's "audience")
FAR_FUTURE = 4_102_444_800  # year 2100: the SDK also compares expires_at with the real clock


def issue(token: str, client_id: str, scope: str, resource: str = URL) -> AccessToken:
    return AccessToken(
        token=token, client_id=client_id, scopes=[scope], expires_at=FAR_FUTURE, resource=resource
    )


TOKENS = {
    "support-bot-token": issue("support-bot-token", "support-bot", "orders:read"),
    "billing-bot-token": issue("billing-bot-token", "billing-bot", "invoices:read"),
    "stolen-for-another-server": issue(
        "stolen-for-another-server", "support-bot", "orders:read", "https://other.example/mcp"
    ),
}


class DemoVerifier:
    """The SDK calls ``verify_token`` for every request. Return None to say 'not authenticated'."""

    async def verify_token(self, token: str) -> AccessToken | None:
        return TOKENS.get(token)


def build() -> MCPServer:
    server = MCPServer(
        "acme-orders",
        token_verifier=DemoVerifier(),
        log_level="ERROR",
        auth=AuthSettings(
            issuer_url=AnyHttpUrl("https://auth.acme.example"),  # who issues tokens
            resource_server_url=AnyHttpUrl(URL),  # who this server is
            required_scopes=["orders:read"],  # the minimum to get in at all
            validate_token_resource=True,  # refuse tokens minted for a different server
        ),
    )

    @server.tool()
    def ping() -> str:
        """Health check."""
        return "pong"

    return server


def main() -> None:
    header("Lesson 4 - Auth over HTTP", "401 vs 403, and why the token's audience matters.")
    hello = {
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                   "clientInfo": {"name": "demo", "version": "0"}},
    }  # fmt: skip
    base = {"accept": "application/json, text/event-stream", "content-type": "application/json"}

    with TestClient(build().streamable_http_app(), base_url="http://127.0.0.1:8000") as http:
        step("1. Knock with different credentials")
        attempts = [
            ("no token", {}),
            ("garbage token", {"authorization": "Bearer nope"}),
            ("token for the WRONG server", {"authorization": "Bearer stolen-for-another-server"}),
            ("valid token, wrong scope", {"authorization": "Bearer billing-bot-token"}),
            ("valid token, right scope", {"authorization": "Bearer support-bot-token"}),
        ]
        for label, extra in attempts:
            reply = http.post("/mcp", json=hello, headers={**base, **extra})
            print(f"{label:28} -> HTTP {reply.status_code}")
        note(
            "401 = 'I do not know who you are'. 403 = 'I know you, and you may not'. Keep them apart."
        )

        step("2. What a 401 tells a client: where to find the rules")
        denied = http.post("/mcp", json=hello, headers=base)
        print("WWW-Authenticate:", denied.headers["www-authenticate"])
        meta = http.get("/.well-known/oauth-protected-resource/mcp").json()
        show(
            "protected-resource metadata (the client follows this to the authorization server)",
            meta,
        )

    note("Never put the customer's database password in a token, a tool result, or a log line.")


if __name__ == "__main__":
    run(main)
