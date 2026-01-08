"""
World management system.
Handles the game world, locations, and spatial relationships.
"""

from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field

from ..core.entity import Entity, EntityManager
from ..core.event import EventBus, EventTypes
from .city_generator import CityGenerator


@dataclass
class Location:
    """Represents a location in the world."""
    id: str
    name: str
    location_type: str  # district, building, room, outdoor
    description: str = ""
    parent_id: Optional[str] = None  # Parent location (e.g., district for a building)
    connected_to: List[str] = field(default_factory=list)  # Connected location IDs
    entities_here: List[str] = field(default_factory=list)  # Entity IDs present
    is_indoor: bool = True
    is_public: bool = True
    owner_id: Optional[str] = None
    properties: Dict[str, Any] = field(default_factory=dict)

    def add_entity(self, entity_id: str) -> None:
        if entity_id not in self.entities_here:
            self.entities_here.append(entity_id)

    def remove_entity(self, entity_id: str) -> bool:
        if entity_id in self.entities_here:
            self.entities_here.remove(entity_id)
            return True
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'location_type': self.location_type,
            'description': self.description,
            'parent_id': self.parent_id,
            'connected_to': self.connected_to.copy(),
            'entities_here': self.entities_here.copy(),
            'is_indoor': self.is_indoor,
            'is_public': self.is_public,
            'owner_id': self.owner_id,
            'properties': self.properties.copy()
        }


class World:
    """
    Manages the game world including:
    - Locations and their connections
    - Entity placement
    - World generation
    - Spatial queries
    """

    def __init__(self, game: 'Game'):
        self.game = game
        self.event_bus = game.event_bus

        # Locations
        self.locations: Dict[str, Location] = {}
        self.city_name: str = ""

        # World properties
        self.world_properties: Dict[str, Any] = {
            'time_of_day': 'morning',
            'weather': 'clear',
            'temperature': 'mild'
        }

        # City generator
        self.generator = CityGenerator(game)

        # Register events
        self._setup_events()

    def _setup_events(self) -> None:
        """Set up event handlers."""
        self.event_bus.subscribe(EventTypes.HOUR_PASSED, self._on_hour_passed)
        self.event_bus.subscribe(EventTypes.DAY_PASSED, self._on_day_passed)

    def _on_hour_passed(self, event: 'Event') -> None:
        """Update world on hour change."""
        self._update_time_of_day()
        self._update_npc_locations()

    def _on_day_passed(self, event: 'Event') -> None:
        """Update world daily."""
        self._update_weather()

    def _update_time_of_day(self) -> None:
        """Update time of day based on game time."""
        hour = self.game.time.current_time.hour
        if 5 <= hour < 7:
            self.world_properties['time_of_day'] = 'dawn'
        elif 7 <= hour < 12:
            self.world_properties['time_of_day'] = 'morning'
        elif 12 <= hour < 17:
            self.world_properties['time_of_day'] = 'afternoon'
        elif 17 <= hour < 20:
            self.world_properties['time_of_day'] = 'evening'
        else:
            self.world_properties['time_of_day'] = 'night'

    def _update_weather(self) -> None:
        """Update weather randomly."""
        import random
        season = self.game.time.current_time.season.value

        weather_chances = {
            'Spring': {'clear': 0.4, 'cloudy': 0.3, 'rain': 0.25, 'storm': 0.05},
            'Summer': {'clear': 0.6, 'cloudy': 0.25, 'rain': 0.1, 'storm': 0.05},
            'Autumn': {'clear': 0.3, 'cloudy': 0.35, 'rain': 0.3, 'storm': 0.05},
            'Winter': {'clear': 0.3, 'cloudy': 0.3, 'snow': 0.3, 'blizzard': 0.1}
        }

        chances = weather_chances.get(season, {'clear': 0.5, 'cloudy': 0.3, 'rain': 0.2})
        roll = random.random()
        cumulative = 0
        for weather, chance in chances.items():
            cumulative += chance
            if roll <= cumulative:
                self.world_properties['weather'] = weather
                break

    def _update_npc_locations(self) -> None:
        """Update NPC locations based on their schedules."""
        npcs = self.game.entities.get_by_type('npc')
        hour = self.game.time.current_time.hour

        for npc in npcs:
            schedule = npc.get_component('schedule')
            location_comp = npc.get_component('location')

            if not schedule or not location_comp:
                continue

            # Get current scheduled activity
            entry = schedule.get_current_activity(hour)
            if entry and entry.location_id:
                self.move_entity(npc.id, entry.location_id)

    def generate_city(self, city_name: str) -> None:
        """Generate a complete city."""
        self.city_name = city_name
        self.locations.clear()

        # Use the city generator
        locations, npcs, factions = self.generator.generate(city_name)

        # Add all locations
        for loc in locations:
            self.add_location(loc)

        # NPCs and factions are already registered with the entity manager

    def add_location(self, location: Location) -> None:
        """Add a location to the world."""
        self.locations[location.id] = location

    def get_location(self, location_id: str) -> Optional[Location]:
        """Get a location by ID."""
        return self.locations.get(location_id)

    def get_locations_by_type(self, location_type: str) -> List[Location]:
        """Get all locations of a specific type."""
        return [loc for loc in self.locations.values()
                if loc.location_type == location_type]

    def get_connected_locations(self, location_id: str) -> List[Location]:
        """Get all locations connected to a location."""
        location = self.get_location(location_id)
        if not location:
            return []
        return [self.locations[lid] for lid in location.connected_to
                if lid in self.locations]

    def move_entity(self, entity_id: str, destination_id: str) -> bool:
        """Move an entity to a new location."""
        entity = self.game.entities.get(entity_id)
        if not entity:
            return False

        location_comp = entity.get_component('location')
        if not location_comp:
            return False

        # Remove from old location
        old_loc_id = location_comp.current_location_id
        if old_loc_id and old_loc_id in self.locations:
            self.locations[old_loc_id].remove_entity(entity_id)

        # Add to new location
        if destination_id in self.locations:
            self.locations[destination_id].add_entity(entity_id)
            location_comp.current_location_id = destination_id
            return True

        return False

    def get_entities_at(self, location_id: str) -> List['Entity']:
        """Get all entities at a location."""
        location = self.get_location(location_id)
        if not location:
            return []

        return [self.game.entities.get(eid) for eid in location.entities_here
                if self.game.entities.get(eid)]

    def get_npcs_at(self, location_id: str) -> List['Entity']:
        """Get all NPCs at a location."""
        entities = self.get_entities_at(location_id)
        return [e for e in entities if e.entity_type == 'npc']

    def find_path(self, from_id: str, to_id: str) -> Optional[List[str]]:
        """Find a path between two locations using BFS."""
        if from_id == to_id:
            return [from_id]

        if from_id not in self.locations or to_id not in self.locations:
            return None

        visited = {from_id}
        queue = [(from_id, [from_id])]

        while queue:
            current, path = queue.pop(0)
            location = self.locations[current]

            for neighbor_id in location.connected_to:
                if neighbor_id == to_id:
                    return path + [neighbor_id]

                if neighbor_id not in visited and neighbor_id in self.locations:
                    visited.add(neighbor_id)
                    queue.append((neighbor_id, path + [neighbor_id]))

        return None  # No path found

    def describe_location(self, location_id: str, detailed: bool = False) -> str:
        """Get a description of a location."""
        location = self.get_location(location_id)
        if not location:
            return "You are nowhere."

        lines = [f"**{location.name}**"]

        if location.description:
            lines.append(location.description)
        else:
            lines.append(self._generate_description(location))

        # Add environmental info
        lines.append(f"\nIt is {self.world_properties['time_of_day']}. "
                     f"The weather is {self.world_properties['weather']}.")

        # List connected locations
        connections = self.get_connected_locations(location_id)
        if connections:
            conn_names = [c.name for c in connections]
            lines.append(f"\nYou can go to: {', '.join(conn_names)}")

        # List NPCs present
        npcs = self.get_npcs_at(location_id)
        if npcs:
            npc_names = []
            for npc in npcs:
                identity = npc.get_component('identity')
                if identity:
                    npc_names.append(identity.full_name)
            if npc_names:
                lines.append(f"\nPeople here: {', '.join(npc_names)}")

        if detailed:
            # Add more details for 'look' command
            if location.owner_id:
                owner = self.game.entities.get(location.owner_id)
                if owner:
                    owner_id = owner.get_component('identity')
                    if owner_id:
                        lines.append(f"\nOwned by: {owner_id.full_name}")

        return '\n'.join(lines)

    def _generate_description(self, location: Location) -> str:
        """Generate a basic description for a location."""
        descriptions = {
            'tavern': "A warm and inviting establishment with the smell of ale in the air.",
            'market': "A bustling marketplace with merchants hawking their wares.",
            'temple': "A sacred place of worship, quiet and reverent.",
            'blacksmith': "The heat of the forge fills the air, with the ring of hammer on metal.",
            'inn': "A comfortable place offering rest and respite to travelers.",
            'castle': "An imposing stone structure that dominates the skyline.",
            'guard_post': "A fortified position where the city guard keeps watch.",
            'residential': "A quiet residential area with modest homes.",
            'noble_district': "An affluent area with grand manors and manicured gardens.",
            'slums': "A poor district with cramped, rundown buildings.",
            'guild_hall': "An impressive building where the guild conducts its business.",
            'square': "An open public space where citizens gather.",
        }

        loc_type = location.location_type
        for key, desc in descriptions.items():
            if key in loc_type.lower() or key in location.name.lower():
                return desc

        return "You find yourself in an unremarkable location."

    def update(self) -> List[str]:
        """Called by the main game loop."""
        return []

    def to_dict(self) -> Dict[str, Any]:
        """Serialize world state."""
        return {
            'city_name': self.city_name,
            'locations': {k: v.to_dict() for k, v in self.locations.items()},
            'world_properties': self.world_properties.copy()
        }
