import time

from hookperch import live
from hookperch.live import CHANGE, GONE, LiveUpdates, stream_signals


def test_only_the_concerned_page_is_notified():
    updates = LiveUpdates()
    first, second = updates.subscribe(1, "a"), updates.subscribe(2, "a")
    updates.publish(1)
    assert first.signals.get_nowait() == CHANGE
    assert second.signals.empty()


def test_many_changes_do_not_block_reception():
    updates = LiveUpdates()
    subscriber = updates.subscribe(1, "a")
    for _ in range(50):
        updates.publish(1)
    assert subscriber.signals.qsize() == 2


def test_open_pages_are_limited_per_address_and_in_total(monkeypatch):
    monkeypatch.setattr(live, "MAXIMUM_SUBSCRIBERS", 7)
    updates = LiveUpdates()
    first = [updates.subscribe(1, "a") for _ in range(6)]
    assert first[4] and first[5] is None
    assert updates.subscribe(1, "b")
    assert updates.subscribe(1, "c")
    assert updates.subscribe(1, "d") is None
    updates.unsubscribe(first[0])
    assert updates.subscribe(1, "d")


def test_stream_ends_when_the_url_is_deleted():
    updates = LiveUpdates()
    subscriber = updates.subscribe(1, "a")
    updates.publish(1)
    updates.publish(1, GONE)
    events = list(stream_signals(subscriber, int(time.time()) + 60))
    assert events[1:] == ["event: change\ndata: {}\n\n", "event: gone\ndata: {}\n\n"]


def test_silent_stream_stays_open_until_expiry(monkeypatch):
    monkeypatch.setattr(live, "HEARTBEAT_SECONDS", 0.01)
    subscriber = LiveUpdates().subscribe(1, "a")
    events = list(stream_signals(subscriber, time.time() + 0.1))
    assert events[1] == ": still here\n\n"
    assert events[-1] == "event: gone\ndata: {}\n\n"
