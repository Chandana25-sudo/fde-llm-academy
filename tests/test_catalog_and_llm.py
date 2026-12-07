"""The course map must match the folders on disk, and the credential helper must be trustworthy."""

from __future__ import annotations

import pytest

from academy import config, llm
from academy.catalog import ENGAGEMENTS, MODULES, find_module


def test_module_numbers_are_unique_and_consecutive():
    assert [m.number for m in MODULES] == list(range(len(MODULES)))


def test_module_slugs_start_with_their_number():
    for m in MODULES:
        assert m.slug.startswith(f"{m.number:02d}_"), m.slug


def slug_of(query: str) -> str | None:
    module = find_module(query)
    return module.slug if module else None


def test_find_module_by_number_and_by_name():
    assert slug_of("7") == "07_claude_api_basics"
    assert slug_of("07") == "07_claude_api_basics"
    assert slug_of("rag") == "10_rag"
    assert slug_of("nope") is None


def test_every_catalogued_module_and_engagement_has_a_folder_with_a_readme():
    for item in (*MODULES, *ENGAGEMENTS):
        assert (item.path / "README.md").exists(), (
            f"{item.path} is in the catalog but has no README.md"
        )


def test_every_module_folder_is_in_the_catalog():
    known = {m.slug for m in MODULES}
    on_disk = {
        p.name
        for p in config.MODULES_DIR.iterdir()
        if p.is_dir() and not p.name.startswith((".", "_"))
    }
    assert on_disk <= known, f"folders not in catalog.py: {sorted(on_disk - known)}"


def test_has_credentials_reads_env_but_never_calls_the_network(tmp_path):
    assert llm.has_credentials({"ANTHROPIC_API_KEY": "sk-ant-x"}) is True
    assert llm.has_credentials({"ANTHROPIC_AUTH_TOKEN": "t"}) is True
    assert llm.has_credentials({"ANTHROPIC_CONFIG_DIR": str(tmp_path)}) is False
    creds = tmp_path / "credentials"
    creds.mkdir()
    (creds / "default.json").write_text("{}")
    assert llm.has_credentials({"ANTHROPIC_CONFIG_DIR": str(tmp_path)}) is True


@pytest.mark.parametrize(("mode", "expected"), [("offline", False), ("live", True)])
def test_forced_modes_override_credential_detection(monkeypatch, mode, expected):
    from academy import runner

    monkeypatch.setattr(config, "MODE", mode)
    assert runner.is_live() is expected
