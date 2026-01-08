"""
Social Simulation System.
Handles NPC relationships, rumors, social dynamics, and community events.
"""

from typing import Dict, Any, List, Optional, Tuple, Set
from dataclasses import dataclass, field
from enum import Enum
import random

from ..core.event import Event, EventBus, EventTypes


class RumorType(Enum):
    """Types of rumors that can spread."""
    GOSSIP = "gossip"       # Personal information
    SCANDAL = "scandal"     # Damaging information
    NEWS = "news"           # Public events
    SECRET = "secret"       # Hidden information
    PROPHECY = "prophecy"   # Mystical predictions


@dataclass
class Rumor:
    """A piece of information that spreads through the city."""
    id: str
    content: str
    rumor_type: str
    about_entity_id: Optional[str] = None
    truth_value: float = 0.5  # 0 = false, 1 = true
    spread_chance: float = 0.3
    decay_rate: float = 0.1  # Per day
    known_by: Set[str] = field(default_factory=set)  # Entity IDs
    origin_entity_id: Optional[str] = None
    created_day: int = 0
    importance: int = 50  # 0-100

    @property
    def is_widespread(self) -> bool:
        return len(self.known_by) > 10

    @property
    def is_fading(self) -> bool:
        return self.spread_chance < 0.1

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'content': self.content,
            'rumor_type': self.rumor_type,
            'about_entity_id': self.about_entity_id,
            'truth_value': self.truth_value,
            'spread_chance': self.spread_chance,
            'decay_rate': self.decay_rate,
            'known_by': list(self.known_by),
            'origin_entity_id': self.origin_entity_id,
            'created_day': self.created_day,
            'importance': self.importance
        }


@dataclass
class SocialEvent:
    """A social event in the city."""
    id: str
    name: str
    event_type: str  # festival, wedding, funeral, market, trial
    location_id: str
    day: int
    duration_hours: int = 4
    attendees: List[str] = field(default_factory=list)
    organizer_id: Optional[str] = None
    is_public: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'event_type': self.event_type,
            'location_id': self.location_id,
            'day': self.day,
            'duration_hours': self.duration_hours,
            'attendees': self.attendees.copy(),
            'organizer_id': self.organizer_id,
            'is_public': self.is_public
        }


class SocialSystem:
    """
    Manages the city's social dynamics including:
    - Relationship formation and changes
    - Rumor spreading
    - Social events and gatherings
    - Community reputation effects
    - Marriage and family systems
    """

    def __init__(self, game: 'Game'):
        self.game = game
        self.event_bus = game.event_bus

        # Rumors
        self.rumors: Dict[str, Rumor] = {}
        self.rumor_counter: int = 0

        # Social events
        self.upcoming_events: List[SocialEvent] = []
        self.past_events: List[SocialEvent] = []
        self.event_counter: int = 0

        # Social metrics
        self.community_mood: int = 50  # 0-100
        self.social_cohesion: int = 50  # 0-100

        # Register event handlers
        self._setup_events()

    def _setup_events(self) -> None:
        """Set up event handlers."""
        self.event_bus.subscribe(EventTypes.HOUR_PASSED, self._on_hour_passed)
        self.event_bus.subscribe(EventTypes.DAY_PASSED, self._on_day_passed)
        self.event_bus.subscribe(EventTypes.SEASON_CHANGED, self._on_season_changed)

        # Social events
        self.event_bus.subscribe(EventTypes.CRIME_COMMITTED, self._on_crime)
        self.event_bus.subscribe(EventTypes.TRADE_COMPLETED, self._on_trade)
        self.event_bus.subscribe(EventTypes.NPC_DIED, self._on_death)

    def _on_hour_passed(self, event: Event) -> None:
        """Hourly social updates."""
        # NPCs at same location may interact
        self._process_social_interactions()

    def _on_day_passed(self, event: Event) -> None:
        """Daily social updates."""
        self._spread_rumors()
        self._decay_rumors()
        self._process_social_events()
        self._update_relationships()
        self._update_community_mood()

    def _on_season_changed(self, event: Event) -> None:
        """Handle seasonal festivals."""
        season = event.get('new_season')
        self._schedule_seasonal_festival(season)

    def _on_crime(self, event: Event) -> None:
        """Create rumors about crimes."""
        criminal_id = event.source_entity_id
        crime_type = event.get('crime_type', 'crime')
        witnesses = event.get('witnesses', [])

        if witnesses:
            self._create_rumor(
                f"Someone committed {crime_type}!",
                "scandal",
                about_entity_id=criminal_id,
                known_by=set(witnesses),
                importance=70
            )

    def _on_trade(self, event: Event) -> None:
        """Update relationship from trades."""
        buyer_id = event.get('buyer_id')
        seller_id = event.get('seller_id')
        amount = event.get('price', 0)

        if buyer_id and seller_id:
            self._improve_relationship(buyer_id, seller_id, amount // 100)

    def _on_death(self, event: Event) -> None:
        """Handle NPC death social effects."""
        deceased_id = event.source_entity_id
        if deceased_id:
            deceased = self.game.entities.get(deceased_id)
            if deceased:
                identity = deceased.get_component('identity')
                name = identity.name if identity else "Someone"

                self._create_rumor(
                    f"{name} has passed away.",
                    "news",
                    about_entity_id=deceased_id,
                    importance=60,
                    truth_value=1.0
                )

                # Schedule funeral
                self._schedule_funeral(deceased_id)

    def _process_social_interactions(self) -> None:
        """Process social interactions between NPCs at same location."""
        # Group NPCs by location
        location_groups: Dict[str, List[str]] = {}

        npcs = self.game.entities.get_by_type('npc')
        for npc in npcs:
            location = npc.get_component('location')
            if location and location.current_location_id:
                loc_id = location.current_location_id
                if loc_id not in location_groups:
                    location_groups[loc_id] = []
                location_groups[loc_id].append(npc.id)

        # Random interactions at each location
        for loc_id, npc_ids in location_groups.items():
            if len(npc_ids) >= 2:
                # Pick random pairs to interact
                num_interactions = min(len(npc_ids) // 2, 3)
                for _ in range(num_interactions):
                    if len(npc_ids) >= 2:
                        pair = random.sample(npc_ids, 2)
                        self._social_interaction(pair[0], pair[1])

    def _social_interaction(self, entity1_id: str, entity2_id: str) -> None:
        """Process a social interaction between two entities."""
        e1 = self.game.entities.get(entity1_id)
        e2 = self.game.entities.get(entity2_id)

        if not e1 or not e2:
            return

        rel1 = e1.get_component('relationship')
        rel2 = e2.get_component('relationship')

        if not rel1 or not rel2:
            return

        # Get personalities
        ai1 = e1.get_component('ai')
        ai2 = e2.get_component('ai')

        # Determine interaction type
        interaction_types = ['conversation', 'gossip', 'trade_talk', 'argument']
        weights = [0.5, 0.3, 0.15, 0.05]

        if ai1 and ai1.has_trait('aggressive'):
            weights[3] += 0.1
        if ai2 and ai2.has_trait('aggressive'):
            weights[3] += 0.1

        interaction = random.choices(interaction_types, weights=weights)[0]

        # Apply effects
        if interaction == 'conversation':
            self._improve_relationship(entity1_id, entity2_id, 1)
        elif interaction == 'gossip':
            self._share_rumors(entity1_id, entity2_id)
        elif interaction == 'trade_talk':
            # Could lead to future trade
            pass
        elif interaction == 'argument':
            self._damage_relationship(entity1_id, entity2_id, 3)

    def _improve_relationship(self, entity1_id: str, entity2_id: str, amount: int) -> None:
        """Improve relationship between two entities."""
        for eid in [entity1_id, entity2_id]:
            entity = self.game.entities.get(eid)
            if entity:
                rel = entity.get_component('relationship')
                if rel:
                    other_id = entity2_id if eid == entity1_id else entity1_id
                    rel.modify_relationship(other_id, trust=amount, affection=amount)

    def _damage_relationship(self, entity1_id: str, entity2_id: str, amount: int) -> None:
        """Damage relationship between two entities."""
        for eid in [entity1_id, entity2_id]:
            entity = self.game.entities.get(eid)
            if entity:
                rel = entity.get_component('relationship')
                if rel:
                    other_id = entity2_id if eid == entity1_id else entity1_id
                    rel.modify_relationship(other_id, trust=-amount, affection=-amount)

    def _share_rumors(self, entity1_id: str, entity2_id: str) -> None:
        """Share rumors between two entities."""
        for source_id, target_id in [(entity1_id, entity2_id), (entity2_id, entity1_id)]:
            # Find rumors known by source but not target
            for rumor in self.rumors.values():
                if source_id in rumor.known_by and target_id not in rumor.known_by:
                    if random.random() < rumor.spread_chance:
                        rumor.known_by.add(target_id)

                        self.event_bus.emit_simple(
                            EventTypes.RUMOR_SPREAD,
                            rumor_id=rumor.id,
                            from_entity_id=source_id,
                            to_entity_id=target_id
                        )

    def _spread_rumors(self) -> None:
        """Spread rumors through the city daily."""
        for rumor in list(self.rumors.values()):
            if rumor.is_fading:
                continue

            # Each person who knows the rumor might tell others
            current_knowers = list(rumor.known_by)
            for knower_id in current_knowers:
                knower = self.game.entities.get(knower_id)
                if not knower:
                    continue

                location = knower.get_component('location')
                if not location or not location.current_location_id:
                    continue

                # Find others at same location
                others = self.game.entities.query(
                    entity_type='npc',
                    components=['location']
                )

                for other in others:
                    if other.id in rumor.known_by:
                        continue

                    other_loc = other.get_component('location')
                    if other_loc and other_loc.current_location_id == location.current_location_id:
                        if random.random() < rumor.spread_chance:
                            rumor.known_by.add(other.id)

    def _decay_rumors(self) -> None:
        """Decay rumors over time."""
        for rumor in list(self.rumors.values()):
            rumor.spread_chance = max(0, rumor.spread_chance - rumor.decay_rate)

        # Remove completely faded rumors
        self.rumors = {
            k: v for k, v in self.rumors.items()
            if v.spread_chance > 0.01 or len(v.known_by) > 5
        }

    def _create_rumor(self, content: str, rumor_type: str,
                      about_entity_id: Optional[str] = None,
                      origin_entity_id: Optional[str] = None,
                      known_by: Set[str] = None,
                      importance: int = 50,
                      truth_value: float = 0.5) -> Rumor:
        """Create a new rumor."""
        self.rumor_counter += 1
        rumor = Rumor(
            id=f"rumor_{self.rumor_counter}",
            content=content,
            rumor_type=rumor_type,
            about_entity_id=about_entity_id,
            origin_entity_id=origin_entity_id,
            known_by=known_by or set(),
            importance=importance,
            truth_value=truth_value,
            created_day=self.game.time.current_time.total_days
        )
        self.rumors[rumor.id] = rumor
        return rumor

    def _process_social_events(self) -> None:
        """Process scheduled social events."""
        current_day = self.game.time.current_time.total_days

        for event in list(self.upcoming_events):
            if event.day <= current_day:
                self._run_social_event(event)
                self.upcoming_events.remove(event)
                self.past_events.append(event)

    def _run_social_event(self, event: SocialEvent) -> None:
        """Run a social event."""
        # Find NPCs who would attend
        if event.is_public:
            npcs = self.game.entities.get_by_type('npc')
            for npc in npcs:
                # 30% chance to attend public events
                if random.random() < 0.3:
                    event.attendees.append(npc.id)

        # Social interactions at the event
        for i, attendee1 in enumerate(event.attendees):
            for attendee2 in event.attendees[i + 1:]:
                if random.random() < 0.5:
                    self._improve_relationship(attendee1, attendee2, 2)

        # Mood boost from festivals
        if event.event_type == 'festival':
            self.community_mood = min(100, self.community_mood + 10)

    def _schedule_seasonal_festival(self, season: str) -> None:
        """Schedule a seasonal festival."""
        self.event_counter += 1
        festival_names = {
            'Spring': 'Spring Renewal Festival',
            'Summer': 'Midsummer Celebration',
            'Autumn': 'Harvest Festival',
            'Winter': 'Winterfeast'
        }

        event = SocialEvent(
            id=f"event_{self.event_counter}",
            name=festival_names.get(season, 'Festival'),
            event_type='festival',
            location_id='market_square',  # Default location
            day=self.game.time.current_time.total_days + 3,
            duration_hours=12,
            is_public=True
        )
        self.upcoming_events.append(event)

    def _schedule_funeral(self, deceased_id: str) -> None:
        """Schedule a funeral for a deceased NPC."""
        self.event_counter += 1
        deceased = self.game.entities.get(deceased_id)
        name = "Unknown"
        if deceased:
            identity = deceased.get_component('identity')
            if identity:
                name = identity.name

        event = SocialEvent(
            id=f"event_{self.event_counter}",
            name=f"Funeral of {name}",
            event_type='funeral',
            location_id='temple',
            day=self.game.time.current_time.total_days + 1,
            duration_hours=2,
            is_public=True
        )
        self.upcoming_events.append(event)

    def _update_relationships(self) -> None:
        """Daily relationship decay/maintenance."""
        npcs = self.game.entities.get_by_type('npc')

        for npc in npcs:
            rel = npc.get_component('relationship')
            if not rel:
                continue

            # Relationships decay slightly without interaction
            for relationship in rel.relationships.values():
                days_since = self.game.time.current_time.total_days - relationship.last_interaction_day
                if days_since > 7:
                    relationship.affection = max(40, relationship.affection - 1)

    def _update_community_mood(self) -> None:
        """Update overall community mood."""
        # Mood trends toward neutral
        if self.community_mood < 50:
            self.community_mood += 1
        elif self.community_mood > 50:
            self.community_mood -= 1

        # Get economic influence from game
        if self.game.economy:
            # Good economy improves mood
            if self.game.economy.city_treasury > 10000:
                self.community_mood = min(100, self.community_mood + 1)

        # Political stability influences mood
        if self.game.politics:
            if self.game.politics.stability < 30:
                self.community_mood = max(0, self.community_mood - 2)

    def get_rumors_about(self, entity_id: str) -> List[Rumor]:
        """Get all rumors about a specific entity."""
        return [r for r in self.rumors.values() if r.about_entity_id == entity_id]

    def get_rumors_known_by(self, entity_id: str) -> List[Rumor]:
        """Get all rumors known by a specific entity."""
        return [r for r in self.rumors.values() if entity_id in r.known_by]

    def get_social_summary(self) -> Dict[str, Any]:
        """Get a summary of the social state."""
        return {
            'community_mood': self.community_mood,
            'social_cohesion': self.social_cohesion,
            'active_rumors': len(self.rumors),
            'upcoming_events': len(self.upcoming_events),
            'past_events': len(self.past_events)
        }

    def update(self) -> List[str]:
        """Called by the main game loop."""
        return []

    def to_dict(self) -> Dict[str, Any]:
        """Serialize social state."""
        return {
            'community_mood': self.community_mood,
            'social_cohesion': self.social_cohesion,
            'rumors': {k: v.to_dict() for k, v in self.rumors.items()},
            'rumor_counter': self.rumor_counter,
            'upcoming_events': [e.to_dict() for e in self.upcoming_events],
            'past_events': [e.to_dict() for e in self.past_events[-50:]],  # Keep last 50
            'event_counter': self.event_counter
        }
