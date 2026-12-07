"""Lesson 5 -- configuration from the environment with pydantic-settings.

    uv run python modules/03_files_errors_cli/lesson_05_settings_from_env.py

The 12-factor rule: config lives in the ENVIRONMENT, not in the code. pydantic-settings reads
environment variables (and an optional .env file) into a validated Pydantic model.
"""

# pydantic-settings accepts init keywords that start with an underscore (``_env_file``). Type
# checkers cannot see them, so this one rule is switched off for this file only.
# pyright: reportCallIssue=false

import os
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from pydantic import Field, SecretStr, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

from academy.runner import header, note, run, step


class Settings(BaseSettings):
    # env_prefix: the variable DEMO_MAX_RETRIES fills the field max_retries
    model_config = SettingsConfigDict(env_prefix="DEMO_", extra="ignore")

    app_name: str = "demo-tool"
    debug: bool = False
    max_retries: int = Field(default=3, ge=0, le=10)
    api_key: SecretStr | None = None


class StrictSettings(Settings):
    # extra="forbid" is the pydantic-settings default if you say nothing
    model_config = SettingsConfigDict(env_prefix="DEMO_", extra="forbid")


@contextmanager
def temp_env(**values: str) -> Iterator[None]:
    """Set DEMO_* variables for a block, remove any other DEMO_* ones, and restore everything."""
    saved = {k: v for k, v in os.environ.items() if k.startswith("DEMO_")}
    for key in saved:
        del os.environ[key]
    os.environ.update({f"DEMO_{k.upper()}": v for k, v in values.items()})
    try:
        yield
    finally:
        for key in [k for k in os.environ if k.startswith("DEMO_")]:
            del os.environ[key]
        os.environ.update(saved)


def main() -> None:
    header(
        "Lesson 5 - Settings from the environment",
        "One validated object instead of os.getenv scattered everywhere.",
    )

    with tempfile.TemporaryDirectory() as tmp:
        dotenv = Path(tmp) / ".env"
        dotenv.write_text(
            "DEMO_APP_NAME=from-dotenv\nDEMO_MAX_RETRIES=2\nUNRELATED=1\n", encoding="utf-8"
        )

        step("Layer 1 - defaults in code (nothing else is set)")
        with temp_env():
            print("  ", Settings(_env_file=None))

        step("Layer 2 - a .env file overrides the defaults")
        with temp_env():
            print("  ", Settings(_env_file=dotenv))

        step("Layer 3 - real environment variables override the .env file")
        with temp_env(max_retries="5", debug="yes"):
            print("  ", Settings(_env_file=dotenv))
            note(
                "'yes' became True and '5' became 5: Pydantic's lax coercion, applied to strings from the env."
            )

        step("Layer 4 - arguments you pass in code override everything")
        with temp_env(max_retries="5"):
            print("  ", Settings(_env_file=dotenv, max_retries=1))
        note(
            "This is the order in the diagram: arguments, then env vars, then .env, then defaults."
        )

        step("Bad config fails at startup with the variable named")
        with temp_env(max_retries="99", debug="maybe"):
            try:
                Settings(_env_file=None)
            except ValidationError as exc:
                for err in exc.errors():
                    print(f"   DEMO_{str(err['loc'][0]).upper()}: {err['msg']}")

        step("Secrets: SecretStr hides the value from repr, logs and model_dump")
        with temp_env(api_key="demo-key-1234"):
            settings = Settings(_env_file=None)
            print("  repr       :", settings)
            print("  model_dump :", settings.model_dump()["api_key"])
            print(
                "  real value :", settings.api_key.get_secret_value() if settings.api_key else None
            )

        step("Gotcha: a shared .env with extra keys breaks extra='forbid'")
        with temp_env():
            try:
                StrictSettings(_env_file=dotenv)
            except ValidationError as exc:
                print("  ", [err["type"] for err in exc.errors()], "<- UNRELATED=1 is 'extra'")
            print("  extra='ignore' works:", Settings(_env_file=dotenv).app_name)
        note("Set extra='ignore' on Settings you load from a .env that other tools share.")


if __name__ == "__main__":
    run(main)
