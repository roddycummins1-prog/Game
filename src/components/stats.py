"""
Stats and skills components for DnD-style character attributes.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from enum import Enum
import random
from ..core.entity import Component


class Ability(Enum):
    """D&D-style ability scores."""
    STRENGTH = "Strength"
    DEXTERITY = "Dexterity"
    CONSTITUTION = "Constitution"
    INTELLIGENCE = "Intelligence"
    WISDOM = "Wisdom"
    CHARISMA = "Charisma"


@dataclass
class StatsComponent(Component):
    """D&D-style character stats."""
    # Ability scores (typically 3-18 for NPCs, can go higher with magic)
    strength: int = 10
    dexterity: int = 10
    constitution: int = 10
    intelligence: int = 10
    wisdom: int = 10
    charisma: int = 10

    # Derived stats
    level: int = 1
    experience: int = 0
    armor_class: int = 10
    hit_points: int = 10
    max_hit_points: int = 10
    speed: int = 30  # feet per round

    # Combat stats
    proficiency_bonus: int = 2
    initiative_bonus: int = 0

    @property
    def strength_mod(self) -> int:
        return (self.strength - 10) // 2

    @property
    def dexterity_mod(self) -> int:
        return (self.dexterity - 10) // 2

    @property
    def constitution_mod(self) -> int:
        return (self.constitution - 10) // 2

    @property
    def intelligence_mod(self) -> int:
        return (self.intelligence - 10) // 2

    @property
    def wisdom_mod(self) -> int:
        return (self.wisdom - 10) // 2

    @property
    def charisma_mod(self) -> int:
        return (self.charisma - 10) // 2

    def get_modifier(self, ability: str) -> int:
        """Get modifier for an ability by name."""
        score = getattr(self, ability.lower(), 10)
        return (score - 10) // 2

    def roll_ability_check(self, ability: str, dc: int) -> tuple[bool, int]:
        """Roll an ability check against a DC."""
        roll = random.randint(1, 20)
        modifier = self.get_modifier(ability)
        total = roll + modifier
        return (total >= dc, total)

    def roll_saving_throw(self, ability: str, dc: int,
                          proficient: bool = False) -> tuple[bool, int]:
        """Roll a saving throw."""
        roll = random.randint(1, 20)
        modifier = self.get_modifier(ability)
        if proficient:
            modifier += self.proficiency_bonus
        total = roll + modifier
        return (total >= dc, total)

    def take_damage(self, amount: int) -> int:
        """Take damage, return actual damage taken."""
        actual = min(amount, self.hit_points)
        self.hit_points -= actual
        return actual

    def heal(self, amount: int) -> int:
        """Heal, return actual healing."""
        actual = min(amount, self.max_hit_points - self.hit_points)
        self.hit_points += actual
        return actual

    def to_dict(self) -> Dict[str, Any]:
        return {
            'strength': self.strength,
            'dexterity': self.dexterity,
            'constitution': self.constitution,
            'intelligence': self.intelligence,
            'wisdom': self.wisdom,
            'charisma': self.charisma,
            'level': self.level,
            'experience': self.experience,
            'armor_class': self.armor_class,
            'hit_points': self.hit_points,
            'max_hit_points': self.max_hit_points,
            'speed': self.speed,
            'proficiency_bonus': self.proficiency_bonus,
            'initiative_bonus': self.initiative_bonus
        }

    @classmethod
    def generate_commoner(cls) -> 'StatsComponent':
        """Generate stats for a typical commoner."""
        return cls(
            strength=random.randint(8, 12),
            dexterity=random.randint(8, 12),
            constitution=random.randint(8, 12),
            intelligence=random.randint(8, 12),
            wisdom=random.randint(8, 12),
            charisma=random.randint(8, 12),
            level=1,
            hit_points=random.randint(4, 8),
            max_hit_points=8
        )

    @classmethod
    def generate_guard(cls) -> 'StatsComponent':
        """Generate stats for a city guard."""
        return cls(
            strength=random.randint(12, 16),
            dexterity=random.randint(10, 14),
            constitution=random.randint(12, 16),
            intelligence=random.randint(8, 12),
            wisdom=random.randint(10, 14),
            charisma=random.randint(8, 12),
            level=2,
            hit_points=random.randint(11, 22),
            max_hit_points=22,
            armor_class=16
        )


@dataclass
class SkillsComponent(Component):
    """Skill proficiencies and expertise."""
    # Skill proficiencies (True if proficient)
    proficiencies: Dict[str, bool] = field(default_factory=dict)
    # Expertise (double proficiency bonus)
    expertise: Dict[str, bool] = field(default_factory=dict)
    # Tool proficiencies
    tool_proficiencies: List[str] = field(default_factory=list)
    # Language proficiencies
    languages: List[str] = field(default_factory=lambda: ["Common"])

    # Standard D&D 5e skills mapped to abilities
    SKILL_ABILITIES: Dict[str, str] = field(default_factory=lambda: {
        'athletics': 'strength',
        'acrobatics': 'dexterity',
        'sleight_of_hand': 'dexterity',
        'stealth': 'dexterity',
        'arcana': 'intelligence',
        'history': 'intelligence',
        'investigation': 'intelligence',
        'nature': 'intelligence',
        'religion': 'intelligence',
        'animal_handling': 'wisdom',
        'insight': 'wisdom',
        'medicine': 'wisdom',
        'perception': 'wisdom',
        'survival': 'wisdom',
        'deception': 'charisma',
        'intimidation': 'charisma',
        'performance': 'charisma',
        'persuasion': 'charisma'
    })

    def add_proficiency(self, skill: str) -> None:
        """Add proficiency in a skill."""
        self.proficiencies[skill.lower()] = True

    def add_expertise(self, skill: str) -> None:
        """Add expertise in a skill (must be proficient first)."""
        skill = skill.lower()
        if self.proficiencies.get(skill):
            self.expertise[skill] = True

    def is_proficient(self, skill: str) -> bool:
        """Check if proficient in a skill."""
        return self.proficiencies.get(skill.lower(), False)

    def has_expertise(self, skill: str) -> bool:
        """Check if has expertise in a skill."""
        return self.expertise.get(skill.lower(), False)

    def get_skill_bonus(self, skill: str, stats: StatsComponent) -> int:
        """Calculate total skill bonus."""
        skill = skill.lower()
        ability = self.SKILL_ABILITIES.get(skill, 'dexterity')
        bonus = stats.get_modifier(ability)

        if self.is_proficient(skill):
            bonus += stats.proficiency_bonus
            if self.has_expertise(skill):
                bonus += stats.proficiency_bonus

        return bonus

    def roll_skill_check(self, skill: str, stats: StatsComponent,
                         dc: int) -> tuple[bool, int]:
        """Roll a skill check against a DC."""
        roll = random.randint(1, 20)
        bonus = self.get_skill_bonus(skill, stats)
        total = roll + bonus
        return (total >= dc, total)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'proficiencies': self.proficiencies.copy(),
            'expertise': self.expertise.copy(),
            'tool_proficiencies': self.tool_proficiencies.copy(),
            'languages': self.languages.copy()
        }


@dataclass
class CharacterClassComponent(Component):
    """D&D character class information."""
    primary_class: str = "Commoner"
    class_levels: Dict[str, int] = field(default_factory=dict)
    subclass: Optional[str] = None
    background: str = "Commoner"
    alignment: str = "True Neutral"
    features: List[str] = field(default_factory=list)
    spell_slots: Dict[int, int] = field(default_factory=dict)  # Level: count

    @property
    def total_level(self) -> int:
        return sum(self.class_levels.values()) or 1

    def add_class_level(self, class_name: str) -> None:
        """Add a level in a class."""
        if class_name not in self.class_levels:
            self.class_levels[class_name] = 0
        self.class_levels[class_name] += 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            'primary_class': self.primary_class,
            'class_levels': self.class_levels.copy(),
            'subclass': self.subclass,
            'background': self.background,
            'alignment': self.alignment,
            'features': self.features.copy(),
            'spell_slots': self.spell_slots.copy()
        }
