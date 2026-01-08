"""
Identity components for entities.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from enum import Enum
from ..core.entity import Component


class Gender(Enum):
    MALE = "male"
    FEMALE = "female"


class Race(Enum):
    HUMAN = "Human"
    ELF = "Elf"
    DWARF = "Dwarf"
    HALFLING = "Halfling"
    HALF_ORC = "Half-Orc"
    HALF_ELF = "Half-Elf"
    TIEFLING = "Tiefling"
    DRAGONBORN = "Dragonborn"


class SocialClass(Enum):
    NOBLE = "Noble"
    MERCHANT = "Merchant"
    ARTISAN = "Artisan"
    COMMONER = "Commoner"
    PEASANT = "Peasant"
    BEGGAR = "Beggar"
    OUTCAST = "Outcast"


@dataclass
class IdentityComponent(Component):
    """Basic identity information for an entity."""
    name: str = "Unknown"
    title: str = ""  # Sir, Lady, Master, etc.
    surname: str = ""
    nickname: str = ""
    gender: str = "male"
    race: str = "Human"
    age: int = 25
    social_class: str = "Commoner"
    occupation: str = "None"
    description: str = ""
    portrait: str = ""  # ASCII art or reference

    @property
    def full_name(self) -> str:
        """Get the full formatted name."""
        parts = []
        if self.title:
            parts.append(self.title)
        parts.append(self.name)
        if self.surname:
            parts.append(self.surname)
        return ' '.join(parts)

    @property
    def display_name(self) -> str:
        """Get display name (nickname or name)."""
        return self.nickname or self.name

    def to_dict(self) -> Dict[str, Any]:
        return {
            'name': self.name,
            'title': self.title,
            'surname': self.surname,
            'nickname': self.nickname,
            'gender': self.gender,
            'race': self.race,
            'age': self.age,
            'social_class': self.social_class,
            'occupation': self.occupation,
            'description': self.description,
            'portrait': self.portrait
        }
