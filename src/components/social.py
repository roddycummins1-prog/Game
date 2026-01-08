"""
Social components for relationships, reputation, and social dynamics.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Set
from enum import Enum
from ..core.entity import Component


class RelationType(Enum):
    """Types of relationships between entities."""
    STRANGER = "stranger"
    ACQUAINTANCE = "acquaintance"
    FRIEND = "friend"
    CLOSE_FRIEND = "close_friend"
    RIVAL = "rival"
    ENEMY = "enemy"
    FAMILY = "family"
    SPOUSE = "spouse"
    EMPLOYER = "employer"
    EMPLOYEE = "employee"
    MENTOR = "mentor"
    STUDENT = "student"
    LOVER = "lover"


@dataclass
class Relationship:
    """Represents a relationship with another entity."""
    target_id: str
    relation_type: str = "stranger"
    trust: int = 50  # 0-100
    affection: int = 50  # 0-100
    respect: int = 50  # 0-100
    fear: int = 0  # 0-100
    history: List[str] = field(default_factory=list)  # Past interactions
    secrets_known: List[str] = field(default_factory=list)  # Secrets about target
    last_interaction_day: int = 0

    @property
    def disposition(self) -> int:
        """Overall disposition (-100 to 100)."""
        positive = (self.trust + self.affection + self.respect) / 3
        negative = self.fear / 2
        return int(positive - negative - 50)

    @property
    def is_hostile(self) -> bool:
        return self.disposition < -25

    @property
    def is_friendly(self) -> bool:
        return self.disposition > 25

    def add_history(self, event: str) -> None:
        """Add an event to relationship history."""
        self.history.append(event)
        if len(self.history) > 20:
            self.history.pop(0)

    def modify(self, trust: int = 0, affection: int = 0,
               respect: int = 0, fear: int = 0) -> None:
        """Modify relationship values."""
        self.trust = max(0, min(100, self.trust + trust))
        self.affection = max(0, min(100, self.affection + affection))
        self.respect = max(0, min(100, self.respect + respect))
        self.fear = max(0, min(100, self.fear + fear))

    def to_dict(self) -> Dict[str, Any]:
        return {
            'target_id': self.target_id,
            'relation_type': self.relation_type,
            'trust': self.trust,
            'affection': self.affection,
            'respect': self.respect,
            'fear': self.fear,
            'history': self.history.copy(),
            'secrets_known': self.secrets_known.copy(),
            'last_interaction_day': self.last_interaction_day
        }


@dataclass
class RelationshipComponent(Component):
    """Tracks all relationships for an entity."""
    relationships: Dict[str, Relationship] = field(default_factory=dict)
    family_ids: List[str] = field(default_factory=list)
    spouse_id: Optional[str] = None
    parent_ids: List[str] = field(default_factory=list)
    children_ids: List[str] = field(default_factory=list)

    def get_relationship(self, entity_id: str) -> Relationship:
        """Get or create a relationship with another entity."""
        if entity_id not in self.relationships:
            self.relationships[entity_id] = Relationship(entity_id)
        return self.relationships[entity_id]

    def modify_relationship(self, entity_id: str, **kwargs) -> None:
        """Modify a relationship with another entity."""
        rel = self.get_relationship(entity_id)
        rel.modify(**kwargs)

    def get_friends(self) -> List[str]:
        """Get IDs of friendly entities."""
        return [r.target_id for r in self.relationships.values() if r.is_friendly]

    def get_enemies(self) -> List[str]:
        """Get IDs of hostile entities."""
        return [r.target_id for r in self.relationships.values() if r.is_hostile]

    def to_dict(self) -> Dict[str, Any]:
        return {
            'relationships': {k: v.to_dict() for k, v in self.relationships.items()},
            'family_ids': self.family_ids.copy(),
            'spouse_id': self.spouse_id,
            'parent_ids': self.parent_ids.copy(),
            'children_ids': self.children_ids.copy()
        }


@dataclass
class ReputationFaction:
    """Reputation with a specific faction."""
    faction_id: str
    standing: int = 0  # -100 to 100
    rank: str = "neutral"  # hostile, unfriendly, neutral, friendly, honored, exalted
    known_deeds: List[str] = field(default_factory=list)

    def modify_standing(self, amount: int) -> None:
        self.standing = max(-100, min(100, self.standing + amount))
        self._update_rank()

    def _update_rank(self) -> None:
        if self.standing <= -75:
            self.rank = "hostile"
        elif self.standing <= -25:
            self.rank = "unfriendly"
        elif self.standing <= 25:
            self.rank = "neutral"
        elif self.standing <= 50:
            self.rank = "friendly"
        elif self.standing <= 75:
            self.rank = "honored"
        else:
            self.rank = "exalted"

    def to_dict(self) -> Dict[str, Any]:
        return {
            'faction_id': self.faction_id,
            'standing': self.standing,
            'rank': self.rank,
            'known_deeds': self.known_deeds.copy()
        }


@dataclass
class ReputationComponent(Component):
    """Tracks an entity's reputation across the world."""
    general_reputation: int = 50  # 0-100 (infamy to fame)
    known_traits: List[str] = field(default_factory=list)  # brave, coward, generous, etc.
    titles_earned: List[str] = field(default_factory=list)
    faction_standings: Dict[str, ReputationFaction] = field(default_factory=dict)
    crimes: List[Dict[str, Any]] = field(default_factory=list)
    good_deeds: List[Dict[str, Any]] = field(default_factory=list)
    notoriety: int = 0  # How well-known (0-100)

    def modify_reputation(self, amount: int) -> None:
        """Modify general reputation."""
        self.general_reputation = max(0, min(100, self.general_reputation + amount))

    def add_trait(self, trait: str) -> None:
        """Add a known trait."""
        if trait not in self.known_traits:
            self.known_traits.append(trait)

    def remove_trait(self, trait: str) -> None:
        """Remove a trait."""
        if trait in self.known_traits:
            self.known_traits.remove(trait)

    def get_faction_standing(self, faction_id: str) -> ReputationFaction:
        """Get standing with a faction."""
        if faction_id not in self.faction_standings:
            self.faction_standings[faction_id] = ReputationFaction(faction_id)
        return self.faction_standings[faction_id]

    def record_crime(self, crime_type: str, severity: int,
                     location: str, witnesses: List[str], day: int) -> None:
        """Record a crime committed."""
        self.crimes.append({
            'type': crime_type,
            'severity': severity,
            'location': location,
            'witnesses': witnesses,
            'day': day,
            'caught': len(witnesses) > 0,
            'punished': False
        })
        if witnesses:
            self.modify_reputation(-severity)
            self.notoriety = min(100, self.notoriety + severity // 2)

    def record_good_deed(self, deed_type: str, impact: int,
                         location: str, witnesses: List[str], day: int) -> None:
        """Record a good deed."""
        self.good_deeds.append({
            'type': deed_type,
            'impact': impact,
            'location': location,
            'witnesses': witnesses,
            'day': day
        })
        if witnesses:
            self.modify_reputation(impact)
            self.notoriety = min(100, self.notoriety + impact // 3)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'general_reputation': self.general_reputation,
            'known_traits': self.known_traits.copy(),
            'titles_earned': self.titles_earned.copy(),
            'faction_standings': {k: v.to_dict() for k, v in self.faction_standings.items()},
            'crimes': self.crimes.copy(),
            'good_deeds': self.good_deeds.copy(),
            'notoriety': self.notoriety
        }
