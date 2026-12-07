"""Lesson 4 -- logging: levels, handlers, JSON logs, and never logging secrets.

uv run python modules/03_files_errors_cli/lesson_04_logging.py
"""

import io
import json
import logging

from academy.runner import header, note, run, step

STANDARD = set(vars(logging.LogRecord("", 0, "", 0, "", (), None))) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    """One JSON object per line: what log collectors (Datadog, ELK, CloudWatch) want."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {"level": record.levelname, "logger": record.name, "message": record.getMessage()}
        # Anything passed as extra={...} becomes an attribute on the record: include it.
        payload.update({k: v for k, v in vars(record).items() if k not in STANDARD})
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str)


class RedactFilter(logging.Filter):
    """Last line of defence: scrub anything that looks like a key before it is written."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = str(record.msg).replace("demo-key-1234", "***")
        return True


def make_logger(
    name: str, stream: io.StringIO, fmt: logging.Formatter, level: int
) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.handlers.clear()  # idempotent: calling twice must not duplicate every line
    handler = logging.StreamHandler(stream)
    handler.setFormatter(fmt)
    logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False  # do not also send records to the root logger (double printing)
    return logger


def main() -> None:
    header(
        "Lesson 4 - Logging", "print() is for the user. logging is for the person debugging at 2am."
    )

    step(
        "Levels: DEBUG < INFO < WARNING < ERROR < CRITICAL. The logger drops anything below its level"
    )
    buffer = io.StringIO()
    log = make_logger(
        "acme.text",
        buffer,
        logging.Formatter("%(levelname)-8s %(name)s: %(message)s"),
        logging.INFO,
    )
    log.debug("cache miss for %s", "customer-7")  # dropped: below INFO
    log.info("imported %d rows", 120)
    log.warning("row %d has no email", 14)
    log.error("could not reach %s", "crm.example.test")
    print(buffer.getvalue(), end="")
    note(
        "Pass arguments (%s, %d) instead of an f-string: formatting is skipped when the level is off."
    )

    step("logger.exception() inside an except block records the traceback for free")
    buffer.truncate(0)
    buffer.seek(0)
    try:
        json.loads("{oops")
    except json.JSONDecodeError:
        log.exception("config load failed")
    print("\n".join(buffer.getvalue().splitlines()[:2]), "\n    ...")

    step("Structured logs: one JSON object per line, with extra fields you can search on")
    buffer = io.StringIO()
    jlog = make_logger("acme.json", buffer, JsonFormatter(), logging.INFO)
    jlog.info(
        "ticket classified", extra={"ticket_id": "T-1042", "label": "billing", "latency_ms": 840}
    )
    print(buffer.getvalue(), end="")
    print("  parsed back:", json.loads(buffer.getvalue())["ticket_id"])
    note(
        "In production you grep and graph these fields: 'show me latency_ms > 2000 for label=billing'."
    )

    step(
        "NEVER log secrets: keys, tokens, passwords, customer PII, full prompts with personal data"
    )
    buffer = io.StringIO()
    slog = make_logger("acme.safe", buffer, logging.Formatter("%(message)s"), logging.INFO)
    slog.addFilter(RedactFilter())
    slog.info("calling API with key demo-key-1234")
    print(buffer.getvalue(), end="")
    note("Better than a filter: never put the secret in the message. Log key.last4, or a boolean.")


if __name__ == "__main__":
    run(main)
