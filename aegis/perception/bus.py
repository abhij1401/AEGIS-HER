"""
AEGIS-HER Inter-Module Event Bus
Facilitates message passing across Perception, Decision, Vault, and Responder tiers.
Supports edge NATS protocol with high-performance in-memory fallback.
"""

import asyncio
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class Event:
    topic: str
    payload: Dict[str, Any]
    timestamp: float = field(default_factory=time.time)
    source: str = "edge-node"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "topic": self.topic,
            "payload": self.payload,
            "timestamp": self.timestamp,
            "source": self.source,
        }


class EventBus:
    """Lightweight Pub/Sub message broker with in-memory routing and optional NATS transport."""

    def __init__(self, nats_url: Optional[str] = None):
        self.nats_url = nats_url
        self._subscribers: Dict[str, List[Callable[[Event], Any]]] = defaultdict(list)
        self._history: List[Event] = []
        self._max_history = 500
        self._nats_client = None

    async def connect_nats(self) -> bool:
        """Attempts to establish connection to NATS message broker if installed."""
        if not self.nats_url:
            return False
        try:
            import nats  # Optional dependency
            self._nats_client = await nats.connect(self.nats_url)
            return True
        except Exception:
            self._nats_client = None
            return False

    def subscribe(self, topic: str, callback: Callable[[Event], Any]):
        """Registers a callback for a specific topic (or '*' for all topics)."""
        self._subscribers[topic].append(callback)

    def publish(self, topic: str, payload: Dict[str, Any], source: str = "edge-node") -> Event:
        """Publishes an event to all registered topic subscribers."""
        event = Event(topic=topic, payload=payload, timestamp=time.time(), source=source)
        self._history.append(event)
        if len(self._history) > self._max_history:
            self._history.pop(0)

        # Call exact topic subscribers
        for handler in self._subscribers.get(topic, []):
            try:
                res = handler(event)
                if asyncio.iscoroutine(res):
                    asyncio.create_task(res)
            except Exception as e:
                print(f"[EventBus] Error in subscriber callback for {topic}: {e}")

        # Call wildcard subscribers
        for handler in self._subscribers.get("*", []):
            try:
                res = handler(event)
                if asyncio.iscoroutine(res):
                    asyncio.create_task(res)
            except Exception as e:
                print(f"[EventBus] Error in wildcard subscriber: {e}")

        return event

    def get_recent_events(self, topic: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Returns recent events for inspection and dashboard audit."""
        events = self._history
        if topic:
            events = [e for e in events if e.topic == topic]
        return [e.to_dict() for e in events[-limit:]]


# Global singleton instance for easy tier-to-tier communication
bus = EventBus()
