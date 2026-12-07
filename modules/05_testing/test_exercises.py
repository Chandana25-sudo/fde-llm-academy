"""Tests for module 05. Run:  uv run academy test 5

Read these as well as pass them: they ARE the lesson. Notice what they use -- ``monkeypatch``,
``tmp_path``, ``pytest.mark.parametrize``, ``pytest.raises``, a ``FakeClock``,
``httpx.MockTransport`` and ``FakeAnthropic`` -- and notice what they never do: touch the network,
sleep, or depend on today's date.
"""

from __future__ import annotations

import httpx
import pytest
from anthropic.types import Message, TextBlock, ThinkingBlock, Usage

from academy.fakes import FakeAnthropic, api_error

HELPDESK = "https://helpdesk.example.test"
SETTINGS_VARS = ("HELPDESK_URL", "TRIAGE_MODEL", "TRIAGE_MAX_RETRIES", "TRIAGE_DRY_RUN")


# ------------------------------------------------------------------------------ helpers ----
def client_for(handler) -> httpx.Client:
    """An httpx.Client whose 'network' is just ``handler(request) -> response``."""
    return httpx.Client(base_url=HELPDESK, transport=httpx.MockTransport(handler))


@pytest.fixture
def clean_env(monkeypatch):
    """Remove the variables load_settings reads, so a developer's real shell cannot leak in."""
    for name in SETTINGS_VARS:
        monkeypatch.delenv(name, raising=False)
    return monkeypatch


# ---------------------------------------------------------------------------- exercise 1 ----
def test_settings_defaults(ex):
    s = ex.load_settings({})
    assert s.helpdesk_url == ex.DEFAULT_HELPDESK_URL
    assert s.model == "claude-haiku-5-5"
    assert s.max_retries == 2
    assert s.dry_run is False


def test_settings_from_injected_mapping(ex):
    env = {
        "HELPDESK_URL": "https://acme.example.test/",
        "TRIAGE_MODEL": "claude-sonnet-5-5",
        "TRIAGE_MAX_RETRIES": "5",
        "TRIAGE_DRY_RUN": "yes",
    }
    s = ex.load_settings(env)
    assert s.helpdesk_url == "https://acme.example.test"  # trailing slash removed
    assert s.model == "claude-sonnet-5-5"
    assert s.max_retries == 5
    assert s.dry_run is True


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1", True),
        ("true", True),
        ("TRUE", True),
        ("Yes", True),
        ("on", True),
        ("0", False),
        ("false", False),
        ("", False),
        ("nope", False),
    ],
)
def test_settings_dry_run_parsing(ex, raw, expected):
    assert ex.load_settings({"TRIAGE_DRY_RUN": raw}).dry_run is expected


def test_settings_default_reads_the_real_environment_at_call_time(ex, clean_env):
    # monkeypatch changes os.environ for THIS test only and restores it afterwards.
    clean_env.setenv("HELPDESK_URL", "https://from-os-environ.example.test")
    clean_env.setenv("TRIAGE_MAX_RETRIES", "7")
    s = ex.load_settings()
    assert s.helpdesk_url == "https://from-os-environ.example.test"
    assert s.max_retries == 7


def test_settings_empty_dict_means_no_variables_not_use_os_environ(ex, clean_env):
    clean_env.setenv("HELPDESK_URL", "https://real-shell.example.test")
    s = ex.load_settings({})
    assert s.helpdesk_url == ex.DEFAULT_HELPDESK_URL, (
        "an empty dict is falsy: compare `env is None`, do not write `env or os.environ`"
    )


def test_settings_injected_mapping_ignores_os_environ(ex, clean_env):
    clean_env.setenv("TRIAGE_MODEL", "claude-opus-5-5")
    assert ex.load_settings({"TRIAGE_MODEL": "claude-haiku-5-5"}).model == "claude-haiku-5-5"


def test_settings_bad_int_names_the_variable(ex):
    with pytest.raises(ValueError, match="TRIAGE_MAX_RETRIES"):
        ex.load_settings({"TRIAGE_MAX_RETRIES": "three"})


# ---------------------------------------------------------------------------- exercise 2 ----
def test_cache_returns_value_until_ttl(ex):
    clock = ex.FakeClock()
    cache = ex.TTLCache(60, clock)
    cache.set("a", "alpha")
    assert cache.get("a") == "alpha"
    clock.advance(59.9)
    assert cache.get("a") == "alpha"


def test_cache_expires_at_exactly_ttl(ex):
    clock = ex.FakeClock()
    cache = ex.TTLCache(60, clock)
    cache.set("a", "alpha")
    clock.advance(60)
    assert cache.get("a") is None, "at age == ttl the entry is expired (use `<`, not `<=`)"


def test_cache_miss_and_custom_default(ex):
    cache = ex.TTLCache(60, ex.FakeClock())
    assert cache.get("missing") is None
    assert cache.get("missing", "fallback") == "fallback"


def test_cache_set_again_refreshes_the_timer(ex):
    clock = ex.FakeClock()
    cache = ex.TTLCache(60, clock)
    cache.set("a", 1)
    clock.advance(40)
    cache.set("a", 2)
    clock.advance(40)  # 80s after the first set, 40s after the second
    assert cache.get("a") == 2


def test_cache_len_counts_only_live_entries(ex):
    clock = ex.FakeClock()
    cache = ex.TTLCache(60, clock)
    assert len(cache) == 0
    cache.set("old", 1)
    clock.advance(30)
    cache.set("new", 2)
    assert len(cache) == 2
    clock.advance(31)  # "old" is 61s old, "new" is 31s old
    assert len(cache) == 1
    assert cache.get("new") == 2


def test_cache_works_with_the_default_real_clock(ex):
    cache = ex.TTLCache(3600)  # no clock injected: time.monotonic
    cache.set("k", "v")
    assert cache.get("k") == "v"


# ---------------------------------------------------------------------------- exercise 3 ----
def test_fetch_ticket_returns_json_and_sends_accept_header(ex):
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"id": 42, "subject": "Printer on fire", "body": "help"})

    ticket = ex.fetch_ticket(client_for(handler), 42)
    assert ticket["subject"] == "Printer on fire"
    assert len(seen) == 1
    assert seen[0].method == "GET"
    assert seen[0].url.path == "/tickets/42"
    assert seen[0].headers["accept"] == "application/json"


def test_fetch_ticket_404_is_ticket_not_found(ex):
    client = client_for(lambda request: httpx.Response(404, json={"error": "nope"}))
    with pytest.raises(ex.TicketNotFound) as info:
        ex.fetch_ticket(client, 7)
    assert info.value.ticket_id == 7


@pytest.mark.parametrize("status", [401, 429, 500, 503])
def test_fetch_ticket_other_errors_mention_the_status(ex, status):
    client = client_for(lambda request: httpx.Response(status))
    with pytest.raises(ex.HelpdeskError, match=str(status)) as info:
        ex.fetch_ticket(client, 1)
    assert not isinstance(info.value, ex.TicketNotFound)


def test_fetch_ticket_network_failure_becomes_helpdesk_error(ex):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connection refused", request=request)

    with pytest.raises(ex.HelpdeskError) as info:
        ex.fetch_ticket(client_for(handler), 1)
    assert isinstance(info.value.__cause__, httpx.ConnectError), "chain it: `raise ... from exc`"


def test_fetch_ticket_timeout_becomes_helpdesk_error(ex):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("too slow", request=request)

    with pytest.raises(ex.HelpdeskError):
        ex.fetch_ticket(client_for(handler), 1)


# ---------------------------------------------------------------------------- exercise 4 ----
TICKET = {"subject": "Invoice 17 is wrong", "body": "We were billed twice for March."}


def test_summarize_sends_subject_body_and_system_prompt(ex):
    claude = FakeAnthropic(["Customer was double billed for March."])
    summary = ex.summarize_ticket(claude, TICKET)
    assert summary == "Customer was double billed for March."

    (call,) = claude.calls
    assert call["system"] == ex.SUMMARY_SYSTEM
    assert call["messages"] == [
        {
            "role": "user",
            "content": "Subject: Invoice 17 is wrong\n\nWe were billed twice for March.",
        }
    ]
    assert call["model"] == "claude-haiku-5-5"
    assert call["max_tokens"] == 300


def test_summarize_strips_the_reply_and_honours_model(ex):
    claude = FakeAnthropic(["  Short.\n"])
    assert ex.summarize_ticket(claude, TICKET, model="claude-sonnet-5-5") == "Short."
    assert claude.calls[0]["model"] == "claude-sonnet-5-5"


def test_summarize_ignores_thinking_blocks(ex):
    reply = Message(
        id="msg_1",
        type="message",
        role="assistant",
        model="m",
        content=[
            ThinkingBlock(type="thinking", thinking="let me think", signature="sig"),
            TextBlock(type="text", text="One sentence.", citations=None),
        ],
        stop_reason="end_turn",
        stop_sequence=None,
        usage=Usage(input_tokens=1, output_tokens=1),
    )
    assert ex.summarize_ticket(FakeAnthropic([reply]), TICKET) == "One sentence."


@pytest.mark.parametrize("body", ["", "   \n\t "])
def test_summarize_skips_the_api_for_an_empty_body(ex, body):
    claude = FakeAnthropic([])  # an empty script: ANY call would raise AssertionError
    assert ex.summarize_ticket(claude, {"subject": "hi", "body": body}) == ex.EMPTY_TICKET
    assert claude.calls == []


def test_summarize_truncates_giant_bodies(ex):
    claude = FakeAnthropic(["ok"])
    giant = {"subject": "dump", "body": "x" * 50_000}
    ex.summarize_ticket(claude, giant)
    sent = claude.calls[0]["messages"][0]["content"]
    assert sent.startswith("Subject: dump\n\n")
    assert sent.count("x") == ex.MAX_BODY_CHARS, "send only the first MAX_BODY_CHARS of the body"


def test_summarize_lets_api_errors_through(ex):
    claude = FakeAnthropic([api_error(401, "bad key")])
    with pytest.raises(Exception, match="bad key"):
        ex.summarize_ticket(claude, TICKET)


# ---------------------------------------------------------------------------- exercise 5 ----
def test_mock_client_dict_route_is_a_200_json_response(ex):
    client, seen = ex.make_mock_client({"GET /tickets/1": {"id": 1}})
    response = client.get("/tickets/1")
    assert response.status_code == 200
    assert response.json() == {"id": 1}
    assert len(seen) == 1


def test_mock_client_uses_base_url(ex):
    client, seen = ex.make_mock_client({"GET /ping": {}}, base_url="https://other.example.test")
    client.get("/ping")
    assert seen[0].url.host == "other.example.test"


def test_mock_client_response_route_returned_as_is_and_reusable(ex):
    client, _ = ex.make_mock_client({"GET /tickets/9": httpx.Response(404, json={"e": "x"})})
    assert client.get("/tickets/9").status_code == 404
    assert client.get("/tickets/9").status_code == 404  # same route twice must still work


def test_mock_client_function_route_sees_the_request(ex):
    def echo(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"token": request.headers.get("authorization")})

    client, _ = ex.make_mock_client({"POST /echo": echo})
    response = client.post("/echo", headers={"Authorization": "Bearer abc"})
    assert response.json() == {"token": "Bearer abc"}


def test_mock_client_records_requests_in_order(ex):
    client, seen = ex.make_mock_client({"GET /a": {}, "GET /b": {}, "POST /a": {}})
    client.get("/b")
    client.get("/a")
    client.post("/a")
    assert [(r.method, r.url.path) for r in seen] == [("GET", "/b"), ("GET", "/a"), ("POST", "/a")]


def test_mock_client_unknown_route_fails_loudly(ex):
    client, _ = ex.make_mock_client({"GET /tickets/1": {}})
    with pytest.raises(AssertionError, match=r"unexpected request: GET /tickets/2"):
        client.get("/tickets/2")
    with pytest.raises(AssertionError, match="unexpected request: DELETE /tickets/1"):
        client.delete("/tickets/1")  # same path, different method: still not a known route


# ---------------------------------------------------------------------------- exercise 6 ----
def wire(ex, *, replies=("Double billed.",), routes=None):
    """A fully faked world: HTTP double + FakeAnthropic + a cache on a controllable clock."""
    clock = ex.FakeClock()
    cache = ex.TTLCache(600, clock)
    http, seen = ex.make_mock_client(
        routes
        if routes is not None
        else {"GET /tickets/5": {"subject": "Invoice", "body": "Twice."}}
    )
    claude = FakeAnthropic(list(replies))
    return http, claude, cache, clock, seen


def test_triage_miss_then_hit(ex):
    http, claude, cache, _, seen = wire(ex)
    first = ex.triage_ticket(http, claude, 5, cache)
    assert first == {"ticket_id": 5, "summary": "Double billed.", "cached": False}

    second = ex.triage_ticket(http, claude, 5, cache)
    assert second == {"ticket_id": 5, "summary": "Double billed.", "cached": True}
    assert len(seen) == 1, "a cache hit must not call the helpdesk again"
    assert len(claude.calls) == 1, "a cache hit must not call Claude again"


def test_triage_refetches_after_the_ttl(ex):
    http, claude, cache, clock, seen = wire(ex, replies=["first", "second"])
    ex.triage_ticket(http, claude, 5, cache)
    clock.advance(600)
    again = ex.triage_ticket(http, claude, 5, cache)
    assert again["summary"] == "second"
    assert again["cached"] is False
    assert len(seen) == 2
    assert len(claude.calls) == 2


def test_triage_missing_ticket_never_reaches_claude_or_the_cache(ex):
    http, claude, cache, _, _ = wire(ex, routes={"GET /tickets/5": httpx.Response(404)})
    with pytest.raises(ex.TicketNotFound):
        ex.triage_ticket(http, claude, 5, cache)
    assert claude.calls == []
    assert len(cache) == 0


def test_triage_caches_each_ticket_separately(ex):
    routes = {
        "GET /tickets/1": {"subject": "A", "body": "aaa"},
        "GET /tickets/2": {"subject": "B", "body": "bbb"},
    }
    http, claude, cache, _, _ = wire(ex, replies=["sum-A", "sum-B"], routes=routes)
    assert ex.triage_ticket(http, claude, 1, cache)["summary"] == "sum-A"
    assert ex.triage_ticket(http, claude, 2, cache)["summary"] == "sum-B"
    assert ex.triage_ticket(http, claude, 1, cache)["cached"] is True


def test_triage_an_empty_summary_is_still_a_cache_hit(ex):
    http, claude, cache, _, seen = wire(ex, replies=["   "])  # strips to ""
    assert ex.triage_ticket(http, claude, 5, cache)["summary"] == ""
    again = ex.triage_ticket(http, claude, 5, cache)
    assert again["cached"] is True, "'' is a real cached value: test `is not None`, not truthiness"
    assert len(seen) == 1


def test_triage_propagates_helpdesk_outage(ex):
    http, claude, cache, _, _ = wire(ex, routes={"GET /tickets/5": httpx.Response(503)})
    with pytest.raises(ex.HelpdeskError, match="503"):
        ex.triage_ticket(http, claude, 5, cache)
    assert claude.calls == []


# ---------------------------------------------------------------------------- exercise 7 ----
def _price_variants(ex):
    """Five buggy copies of format_price. The learner's cases must expose every one of them."""

    def parts(cents):
        sign = "-" if cents < 0 else ""
        dollars, rem = divmod(abs(cents), 100)
        return sign, dollars, rem

    def no_separator(cents):
        sign, dollars, rem = parts(cents)
        return f"{sign}${dollars}.{rem:02d}"

    def no_padding(cents):
        sign, dollars, rem = parts(cents)
        return f"{sign}${dollars:,}.{rem}"

    def bad_negative(cents):
        sign, dollars, rem = parts(cents)
        return f"${sign}{dollars:,}.{rem:02d}"  # "$-2.50" instead of "-$2.50"

    def blank_zero(cents):
        return "" if cents == 0 else ex.format_price(cents)

    def separator_off_at_the_boundary(cents):
        sign, dollars, rem = parts(cents)
        shown = f"{dollars:,}" if dollars > 1000 else str(dollars)  # should be >= 1000
        return f"{sign}${shown}.{rem:02d}"

    return {
        "forgets the thousands separator": no_separator,
        "forgets to zero-pad the cents": no_padding,
        "puts the minus sign after the $": bad_negative,
        "returns '' for zero": blank_zero,
        "breaks the separator exactly at $1,000.00": separator_off_at_the_boundary,
    }


def test_price_cases_is_a_real_table(ex):
    cases = ex.price_cases()
    assert len(cases) >= 5, "five bug classes need at least five cases"
    assert all(isinstance(c, int) and isinstance(e, str) for c, e in cases)
    assert len({c for c, _ in cases}) == len(cases), "duplicate inputs add nothing"


def test_price_cases_agree_with_the_real_implementation(ex):
    for cents, expected in ex.price_cases():
        assert ex.format_price(cents) == expected, (
            f"your case ({cents}, {expected!r}) is wrong: the real function returns "
            f"{ex.format_price(cents)!r}. A test that disagrees with correct code is a bad test."
        )


def test_price_cases_catch_every_planted_bug(ex):
    cases = ex.price_cases()
    survivors = [
        name
        for name, buggy in _price_variants(ex).items()
        if all(buggy(cents) == expected for cents, expected in cases)
    ]
    assert not survivors, (
        "these bugs would ship because no case of yours fails on them: " + "; ".join(survivors)
    )


# ---------------------------------------------------------------------------- exercise 8 ----
REPORT = "Ticket 5\nPriority: high\nSummary: Double billed.\n"


def test_golden_match_passes(ex, tmp_path):
    golden = tmp_path / "report.txt"
    golden.write_text(REPORT)
    ex.check_golden(REPORT, golden)  # no exception == pass


def test_golden_mismatch_shows_a_diff(ex, tmp_path):
    golden = tmp_path / "report.txt"
    golden.write_text(REPORT)
    changed = REPORT.replace("Priority: high", "Priority: low")
    with pytest.raises(AssertionError) as info:
        ex.check_golden(changed, golden)
    message = str(info.value)
    assert "-Priority: high" in message and "+Priority: low" in message, (
        "include difflib.unified_diff(golden_lines, actual_lines, ...) in the message"
    )
    assert "Ticket 5" in message or "report.txt" in message


def test_golden_missing_file_fails_instead_of_creating_it(ex, tmp_path):
    golden = tmp_path / "nope.txt"
    with pytest.raises(AssertionError, match="update=True"):
        ex.check_golden(REPORT, golden)
    assert not golden.exists(), "never create the golden silently: the test would pass forever"


def test_golden_update_writes_the_file_and_parent_folders(ex, tmp_path):
    golden = tmp_path / "deep" / "er" / "report.txt"
    ex.check_golden(REPORT, golden, update=True)
    assert golden.read_text() == REPORT
    ex.check_golden(REPORT, golden)  # and now it matches


def test_golden_update_overwrites_an_old_snapshot(ex, tmp_path):
    golden = tmp_path / "report.txt"
    golden.write_text("old\n")
    ex.check_golden(REPORT, golden, update=True)
    assert golden.read_text() == REPORT


def test_golden_ignores_windows_line_endings(ex, tmp_path):
    golden = tmp_path / "report.txt"
    golden.write_bytes(REPORT.replace("\n", "\r\n").encode())
    ex.check_golden(REPORT, golden)
