"""Course-wide configuration: model IDs, paths, and `.env` loading.

Every lesson imports ``MODEL`` from here, so you can switch models in ONE place:

    export ACADEMY_MODEL=claude-haiku-5-5     # cheapest; fine for most lessons
    export ACADEMY_MODE=offline               # never call the API, replay example responses

TS analogy: this is your ``config.ts`` -- the one file that reads ``process.env``.
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

# Load a local `.env` (git-ignored) if there is one. Real environment variables win over `.env`.
load_dotenv(find_dotenv(usecwd=True), override=False)

# --- Paths -------------------------------------------------------------------------------
# src/academy/config.py -> parents[0]=academy, [1]=src, [2]=<repo root>
REPO_ROOT = Path(__file__).resolve().parents[2]
MODULES_DIR = REPO_ROOT / "modules"
ENGAGEMENTS_DIR = REPO_ROOT / "engagements"
FDE_DIR = REPO_ROOT / "fde"

# --- Models ------------------------------------------------------------------------------
# Exact model IDs. Never add date suffixes -- these strings are complete as written.
OPUS = "claude-opus-5-5"  # most capable "default" model
SONNET = "claude-sonnet-5-5"  # balanced: strong and cheaper -- good for high-volume production
HAIKU = "claude-haiku-5-5"  # fastest/cheapest -- classification, routing, simple extraction

MODEL: str = os.environ.get("ACADEMY_MODEL", OPUS)

# Non-streaming requests: leave the model plenty of room. Thinking tokens count against
# max_tokens, so a tiny limit can truncate the answer before it starts.
DEFAULT_MAX_TOKENS = 16_000
# Streaming requests have no HTTP-timeout worry, so you can allow far more.
STREAMING_MAX_TOKENS = 64_000

# --- Mode --------------------------------------------------------------------------------
# "auto"    -> live if credentials are found, otherwise offline (default)
# "live"    -> always call the real API (errors if no credentials)
# "offline" -> never call the API; lessons replay hand-written example responses
MODE = os.environ.get("ACADEMY_MODE", "auto").strip().lower()
