"""
Event System for the Medieval City Simulation.
Provides pub/sub event handling for game-wide communication and consequence chains.
"""

from typing import Dict, Any, Callable, List, Optional, Set
from dataclasses import dataclass, field
from collections import defaultdict
from enum import Enum, auto
import time


class EventPriority(Enum):
    """Priority levels for event handlers."""
    LOWEST = 0
    LOW = 1
    NORMAL = 2
    HIGH = 3
    HIGHEST = 4
    SYSTEM = 5  # Reserved for core game systems


@dataclass
class Event:
    """
    Represents a game event that can trigger consequences.
    Events are immutable records of something that happened.
    """
    event_type: str
    data: Dict[str, Any] = field(default_factory=dict)
    source_entity_id: Optional[str] = None
    target_entity_id: Optional[str] = None
    timestamp: float = field(default_factory=time.time)
    game_time: Optional['GameTime'] = None
    cancelled: bool = False
    propagate: bool = True  # If False, stop after first handler

    def cancel(self) -> None:
        """Cancel this event, preventing further handlers from processing it."""
        self.cancelled = True

    def stop_propagation(self) -> None:
        """Stop this event from propagating to lower priority handlers."""
        self.propagate = False

    def get(self, key: str, default: Any = None) -> Any:
        """Get a value from event data."""
        return self.data.get(key, default)

    def __repr__(self) -> str:
        return f"Event({self.event_type}, data={self.data})"


@dataclass
class EventHandler:
    """Wrapper for event handler functions with metadata."""
    callback: Callable[[Event], None]
    priority: EventPriority = EventPriority.NORMAL
    once: bool = False  # If True, remove after first call
    filter_func: Optional[Callable[[Event], bool]] = None


class EventBus:
    """
    Central event bus for the game.
    Allows systems to communicate without direct coupling.
    Supports event chains for consequence cascades.
    """

    def __init__(self):
        self._handlers: Dict[str, List[EventHandler]] = defaultdict(list)
        self._global_handlers: List[EventHandler] = []
        self._event_history: List[Event] = []
        self._history_limit: int = 1000
        self._processing: bool = False
        self._queued_events: List[Event] = []

    def subscribe(self,
                  event_type: str,
                  callback: Callable[[Event], None],
                  priority: EventPriority = EventPriority.NORMAL,
                  once: bool = False,
                  filter_func: Optional[Callable[[Event], bool]] = None) -> None:
        """
        Subscribe to a specific event type.

        Args:
            event_type: The type of event to listen for
            callback: Function to call when event occurs
            priority: Handler priority (higher = called first)
            once: If True, unsubscribe after first call
            filter_func: Optional function to filter which events to handle
        """
        handler = EventHandler(callback, priority, once, filter_func)
        self._handlers[event_type].append(handler)
        # Keep handlers sorted by priority (highest first)
        self._handlers[event_type].sort(key=lambda h: h.priority.value, reverse=True)

    def subscribe_all(self,
                      callback: Callable[[Event], None],
                      priority: EventPriority = EventPriority.NORMAL) -> None:
        """Subscribe to all events."""
        handler = EventHandler(callback, priority)
        self._global_handlers.append(handler)
        self._global_handlers.sort(key=lambda h: h.priority.value, reverse=True)

    def unsubscribe(self, event_type: str, callback: Callable[[Event], None]) -> bool:
        """Unsubscribe a callback from an event type."""
        handlers = self._handlers.get(event_type, [])
        for i, handler in enumerate(handlers):
            if handler.callback == callback:
                handlers.pop(i)
                return True
        return False

    def emit(self, event: Event) -> Event:
        """
        Emit an event to all subscribers.
        If currently processing an event, queue for later.
        Returns the event (possibly modified by handlers).
        """
        if self._processing:
            self._queued_events.append(event)
            return event

        self._processing = True
        try:
            self._process_event(event)

            # Process any events that were queued during handling
            while self._queued_events:
                queued = self._queued_events.pop(0)
                self._process_event(queued)
        finally:
            self._processing = False

        return event

    def _process_event(self, event: Event) -> None:
        """Process a single event through all handlers."""
        # Record in history
        self._event_history.append(event)
        if len(self._event_history) > self._history_limit:
            self._event_history.pop(0)

        # Collect handlers to remove (one-time handlers)
        to_remove: List[tuple] = []

        # Process global handlers first
        for handler in self._global_handlers:
            if event.cancelled:
                break
            if handler.filter_func and not handler.filter_func(event):
                continue
            handler.callback(event)
            if handler.once:
                to_remove.append((None, handler))
            if not event.propagate:
                break

        # Process type-specific handlers
        if event.propagate and not event.cancelled:
            handlers = self._handlers.get(event.event_type, [])
            for handler in handlers:
                if event.cancelled:
                    break
                if handler.filter_func and not handler.filter_func(event):
                    continue
                handler.callback(event)
                if handler.once:
                    to_remove.append((event.event_type, handler))
                if not event.propagate:
                    break

        # Clean up one-time handlers
        for event_type, handler in to_remove:
            if event_type is None:
                self._global_handlers.remove(handler)
            else:
                self._handlers[event_type].remove(handler)

    def emit_simple(self,
                    event_type: str,
                    source_id: Optional[str] = None,
                    target_id: Optional[str] = None,
                    **data) -> Event:
        """Convenience method to emit an event with keyword arguments."""
        event = Event(
            event_type=event_type,
            data=data,
            source_entity_id=source_id,
            target_entity_id=target_id
        )
        return self.emit(event)

    def get_history(self,
                    event_type: Optional[str] = None,
                    limit: int = 100) -> List[Event]:
        """Get recent event history, optionally filtered by type."""
        history = self._event_history
        if event_type:
            history = [e for e in history if e.event_type == event_type]
        return history[-limit:]

    def clear_history(self) -> None:
        """Clear the event history."""
        self._event_history.clear()


# Common event types used throughout the game
class EventTypes:
    """Constants for common event types."""
    # Time events
    HOUR_PASSED = "time.hour_passed"
    DAY_PASSED = "time.day_passed"
    WEEK_PASSED = "time.week_passed"
    MONTH_PASSED = "time.month_passed"
    SEASON_CHANGED = "time.season_changed"
    YEAR_PASSED = "time.year_passed"

    # Economic events
    TRADE_COMPLETED = "economy.trade_completed"
    PRICE_CHANGED = "economy.price_changed"
    GOODS_PRODUCED = "economy.goods_produced"
    GOODS_CONSUMED = "economy.goods_consumed"
    BUSINESS_OPENED = "economy.business_opened"
    BUSINESS_CLOSED = "economy.business_closed"
    TAX_COLLECTED = "economy.tax_collected"

    # Political events
    LAW_ENACTED = "politics.law_enacted"
    LAW_REPEALED = "politics.law_repealed"
    ELECTION_HELD = "politics.election_held"
    LEADER_CHANGED = "politics.leader_changed"
    FACTION_FORMED = "politics.faction_formed"
    FACTION_DISSOLVED = "politics.faction_dissolved"
    ALLIANCE_FORMED = "politics.alliance_formed"
    WAR_DECLARED = "politics.war_declared"
    TREATY_SIGNED = "politics.treaty_signed"

    # Social events
    NPC_BORN = "social.npc_born"
    NPC_DIED = "social.npc_died"
    MARRIAGE = "social.marriage"
    RELATIONSHIP_CHANGED = "social.relationship_changed"
    REPUTATION_CHANGED = "social.reputation_changed"
    RUMOR_SPREAD = "social.rumor_spread"
    CRIME_COMMITTED = "social.crime_committed"
    CRIME_DISCOVERED = "social.crime_discovered"

    # Player events
    PLAYER_ACTION = "player.action"
    PLAYER_ENTERED_LOCATION = "player.entered_location"
    PLAYER_LEFT_LOCATION = "player.left_location"
    PLAYER_SPOKE = "player.spoke"
    PLAYER_TRADED = "player.traded"
    QUEST_STARTED = "player.quest_started"
    QUEST_COMPLETED = "player.quest_completed"
    QUEST_FAILED = "player.quest_failed"

    # Combat events
    COMBAT_STARTED = "combat.started"
    COMBAT_ENDED = "combat.ended"
    ATTACK_MADE = "combat.attack_made"
    DAMAGE_DEALT = "combat.damage_dealt"
    ENTITY_KILLED = "combat.entity_killed"
