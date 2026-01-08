"""
Physical and location components.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from ..core.entity import Component


@dataclass
class PhysicalComponent(Component):
    """Physical attributes of an entity."""
    height: int = 170  # cm
    weight: int = 70   # kg
    health: int = 100
    max_health: int = 100
    stamina: int = 100
    max_stamina: int = 100
    is_alive: bool = True
    is_conscious: bool = True
    conditions: List[str] = field(default_factory=list)  # sick, injured, etc.

    def take_damage(self, amount: int) -> int:
        """Take damage and return actual damage taken."""
        actual = min(amount, self.health)
        self.health -= actual
        if self.health <= 0:
            self.health = 0
            self.is_alive = False
            self.is_conscious = False
        return actual

    def heal(self, amount: int) -> int:
        """Heal and return actual amount healed."""
        if not self.is_alive:
            return 0
        actual = min(amount, self.max_health - self.health)
        self.health += actual
        return actual

    def to_dict(self) -> Dict[str, Any]:
        return {
            'height': self.height,
            'weight': self.weight,
            'health': self.health,
            'max_health': self.max_health,
            'stamina': self.stamina,
            'max_stamina': self.max_stamina,
            'is_alive': self.is_alive,
            'is_conscious': self.is_conscious,
            'conditions': self.conditions.copy()
        }


@dataclass
class LocationComponent(Component):
    """Tracks where an entity is located."""
    current_location_id: Optional[str] = None
    home_location_id: Optional[str] = None
    work_location_id: Optional[str] = None
    position_x: float = 0.0
    position_y: float = 0.0
    region: str = "city"  # city, wilderness, dungeon, etc.

    def move_to(self, location_id: str) -> None:
        """Move to a new location."""
        self.current_location_id = location_id

    def is_at(self, location_id: str) -> bool:
        """Check if at a specific location."""
        return self.current_location_id == location_id

    def is_home(self) -> bool:
        """Check if at home."""
        return self.current_location_id == self.home_location_id

    def is_at_work(self) -> bool:
        """Check if at work."""
        return self.current_location_id == self.work_location_id

    def to_dict(self) -> Dict[str, Any]:
        return {
            'current_location_id': self.current_location_id,
            'home_location_id': self.home_location_id,
            'work_location_id': self.work_location_id,
            'position_x': self.position_x,
            'position_y': self.position_y,
            'region': self.region
        }


@dataclass
class BuildingComponent(Component):
    """Component for building entities."""
    building_type: str = "house"  # shop, tavern, temple, castle, etc.
    size: str = "medium"  # tiny, small, medium, large, huge
    floors: int = 1
    capacity: int = 10  # Max people
    current_occupants: List[str] = field(default_factory=list)  # Entity IDs
    owner_id: Optional[str] = None
    condition: int = 100  # 0-100
    monthly_upkeep: int = 10  # Gold
    connected_locations: List[str] = field(default_factory=list)

    @property
    def is_full(self) -> bool:
        return len(self.current_occupants) >= self.capacity

    def add_occupant(self, entity_id: str) -> bool:
        if self.is_full:
            return False
        if entity_id not in self.current_occupants:
            self.current_occupants.append(entity_id)
        return True

    def remove_occupant(self, entity_id: str) -> bool:
        if entity_id in self.current_occupants:
            self.current_occupants.remove(entity_id)
            return True
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            'building_type': self.building_type,
            'size': self.size,
            'floors': self.floors,
            'capacity': self.capacity,
            'current_occupants': self.current_occupants.copy(),
            'owner_id': self.owner_id,
            'condition': self.condition,
            'monthly_upkeep': self.monthly_upkeep,
            'connected_locations': self.connected_locations.copy()
        }
