import json

import pytest

from mailforensics.cli import main
from mailforensics.postfix import parse_postfix


def _line(style, process, body):
    if style == "classic":
        return f"Oct  4 04:36:49 gateway {process}[1202]: {body}"
    if style == "iso":
        return f"2026-10-04T04:36:49Z gateway {process}[1202]: {body}"
    return f"<14>1 2026-10-04T04:36:49Z gateway {process} 1202 - - {body}"


@pytest.mark.parametrize("style", ["classic", "iso", "rfc5424"])
@pytest.mark.parametrize("service", ["submission", "smtps"])
def test_service_specific_smtpd_tags_retain_received_evidence(style, service):
    line = _line(style, f"postfix/{service}/smtpd", "ABC123: client=client.example.net[192.0.2.1]")

    events = parse_postfix([line], year=2026)

    assert len(events) == 1
    assert events[0].component == "smtpd"
    assert events[0].kind == "received"
    assert events[0].queue_id == "ABC123"
    assert events[0].raw == line


@pytest.mark.parametrize("style", ["classic", "iso", "rfc5424"])
def test_service_specific_smtp_tags_retain_delivery_evidence(style):
    line = _line(
        style, "postfix/relay/smtp",
        "ABC123: to=<user@example.net>, relay=mx.example.net[192.0.2.2]:25, status=sent (250 OK)",
    )

    events = parse_postfix([line], year=2026)

    assert len(events) == 1
    assert events[0].component == "smtp"
    assert events[0].kind == "delivery"
    assert events[0].details["status"] == "sent"
    assert events[0].raw == line


def test_cli_keeps_submission_event_in_queue_trace(tmp_path, capsys):
    line = _line("iso", "postfix/submission/smtpd", "ABC123: client=client.example.net[192.0.2.1]")
    path = tmp_path / "mail.log"
    path.write_text(line + "\n", encoding="utf-8")

    assert main(["--file", str(path), "--queue", "ABC123", "--json", "--no-plugins"]) == 0

    report = json.loads(capsys.readouterr().out)
    assert len(report["events"]) == 1
    assert report["events"][0]["kind"] == "received"
