"""
AI and behavior components for NPCs.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Callable
from enum import Enum
from ..core.entity import Component


class AIState(Enum):
    """States for NPC AI."""
    IDLE = "idle"
    WORKING = "working"
    TRAVELING = "traveling"
    RESTING = "resting"
    SOCIALIZING = "socializing"
    EATING = "eating"
    SHOPPING = "shopping"
    FLEEING = "fleeing"
    FIGHTING = "fighting"
    HIDING = "hiding"
    PATROLLING = "patrolling"


class Personality(Enum):
    """Personality traits that influence AI decisions."""
    BRAVE = "brave"
    COWARDLY = "cowardly"
    GREEDY = "greedy"
    GENEROUS = "generous"
    HONEST = "honest"
    DECEITFUL = "deceitful"
    AMBITIOUS = "ambitious"
    CONTENT = "content"
    SOCIAL = "social"
    RECLUSIVE = "reclusive"
    AGGRESSIVE = "aggressive"
    PEACEFUL = "peaceful"


@dataclass
class ScheduleEntry:
    """An entry in an NPC's daily schedule."""
    hour_start: int
    hour_end: int
    activity: str
    location_id: Optional[str] = None
    priority: int = 1  # Higher = more important

    def is_active(self, hour: int) -> bool:
        """Check if this entry is active at the given hour."""
        if self.hour_start <= self.hour_end:
            return self.hour_start <= hour < self.hour_end
        else:
            # Wraps around midnight
            return hour >= self.hour_start or hour < self.hour_end

    def to_dict(self) -> Dict[str, Any]:
        return {
            'hour_start': self.hour_start,
            'hour_end': self.hour_end,
            'activity': self.activity,
            'location_id': self.location_id,
            'priority': self.priority
        }


@dataclass
class ScheduleComponent(Component):
    """Daily schedule for an NPC."""
    entries: List[ScheduleEntry] = field(default_factory=list)
    current_entry: Optional[ScheduleEntry] = None
    flexible: bool = False  # Can deviate from schedule
    schedule_type: str = "default"  # worker, noble, guard, etc.

    def get_current_activity(self, hour: int) -> Optional[ScheduleEntry]:
        """Get the current scheduled activity."""
        active = [e for e in self.entries if e.is_active(hour)]
        if not active:
            return None
        # Return highest priority entry
        return max(active, key=lambda e: e.priority)

    def add_entry(self, entry: ScheduleEntry) -> None:
        """Add a schedule entry."""
        self.entries.append(entry)

    def clear_schedule(self) -> None:
        """Clear the schedule."""
        self.entries.clear()
        self.current_entry = None

    @classmethod
    def create_worker_schedule(cls, home_id: str, work_id: str) -> 'ScheduleComponent':
        """Create a typical worker's schedule."""
        schedule = cls(schedule_type="worker")
        schedule.entries = [
            ScheduleEntry(6, 7, "waking", home_id),
            ScheduleEntry(7, 8, "eating", home_id),
            ScheduleEntry(8, 12, "working", work_id),
            ScheduleEntry(12, 13, "eating", None),  # Varies
            ScheduleEntry(13, 18, "working", work_id),
            ScheduleEntry(18, 20, "socializing", None),
            ScheduleEntry(20, 21, "eating", home_id),
            ScheduleEntry(21, 6, "resting", home_id),
        ]
        return schedule

    @classmethod
    def create_noble_schedule(cls, home_id: str, court_id: Optional[str] = None) -> 'ScheduleComponent':
        """Create a typical noble's schedule."""
        schedule = cls(schedule_type="noble", flexible=True)
        schedule.entries = [
            ScheduleEntry(8, 9, "waking", home_id),
            ScheduleEntry(9, 10, "eating", home_id),
            ScheduleEntry(10, 13, "business", court_id or home_id),
            ScheduleEntry(13, 14, "eating", home_id),
            ScheduleEntry(14, 17, "socializing", None),
            ScheduleEntry(17, 20, "leisure", home_id),
            ScheduleEntry(20, 22, "eating", home_id),
            ScheduleEntry(22, 8, "resting", home_id),
        ]
        return schedule

    @classmethod
    def create_guard_schedule(cls, barracks_id: str, patrol_id: str) -> 'ScheduleComponent':
        """Create a guard's schedule (day shift)."""
        schedule = cls(schedule_type="guard")
        schedule.entries = [
            ScheduleEntry(5, 6, "waking", barracks_id),
            ScheduleEntry(6, 14, "patrolling", patrol_id),
            ScheduleEntry(14, 15, "eating", barracks_id),
            ScheduleEntry(15, 17, "training", barracks_id),
            ScheduleEntry(17, 20, "resting", barracks_id),
            ScheduleEntry(20, 5, "resting", barracks_id),
        ]
        return schedule

    def to_dict(self) -> Dict[str, Any]:
        return {
            'entries': [e.to_dict() for e in self.entries],
            'flexible': self.flexible,
            'schedule_type': self.schedule_type
        }


@dataclass
class Need:
    """A need that drives NPC behavior."""
    name: str
    current: float = 100.0  # 0-100
    decay_rate: float = 1.0  # Per hour
    critical_threshold: float = 20.0
    satisfied_threshold: float = 80.0

    @property
    def is_critical(self) -> bool:
        return self.current <= self.critical_threshold

    @property
    def is_satisfied(self) -> bool:
        return self.current >= self.satisfied_threshold

    @property
    def urgency(self) -> float:
        """How urgently this need should be addressed (0-1)."""
        return 1.0 - (self.current / 100.0)

    def decay(self, hours: float = 1.0) -> None:
        """Decay the need over time."""
        self.current = max(0, self.current - (self.decay_rate * hours))

    def satisfy(self, amount: float) -> None:
        """Satisfy the need."""
        self.current = min(100, self.current + amount)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'name': self.name,
            'current': self.current,
            'decay_rate': self.decay_rate,
            'critical_threshold': self.critical_threshold,
            'satisfied_threshold': self.satisfied_threshold
        }


@dataclass
class AIComponent(Component):
    """AI behavior component for NPCs."""
    state: str = "idle"
    personality_traits: List[str] = field(default_factory=list)
    goals: List[Dict[str, Any]] = field(default_factory=list)
    # Each goal: {type: str, target: str, priority: int, progress: float}

    needs: Dict[str, Need] = field(default_factory=dict)
    current_action: Optional[str] = None
    action_target: Optional[str] = None
    action_progress: float = 0.0

    memories: List[Dict[str, Any]] = field(default_factory=list)
    # Each memory: {event: str, day: int, importance: int, entities: list}

    morale: int = 50  # 0-100
    stress: int = 0  # 0-100
    loyalty: int = 50  # To their faction/employer

    # Behavioral flags
    will_fight: bool = False
    will_flee: bool = True
    will_report_crimes: bool = True
    is_corrupt: bool = False
    aggression: int = 30  # 0-100
    bravery: int = 50  # 0-100

    def __post_init__(self):
        """Initialize default needs if not set."""
        if not self.needs:
            self.needs = {
                'hunger': Need('hunger', 100, 4.0),  # Gets hungry faster
                'energy': Need('energy', 100, 2.0),
                'social': Need('social', 100, 1.0),
                'safety': Need('safety', 100, 0.5),
                'wealth': Need('wealth', 50, 0.1),
            }

    def set_state(self, state: str) -> None:
        """Change AI state."""
        self.state = state

    def add_goal(self, goal_type: str, target: str, priority: int = 1) -> None:
        """Add a new goal."""
        self.goals.append({
            'type': goal_type,
            'target': target,
            'priority': priority,
            'progress': 0.0
        })
        self.goals.sort(key=lambda g: g['priority'], reverse=True)

    def remove_goal(self, goal_type: str) -> bool:
        """Remove a goal by type."""
        for i, goal in enumerate(self.goals):
            if goal['type'] == goal_type:
                self.goals.pop(i)
                return True
        return False

    def add_memory(self, event: str, day: int, importance: int,
                   entities: List[str] = None) -> None:
        """Add a memory."""
        self.memories.append({
            'event': event,
            'day': day,
            'importance': importance,
            'entities': entities or []
        })
        # Keep only most important/recent memories
        if len(self.memories) > 50:
            self.memories.sort(key=lambda m: m['importance'], reverse=True)
            self.memories = self.memories[:50]

    def recall_about(self, entity_id: str) -> List[Dict[str, Any]]:
        """Recall memories about a specific entity."""
        return [m for m in self.memories if entity_id in m.get('entities', [])]

    def get_most_urgent_need(self) -> Optional[Need]:
        """Get the most urgent need."""
        if not self.needs:
            return None
        return max(self.needs.values(), key=lambda n: n.urgency)

    def update_needs(self, hours: float = 1.0) -> List[str]:
        """Update needs over time. Returns list of critical needs."""
        critical = []
        for need in self.needs.values():
            need.decay(hours)
            if need.is_critical:
                critical.append(need.name)
        return critical

    def has_trait(self, trait: str) -> bool:
        """Check if has a personality trait."""
        return trait.lower() in [t.lower() for t in self.personality_traits]

    def to_dict(self) -> Dict[str, Any]:
        return {
            'state': self.state,
            'personality_traits': self.personality_traits.copy(),
            'goals': [g.copy() for g in self.goals],
            'needs': {k: v.to_dict() for k, v in self.needs.items()},
            'current_action': self.current_action,
            'action_target': self.action_target,
            'action_progress': self.action_progress,
            'memories': [m.copy() for m in self.memories],
            'morale': self.morale,
            'stress': self.stress,
            'loyalty': self.loyalty,
            'will_fight': self.will_fight,
            'will_flee': self.will_flee,
            'will_report_crimes': self.will_report_crimes,
            'is_corrupt': self.is_corrupt,
            'aggression': self.aggression,
            'bravery': self.bravery
        }
