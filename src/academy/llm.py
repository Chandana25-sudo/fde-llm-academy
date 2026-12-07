"""Thin helpers around the Anthropic SDK that every lesson shares.

Nothing clever here on purpose: the point of the course is that YOU learn to call the SDK
directly. These helpers only remove boilerplate that is not worth re-typing in every file.
"""

from __future__ import annotations

import os
import sys
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import anthropic

from academy import config

NO_CREDENTIALS_HELP = """\
No Claude API credentials found, so this step can't call the real API.

Pick ONE of these (details: docs/api-access.md):
  1. Browser sign-in (Claude Console account):   ant auth login
  2. API key from https://platform.claude.com/settings/keys:
         export ANTHROPIC_API_KEY=sk-ant-...      (or put it in a .env file)
  3. Stay offline: lessons replay hand-written example responses and every
     exercise/test already runs without any API access.  (ACADEMY_MODE=offline)
"""


def _credentials_dir(env: Mapping[str, str]) -> Path:
    """Where `ant auth login` stores its profile (best effort, per the CLI docs)."""
    if env.get("ANTHROPIC_CONFIG_DIR"):
        return Path(env["ANTHROPIC_CONFIG_DIR"]) / "credentials"
    if sys.platform == "win32" and env.get("APPDATA"):
        return Path(env["APPDATA"]) / "Anthropic" / "credentials"
    return Path.home() / ".config" / "anthropic" / "credentials"


def has_credentials(env: Mapping[str, str] | None = None) -> bool:
    """Best-effort check: is there *something* the SDK could authenticate with?

    It does not call the API, so it cannot tell you a key is valid -- only that one exists.
    """
    env = os.environ if env is None else env
    if env.get("ANTHROPIC_API_KEY") or env.get("ANTHROPIC_AUTH_TOKEN"):
        return True
    creds = _credentials_dir(env)
    return creds.is_dir() and any(creds.glob("*.json"))


def get_client(**kwargs: Any) -> anthropic.Anthropic:
    """Create the real SDK client. Credentials come from the environment (never hard-code keys).

    The SDK already retries transient errors (429/5xx/network) twice by default, with backoff,
    so you do NOT need your own retry loop around ``messages.create``.
    """
    return anthropic.Anthropic(**kwargs)


def text_of(message: anthropic.types.Message) -> str:
    """Join every text block of a response.

    ``message.content`` is a LIST of blocks (thinking, text, tool_use, ...). Never assume that
    ``content[0]`` is the text -- with thinking enabled it usually is not.
    """
    return "".join(block.text for block in message.content if block.type == "text")


@contextmanager
def friendly_api_errors() -> Iterator[None]:
    """Turn the three most common first-day failures into advice instead of a stack trace."""
    try:
        yield
    except TypeError as exc:
        # The SDK raises TypeError("Could not resolve authentication method ...") at request time.
        if "authentication method" in str(exc):
            print(NO_CREDENTIALS_HELP, file=sys.stderr)
            raise SystemExit(2) from None
        raise
    except anthropic.AuthenticationError:
        print(
            "The API rejected your credentials (401). Check ANTHROPIC_API_KEY / `ant auth status`;\n"
            "an old exported key overrides a fresh `ant auth login`.",
            file=sys.stderr,
        )
        raise SystemExit(2) from None
    except anthropic.APIConnectionError as exc:
        print(
            f"Could not reach the API ({type(exc).__name__}). Check your network, VPN/proxy, and\n"
            "ANTHROPIC_BASE_URL (only set it if your organization routes Claude through a gateway).",
            file=sys.stderr,
        )
        raise SystemExit(2) from None


def describe_mode() -> str:
    """One-line human description of how lessons will run right now."""
    if config.MODE == "offline":
        return "offline (forced by ACADEMY_MODE=offline)"
    if config.MODE == "live":
        return "live (forced by ACADEMY_MODE=live)"
    return "live (credentials found)" if has_credentials() else "offline (no credentials found)"
