"""
Political components for factions, titles, and power dynamics.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Set
from enum import Enum
from ..core.entity import Component


class FactionType(Enum):
    """Types of political factions."""
    NOBLE_HOUSE = "Noble House"
    GUILD = "Guild"
    RELIGIOUS = "Religious Order"
    CRIMINAL = "Criminal Organization"
    MILITARY = "Military Order"
    MERCHANT = "Merchant Consortium"
    COMMONER = "Commoner Movement"
    MAGICAL = "Magical Order"


@dataclass
class FactionMembershipComponent(Component):
    """Tracks faction memberships for an entity."""
    primary_faction_id: Optional[str] = None
    memberships: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    # Each membership: {rank: str, joined_day: int, influence: int, duties: list}

    def join_faction(self, faction_id: str, rank: str = "member",
                     day: int = 0) -> None:
        """Join a faction."""
        self.memberships[faction_id] = {
            'rank': rank,
            'joined_day': day,
            'influence': 0,
            'duties': [],
            'loyalty': 50
        }
        if not self.primary_faction_id:
            self.primary_faction_id = faction_id

    def leave_faction(self, faction_id: str) -> bool:
        """Leave a faction."""
        if faction_id in self.memberships:
            del self.memberships[faction_id]
            if self.primary_faction_id == faction_id:
                self.primary_faction_id = next(iter(self.memberships), None)
            return True
        return False

    def get_rank(self, faction_id: str) -> Optional[str]:
        """Get rank in a faction."""
        if faction_id in self.memberships:
            return self.memberships[faction_id].get('rank')
        return None

    def set_rank(self, faction_id: str, rank: str) -> None:
        """Set rank in a faction."""
        if faction_id in self.memberships:
            self.memberships[faction_id]['rank'] = rank

    def modify_influence(self, faction_id: str, amount: int) -> None:
        """Modify influence in a faction."""
        if faction_id in self.memberships:
            current = self.memberships[faction_id].get('influence', 0)
            self.memberships[faction_id]['influence'] = max(0, current + amount)

    def is_member(self, faction_id: str) -> bool:
        """Check if member of a faction."""
        return faction_id in self.memberships

    def to_dict(self) -> Dict[str, Any]:
        return {
            'primary_faction_id': self.primary_faction_id,
            'memberships': {k: v.copy() for k, v in self.memberships.items()}
        }


@dataclass
class TitleComponent(Component):
    """Tracks titles, ranks, and positions held by an entity."""
    titles: List[Dict[str, Any]] = field(default_factory=list)
    # Each title: {name: str, granted_by: str, granted_day: int, powers: list, responsibilities: list}
    current_positions: List[Dict[str, Any]] = field(default_factory=list)
    # Each position: {title: str, domain: str, since_day: int}
    hereditary_titles: List[str] = field(default_factory=list)

    def grant_title(self, title: str, granted_by: str, day: int,
                    powers: List[str] = None, responsibilities: List[str] = None) -> None:
        """Grant a new title."""
        self.titles.append({
            'name': title,
            'granted_by': granted_by,
            'granted_day': day,
            'powers': powers or [],
            'responsibilities': responsibilities or [],
            'active': True
        })

    def revoke_title(self, title: str) -> bool:
        """Revoke a title."""
        for t in self.titles:
            if t['name'] == title and t['active']:
                t['active'] = False
                return True
        return False

    def has_title(self, title: str) -> bool:
        """Check if has an active title."""
        return any(t['name'] == title and t['active'] for t in self.titles)

    def get_active_titles(self) -> List[str]:
        """Get list of active title names."""
        return [t['name'] for t in self.titles if t['active']]

    def assume_position(self, title: str, domain: str, day: int) -> None:
        """Assume a political position."""
        self.current_positions.append({
            'title': title,
            'domain': domain,
            'since_day': day
        })

    def vacate_position(self, title: str) -> bool:
        """Vacate a political position."""
        for i, pos in enumerate(self.current_positions):
            if pos['title'] == title:
                self.current_positions.pop(i)
                return True
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            'titles': [t.copy() for t in self.titles],
            'current_positions': [p.copy() for p in self.current_positions],
            'hereditary_titles': self.hereditary_titles.copy()
        }


@dataclass
class FactionComponent(Component):
    """Component for faction entities themselves."""
    faction_type: str = "guild"
    motto: str = ""
    founded_year: int = 1
    leader_id: Optional[str] = None
    headquarters_id: Optional[str] = None
    member_ids: List[str] = field(default_factory=list)
    ranks: List[str] = field(default_factory=lambda: ["initiate", "member", "senior", "officer", "leader"])
    wealth: int = 0
    influence: int = 50  # 0-100
    military_power: int = 0  # 0-100
    public_goals: List[str] = field(default_factory=list)
    secret_goals: List[str] = field(default_factory=list)
    allies: List[str] = field(default_factory=list)  # Faction IDs
    enemies: List[str] = field(default_factory=list)  # Faction IDs
    laws_supported: List[str] = field(default_factory=list)
    laws_opposed: List[str] = field(default_factory=list)

    def add_member(self, entity_id: str) -> None:
        if entity_id not in self.member_ids:
            self.member_ids.append(entity_id)

    def remove_member(self, entity_id: str) -> bool:
        if entity_id in self.member_ids:
            self.member_ids.remove(entity_id)
            return True
        return False

    def set_leader(self, entity_id: str) -> None:
        self.leader_id = entity_id

    def add_ally(self, faction_id: str) -> None:
        if faction_id not in self.allies:
            self.allies.append(faction_id)
        if faction_id in self.enemies:
            self.enemies.remove(faction_id)

    def add_enemy(self, faction_id: str) -> None:
        if faction_id not in self.enemies:
            self.enemies.append(faction_id)
        if faction_id in self.allies:
            self.allies.remove(faction_id)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'faction_type': self.faction_type,
            'motto': self.motto,
            'founded_year': self.founded_year,
            'leader_id': self.leader_id,
            'headquarters_id': self.headquarters_id,
            'member_ids': self.member_ids.copy(),
            'ranks': self.ranks.copy(),
            'wealth': self.wealth,
            'influence': self.influence,
            'military_power': self.military_power,
            'public_goals': self.public_goals.copy(),
            'secret_goals': self.secret_goals.copy(),
            'allies': self.allies.copy(),
            'enemies': self.enemies.copy(),
            'laws_supported': self.laws_supported.copy(),
            'laws_opposed': self.laws_opposed.copy()
        }
