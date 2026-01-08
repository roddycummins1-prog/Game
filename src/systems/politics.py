"""
Political Simulation System.
Handles factions, power dynamics, laws, and governance.
"""

from typing import Dict, Any, List, Optional, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
import random

from ..core.event import Event, EventBus, EventTypes


class GovernmentType(Enum):
    """Types of city government."""
    MONARCHY = "Monarchy"
    OLIGARCHY = "Oligarchy"
    THEOCRACY = "Theocracy"
    REPUBLIC = "Republic"
    COUNCIL = "Council"


class LawCategory(Enum):
    """Categories of laws."""
    CRIMINAL = "Criminal"
    TRADE = "Trade"
    CIVIL = "Civil"
    RELIGIOUS = "Religious"
    MILITARY = "Military"
    TAX = "Tax"


@dataclass
class Law:
    """Represents a law in the city."""
    id: str
    name: str
    description: str
    category: str
    enacted_day: int
    enacted_by: str  # Entity ID
    supporters: List[str] = field(default_factory=list)  # Faction IDs
    opponents: List[str] = field(default_factory=list)
    effects: Dict[str, Any] = field(default_factory=dict)
    penalty: str = ""
    active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'enacted_day': self.enacted_day,
            'enacted_by': self.enacted_by,
            'supporters': self.supporters.copy(),
            'opponents': self.opponents.copy(),
            'effects': self.effects.copy(),
            'penalty': self.penalty,
            'active': self.active
        }


@dataclass
class PoliticalOffice:
    """A political office/position in the city."""
    id: str
    name: str
    current_holder_id: Optional[str] = None
    appointed_day: int = 0
    term_length: int = 0  # Days, 0 = lifetime
    powers: List[str] = field(default_factory=list)
    requirements: Dict[str, Any] = field(default_factory=dict)
    can_be_elected: bool = False
    appointer_office_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'current_holder_id': self.current_holder_id,
            'appointed_day': self.appointed_day,
            'term_length': self.term_length,
            'powers': self.powers.copy(),
            'requirements': self.requirements.copy(),
            'can_be_elected': self.can_be_elected,
            'appointer_office_id': self.appointer_office_id
        }


class PoliticsSystem:
    """
    Manages the city's political system including:
    - Factions and their power dynamics
    - Laws and their enforcement
    - Political offices and succession
    - Elections and appointments
    - Political events and intrigue
    """

    def __init__(self, game: 'Game'):
        self.game = game
        self.event_bus = game.event_bus

        # Government structure
        self.government_type = GovernmentType.OLIGARCHY
        self.city_name = "Unknown"

        # Laws
        self.laws: Dict[str, Law] = {}
        self._init_default_laws()

        # Political offices
        self.offices: Dict[str, PoliticalOffice] = {}
        self._init_default_offices()

        # Political state
        self.stability: int = 75  # 0-100
        self.unrest: int = 10  # 0-100
        self.corruption: int = 20  # 0-100

        # Power balance (faction ID -> power level)
        self.faction_power: Dict[str, int] = {}

        # Political events queue
        self.pending_events: List[Dict[str, Any]] = []

        # Register event handlers
        self._setup_events()

    def _init_default_laws(self) -> None:
        """Initialize default city laws."""
        default_laws = [
            Law("murder", "Murder is Forbidden", "Taking a life without just cause is punishable by death.",
                "Criminal", 0, "founding", penalty="Death"),
            Law("theft", "Theft is Forbidden", "Taking another's property is punishable by fine or imprisonment.",
                "Criminal", 0, "founding", penalty="Fine or imprisonment"),
            Law("assault", "Assault is Forbidden", "Physical violence is punishable by fine or imprisonment.",
                "Criminal", 0, "founding", penalty="Fine"),
            Law("trade_license", "Trade Licensing", "All merchants must obtain a trade license from the guild.",
                "Trade", 0, "founding", effects={"trade_cost": 100}),
            Law("curfew", "Night Curfew", "Citizens must remain indoors after the tenth bell.",
                "Civil", 0, "founding", effects={"curfew_hour": 22}),
            Law("weapons", "Weapon Restrictions", "Only licensed individuals may carry weapons within city walls.",
                "Civil", 0, "founding"),
            Law("tithe", "Temple Tithe", "Citizens are expected to donate to the temples monthly.",
                "Religious", 0, "founding", effects={"tithe_rate": 0.05}),
            Law("conscription", "City Militia", "Able-bodied citizens may be called to serve in the militia.",
                "Military", 0, "founding"),
            Law("property_tax", "Property Tax", "Property owners pay annual tax based on property value.",
                "Tax", 0, "founding", effects={"property_tax_rate": 0.1}),
            Law("guild_monopoly", "Guild Monopolies", "Only guild members may practice certain trades.",
                "Trade", 0, "founding"),
        ]

        for law in default_laws:
            self.laws[law.id] = law

    def _init_default_offices(self) -> None:
        """Initialize default political offices."""
        offices = [
            PoliticalOffice(
                "lord", "City Lord",
                powers=["enact_laws", "command_guard", "levy_taxes", "declare_war"],
                requirements={"social_class": "Noble"},
                term_length=0  # Lifetime
            ),
            PoliticalOffice(
                "steward", "City Steward",
                powers=["manage_treasury", "collect_taxes"],
                requirements={"social_class": "Noble"},
                appointer_office_id="lord"
            ),
            PoliticalOffice(
                "captain", "Captain of the Guard",
                powers=["command_guard", "enforce_laws", "arrest"],
                requirements={},
                appointer_office_id="lord"
            ),
            PoliticalOffice(
                "magistrate", "City Magistrate",
                powers=["judge_crimes", "settle_disputes"],
                requirements={"skill_law": 5},
                can_be_elected=True,
                term_length=360  # One year
            ),
            PoliticalOffice(
                "guildmaster", "Guildmaster Council Head",
                powers=["regulate_trade", "set_prices"],
                requirements={"social_class": "Merchant"},
                can_be_elected=True,
                term_length=360
            ),
            PoliticalOffice(
                "high_priest", "High Priest",
                powers=["religious_authority", "bless", "excommunicate"],
                requirements={"faction": "temple"},
                term_length=0
            ),
        ]

        for office in offices:
            self.offices[office.id] = office

    def _setup_events(self) -> None:
        """Set up event handlers."""
        self.event_bus.subscribe(EventTypes.DAY_PASSED, self._on_day_passed)
        self.event_bus.subscribe(EventTypes.MONTH_PASSED, self._on_month_passed)
        self.event_bus.subscribe(EventTypes.CRIME_DISCOVERED, self._on_crime_discovered)

    def _on_day_passed(self, event: Event) -> None:
        """Daily political updates."""
        self._update_stability()
        self._check_term_limits()
        self._process_pending_events()

    def _on_month_passed(self, event: Event) -> None:
        """Monthly political updates."""
        self._faction_power_shift()
        self._political_events()
        self._update_corruption()

    def _on_crime_discovered(self, event: Event) -> None:
        """Handle discovered crimes."""
        criminal_id = event.get('criminal_id')
        crime_type = event.get('crime_type')

        if criminal_id and crime_type:
            self._process_crime(criminal_id, crime_type)

    def _update_stability(self) -> None:
        """Update city stability based on various factors."""
        # Stability tends toward equilibrium
        if self.stability < 50:
            self.stability += 1
        elif self.stability > 50:
            self.stability -= 1

        # Unrest affects stability
        if self.unrest > 50:
            self.stability = max(0, self.stability - 2)

        # Corruption affects stability
        if self.corruption > 70:
            self.stability = max(0, self.stability - 1)

    def _check_term_limits(self) -> None:
        """Check if any office terms have expired."""
        current_day = self.game.time.current_time.total_days

        for office in self.offices.values():
            if office.term_length > 0 and office.current_holder_id:
                if current_day - office.appointed_day >= office.term_length:
                    self._end_term(office.id)

    def _end_term(self, office_id: str) -> None:
        """End a term of office."""
        office = self.offices.get(office_id)
        if not office:
            return

        old_holder = office.current_holder_id
        office.current_holder_id = None

        # Emit event
        self.event_bus.emit_simple(
            EventTypes.LEADER_CHANGED,
            office_id=office_id,
            old_holder_id=old_holder,
            new_holder_id=None,
            reason="term_ended"
        )

        # If elected position, schedule election
        if office.can_be_elected:
            self.pending_events.append({
                'type': 'election',
                'office_id': office_id,
                'day': self.game.time.current_time.total_days + 7
            })

    def _process_pending_events(self) -> None:
        """Process pending political events."""
        current_day = self.game.time.current_time.total_days
        events_to_process = [e for e in self.pending_events if e.get('day', 0) <= current_day]

        for event in events_to_process:
            self.pending_events.remove(event)
            event_type = event.get('type')

            if event_type == 'election':
                self._hold_election(event.get('office_id'))

    def _hold_election(self, office_id: str) -> Optional[str]:
        """Hold an election for an office."""
        office = self.offices.get(office_id)
        if not office:
            return None

        # Get eligible candidates (simplified)
        candidates = []
        npcs = self.game.entities.get_by_type('npc')

        for npc in npcs:
            identity = npc.get_component('identity')
            if identity and self._meets_requirements(npc, office.requirements):
                # Calculate votes based on reputation and faction power
                reputation = npc.get_component('reputation')
                votes = 50 + (reputation.general_reputation if reputation else 0)

                # Add faction power
                faction = npc.get_component('faction_membership')
                if faction and faction.primary_faction_id:
                    votes += self.faction_power.get(faction.primary_faction_id, 0)

                # Add some randomness
                votes += random.randint(-20, 20)

                candidates.append((npc.id, votes))

        if not candidates:
            return None

        # Winner is highest votes
        candidates.sort(key=lambda x: x[1], reverse=True)
        winner_id = candidates[0][0]

        # Appoint winner
        self._appoint_to_office(winner_id, office_id)

        # Emit election event
        self.event_bus.emit_simple(
            EventTypes.ELECTION_HELD,
            office_id=office_id,
            winner_id=winner_id,
            candidates=[c[0] for c in candidates]
        )

        return winner_id

    def _meets_requirements(self, entity: 'Entity', requirements: Dict[str, Any]) -> bool:
        """Check if an entity meets office requirements."""
        if not requirements:
            return True

        identity = entity.get_component('identity')
        if not identity:
            return False

        for req, value in requirements.items():
            if req == 'social_class':
                if identity.social_class != value:
                    return False

        return True

    def _appoint_to_office(self, entity_id: str, office_id: str) -> bool:
        """Appoint an entity to an office."""
        office = self.offices.get(office_id)
        if not office:
            return False

        old_holder = office.current_holder_id
        office.current_holder_id = entity_id
        office.appointed_day = self.game.time.current_time.total_days

        # Update entity's titles
        entity = self.game.entities.get(entity_id)
        if entity:
            titles = entity.get_component('title')
            if titles:
                titles.assume_position(office.name, self.city_name,
                                       self.game.time.current_time.total_days)

        # Emit event
        self.event_bus.emit_simple(
            EventTypes.LEADER_CHANGED,
            office_id=office_id,
            old_holder_id=old_holder,
            new_holder_id=entity_id,
            reason="appointment"
        )

        return True

    def _faction_power_shift(self) -> None:
        """Shift faction power based on wealth and influence."""
        factions = self.game.entities.get_by_type('faction')

        for faction in factions:
            fc = faction.get_component('faction')
            if fc:
                # Base power on membership, wealth, and military
                members = len(fc.member_ids)
                power = members * 2 + (fc.wealth // 1000) + fc.military_power

                # Shift existing power toward calculated
                current = self.faction_power.get(faction.id, 50)
                new_power = (current * 2 + power) // 3
                self.faction_power[faction.id] = max(0, min(100, new_power))

    def _political_events(self) -> None:
        """Generate random political events."""
        events = [
            ('scandal', 0.1),
            ('conspiracy', 0.05),
            ('diplomatic_visit', 0.1),
            ('protest', 0.1),
        ]

        for event_type, chance in events:
            if random.random() < chance:
                self._trigger_political_event(event_type)

    def _trigger_political_event(self, event_type: str) -> None:
        """Trigger a specific political event."""
        if event_type == 'scandal':
            # Random official has a scandal
            officials = [o for o in self.offices.values() if o.current_holder_id]
            if officials:
                office = random.choice(officials)
                self.corruption += 5
                self.stability -= 5

        elif event_type == 'conspiracy':
            # Faction plots against another
            self.stability -= 10
            self.unrest += 10

        elif event_type == 'diplomatic_visit':
            self.stability += 5

        elif event_type == 'protest':
            self.unrest += 15
            self.stability -= 5

    def _update_corruption(self) -> None:
        """Update corruption levels."""
        # Corruption naturally grows slowly
        self.corruption = min(100, self.corruption + random.randint(-2, 3))

    def _process_crime(self, criminal_id: str, crime_type: str) -> None:
        """Process a discovered crime."""
        # Get relevant law
        law = self.laws.get(crime_type)
        if not law or not law.active:
            return

        criminal = self.game.entities.get(criminal_id)
        if not criminal:
            return

        # Check if guard captain exists and can process
        captain_office = self.offices.get('captain')
        if not captain_office or not captain_office.current_holder_id:
            return  # No one to enforce the law

        # Schedule trial or immediate punishment based on corruption
        if random.random() < self.corruption / 100:
            # Crime ignored due to corruption
            return

        # Mark criminal as wanted
        criminal.add_tag('wanted')

    def enact_law(self, law: Law, enactor_id: str) -> bool:
        """Enact a new law."""
        if law.id in self.laws:
            return False

        # Check if enactor has authority
        can_enact = False
        for office in self.offices.values():
            if office.current_holder_id == enactor_id:
                if 'enact_laws' in office.powers:
                    can_enact = True
                    break

        if not can_enact:
            return False

        law.enacted_day = self.game.time.current_time.total_days
        law.enacted_by = enactor_id
        self.laws[law.id] = law

        self.event_bus.emit_simple(
            EventTypes.LAW_ENACTED,
            law_id=law.id,
            enactor_id=enactor_id
        )

        return True

    def repeal_law(self, law_id: str, repealer_id: str) -> bool:
        """Repeal an existing law."""
        if law_id not in self.laws:
            return False

        law = self.laws[law_id]

        # Check authority
        can_repeal = False
        for office in self.offices.values():
            if office.current_holder_id == repealer_id:
                if 'enact_laws' in office.powers:
                    can_repeal = True
                    break

        if not can_repeal:
            return False

        law.active = False

        self.event_bus.emit_simple(
            EventTypes.LAW_REPEALED,
            law_id=law_id,
            repealer_id=repealer_id
        )

        return True

    def get_city_lord(self) -> Optional[str]:
        """Get the current city lord's entity ID."""
        lord_office = self.offices.get('lord')
        return lord_office.current_holder_id if lord_office else None

    def get_political_summary(self) -> Dict[str, Any]:
        """Get a summary of the political state."""
        return {
            'government': self.government_type.value,
            'stability': self.stability,
            'unrest': self.unrest,
            'corruption': self.corruption,
            'active_laws': sum(1 for l in self.laws.values() if l.active),
            'offices_filled': sum(1 for o in self.offices.values() if o.current_holder_id),
            'faction_count': len(self.faction_power)
        }

    def update(self) -> List[str]:
        """Called by the main game loop."""
        return []

    def to_dict(self) -> Dict[str, Any]:
        """Serialize politics state."""
        return {
            'government_type': self.government_type.value,
            'city_name': self.city_name,
            'stability': self.stability,
            'unrest': self.unrest,
            'corruption': self.corruption,
            'faction_power': self.faction_power.copy(),
            'laws': {k: v.to_dict() for k, v in self.laws.items()},
            'offices': {k: v.to_dict() for k, v in self.offices.items()},
            'pending_events': [e.copy() for e in self.pending_events]
        }
