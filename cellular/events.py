"""
cellular/events.py - Event System (Observer Pattern)
======================================================
Allows cells to emit signals that other systems can listen to.
Critical for Phase 2 (tissue) and Phase 3 (vessel).
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Callable, Any
from collections import defaultdict
import time


class EventType(Enum):
    """All possible event types in the simulation."""
    # Cell lifecycle
    CELL_CREATED = auto()
    CELL_STATE_CHANGED = auto()
    CELL_DEATH = auto()
    
    # Metabolic events
    ATP_CRITICAL = auto()          # ATP dropped below 5%
    ATP_RECOVERED = auto()         # ATP recovered above 50%
    PATHWAY_SWITCHED = auto()      # Aerobic ↔ Anaerobic
    
    # Damage events
    DAMAGE_THRESHOLD_REACHED = auto()  # damage_score crossed a threshold
    PH_CRITICAL = auto()              # pH dropped below 6.5
    ROS_ELEVATED = auto()             # ROS above 0.5
    
    # Simulation events (Phase 2+)
    TISSUE_HYPOXIC = auto()
    VESSEL_OCCLUDED = auto()


@dataclass(frozen=True)
class Event:
    """
    Immutable event object.
    
    Attributes:
        event_type: Type of event
        source_id: ID of the entity that emitted the event
        timestamp: Simulation time when event occurred
        data: Additional event-specific data
    """
    event_type: EventType
    source_id: str
    timestamp: float
    data: dict = field(default_factory=dict)
    
    def __repr__(self) -> str:
        return (
            f"Event({self.event_type.name}, source={self.source_id}, "
            f"t={self.timestamp:.1f}, data={self.data})"
        )


# Type alias for event handlers
EventHandler = Callable[[Event], None]


class EventBus:
    """
    Central event bus for the simulation.
    
    Components register handlers for specific event types.
    When an event is emitted, all registered handlers are called.
    
    Usage:
        bus = EventBus()
        bus.subscribe(EventType.CELL_DEATH, my_handler)
        bus.emit(Event(EventType.CELL_DEATH, "cell_01", 100.0, {"cause": "ATP"}))
    """
    
    def __init__(self):
        self._handlers: dict[EventType, list[EventHandler]] = defaultdict(list)
        self._event_log: list[Event] = []
        self._logging_enabled: bool = True
    
    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """Register a handler for an event type."""
        if handler not in self._handlers[event_type]:
            self._handlers[event_type].append(handler)
    
    def unsubscribe(self, event_type: EventType, handler: EventHandler) -> None:
        """Remove a handler for an event type."""
        if handler in self._handlers[event_type]:
            self._handlers[event_type].remove(handler)
    
    def emit(self, event: Event) -> None:
        """
        Emit an event to all registered handlers.
        Also logs the event if logging is enabled.
        """
        if self._logging_enabled:
            self._event_log.append(event)
        
        for handler in self._handlers.get(event.event_type, []):
            handler(event)
    
    def get_events(
        self,
        event_type: EventType | None = None,
        source_id: str | None = None,
    ) -> list[Event]:
        """Query logged events with optional filters."""
        results = self._event_log
        if event_type is not None:
            results = [e for e in results if e.event_type == event_type]
        if source_id is not None:
            results = [e for e in results if e.source_id == source_id]
        return results
    
    def clear_log(self) -> None:
        """Clear the event log."""
        self._event_log.clear()
    
    @property
    def event_count(self) -> int:
        return len(self._event_log)
    
    def summary(self) -> dict[str, int]:
        """Get count of each event type."""
        counts: dict[str, int] = {}
        for event in self._event_log:
            name = event.event_type.name
            counts[name] = counts.get(name, 0) + 1
        return counts
