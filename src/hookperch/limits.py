import ipaddress
import threading
from collections import deque


class RateLimiter:
    def __init__(self, maximum: int, window_seconds: int) -> None:
        self.maximum = maximum
        self.window_seconds = window_seconds
        self.events: dict[str, deque[float]] = {}
        self.next_cleaning = 0.0
        self.lock = threading.Lock()

    def accept(self, address: str | None, now: float) -> bool:
        key = group_address(address)
        with self.lock:
            if now >= self.next_cleaning:
                self.forget_inactive_addresses(now)
            events = self.events.setdefault(key, deque())
            while events and events[0] <= now - self.window_seconds:
                events.popleft()
            if len(events) >= self.maximum:
                return False
            events.append(now)
            return True

    def forget_inactive_addresses(self, now: float) -> None:
        oldest_kept = now - self.window_seconds
        self.events = {
            key: events for key, events in self.events.items() if events[-1] > oldest_kept
        }
        self.next_cleaning = now + self.window_seconds


def group_address(address: str | None) -> str:
    try:
        parsed = ipaddress.ip_address(address or "")
    except ValueError:
        return "unknown"
    if parsed.version == 6:
        return str(ipaddress.ip_network((parsed, 64), strict=False))
    return str(parsed)
