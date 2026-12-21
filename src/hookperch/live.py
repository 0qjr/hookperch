import threading
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from queue import Empty, Full, Queue

MAXIMUM_SUBSCRIBERS = 40
MAXIMUM_SUBSCRIBERS_PER_ADDRESS = 5
HEARTBEAT_SECONDS = 5
CHANGE = "change"
GONE = "gone"


@dataclass(eq=False)
class Subscriber:
    bin_id: int
    address: str
    signals: Queue[str] = field(default_factory=lambda: Queue(maxsize=2))

    def notify(self, signal: str) -> None:
        try:
            self.signals.put_nowait(signal)
        except Full:
            return


class LiveUpdates:
    def __init__(self) -> None:
        self.subscribers: set[Subscriber] = set()
        self.lock = threading.Lock()

    def subscribe(self, bin_id: int, address: str) -> Subscriber | None:
        with self.lock:
            same_address = sum(item.address == address for item in self.subscribers)
            if (
                len(self.subscribers) >= MAXIMUM_SUBSCRIBERS
                or same_address >= MAXIMUM_SUBSCRIBERS_PER_ADDRESS
            ):
                return None
            subscriber = Subscriber(bin_id, address)
            self.subscribers.add(subscriber)
            return subscriber

    def unsubscribe(self, subscriber: Subscriber) -> None:
        with self.lock:
            self.subscribers.discard(subscriber)

    def publish(self, bin_id: int, signal: str = CHANGE) -> None:
        with self.lock:
            concerned = [item for item in self.subscribers if item.bin_id == bin_id]
        for subscriber in concerned:
            subscriber.notify(signal)


def stream_signals(subscriber: Subscriber, expires_at: int) -> Iterator[str]:
    yield "retry: 3000\n\n"
    while time.time() < expires_at:
        try:
            signal = subscriber.signals.get(timeout=HEARTBEAT_SECONDS)
        except Empty:
            yield ": still here\n\n"
            continue
        yield format_event(signal)
        if signal == GONE:
            return
    yield format_event(GONE)


def format_event(signal: str) -> str:
    return f"event: {signal}\ndata: {{}}\n\n"
