import pytest

from mailforensics.postfix import parse_postfix
from mailforensics.trace import find_trace


@pytest.mark.parametrize("first,last", [("sent", "deferred"), ("deferred", "sent")])
def test_equal_timestamp_delivery_results_keep_input_order(first, last):
    prefix = "2026-10-04T05:00:00+00:00 gateway postfix/smtp[123]: "
    lines = [
        prefix + f"DEF{index:03X}: to=<other@example.net>, status=sent (accepted)"
        for index in range(9)
    ]
    lines[1] = prefix + f"ABC123: to=<user@example.net>, status={first} (first result)"
    lines[8] = prefix + f"ABC123: to=<user@example.net>, status={last} (last result)"
    events = parse_postfix(lines)

    trace = find_trace(events, queue_id="ABC123")

    assert trace.status == last
    assert trace.events == [events[1], events[8]]
