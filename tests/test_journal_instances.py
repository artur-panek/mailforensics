from fnmatch import fnmatchcase
from types import SimpleNamespace

import pytest

from mailforensics import journal


@pytest.fixture
def unit_journal(monkeypatch):
    records = {
        unit: f"record from {unit}"
        for unit in (
            "postfix.service", "postfix@-.service", "postfix@outbound.service",
            "rspamd.service", "custom.service", "postfix-resolvconf.service",
        )
    }
    monkeypatch.setattr(journal.shutil, "which", lambda name: "/usr/bin/journalctl")

    def run(command, **kwargs):
        patterns = [command[i + 1] for i, value in enumerate(command) if value == "-u"]
        patterns = [p if p.endswith(".service") else p + ".service" for p in patterns]
        lines = [text for unit, text in records.items() if any(fnmatchcase(unit, p) for p in patterns)]
        return SimpleNamespace(returncode=0, stdout="\n".join(lines), stderr="")

    monkeypatch.setattr(journal.subprocess, "run", run)


@pytest.mark.parametrize("unit", [
    "postfix.service", "postfix@-.service", "postfix@outbound.service", "rspamd.service",
])
def test_default_journal_includes_mail_service_and_instance_records(unit, unit_journal):
    lines = journal.read_journal()

    assert f"record from {unit}" in lines
    assert "record from custom.service" not in lines
    assert "record from postfix-resolvconf.service" not in lines


def test_explicit_units_replace_default_mail_services(unit_journal):
    assert journal.read_journal(units=["custom.service"]) == ["record from custom.service"]
