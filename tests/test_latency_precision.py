from datetime import UTC, datetime, timedelta

import pytest

from mailforensics.latency import latency_spans, total_observed_ms
from mailforensics.model import Event, Trace


@pytest.mark.parametrize(
    ("microseconds", "expected_ms"),
    [
        (0, 0), (999, 0), (1000, 1), (1001000, 1001), (1001999, 1001),
        (1003000, 1003), (2002000, 2002),
    ],
)
def test_latency_preserves_whole_milliseconds(microseconds, expected_ms):
    start = datetime(2026, 10, 4, 5, 0, tzinfo=UTC)
    events = [
        Event(
            timestamp=timestamp,
            source="application",
            host="example",
            component="submission",
            kind="activity",
            message="observed",
        )
        for timestamp in (start, start + timedelta(microseconds=microseconds))
    ]
    trace = Trace(events, set(), set(), set(), "latency precision")

    assert [span.duration_ms for span in latency_spans(trace)] == [expected_ms]
    assert total_observed_ms(trace) == expected_ms
