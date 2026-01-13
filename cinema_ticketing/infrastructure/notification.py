from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, List, DefaultDict
from collections import defaultdict

@dataclass(frozen=True)
class AvailabilitySubscription:
    showtime_id: str
    customer_email: str


class InMemoryNotificationBus:
    """
    Simula una notifica asincrona:
    - register(subscription): memorizza gli iscritti
    - publish_available(showtime_id): invoca handler per ogni iscritto
    """
    def __init__(self):
        self._subs: DefaultDict[str, List[AvailabilitySubscription]] = defaultdict(list)
        self._handlers: List[Callable[[AvailabilitySubscription], None]] = []

    def add_handler(self, handler: Callable[[AvailabilitySubscription], None]) -> None:
        self._handlers.append(handler)

    def register(self, sub: AvailabilitySubscription) -> None:
        self._subs[sub.showtime_id].append(sub)

    def publish_available(self, showtime_id: str) -> None:
        subs = self._subs.get(showtime_id, [])
        if not subs:
            return
        for sub in subs:
            for h in self._handlers:
                h(sub)
        # one-shot notification
        self._subs[showtime_id] = []
