"""
Complete World System.
Integrates the city map, NPCs, navigation, and all world systems together.
"""

from typing import Dict, List, Tuple, Optional, Set, Any
import random

from .city_map import CityMap, Building, Room, Street, District, Coordinate, TerrainType
from .full_city_generator import FullCityGenerator
from .detailed_npc_generator import DetailedNPCGenerator, populate_city_with_npcs
from .navigation import NavigationSystem, NavigationContext
from ..core.event import EventTypes


class CompleteWorld:
    """
    A fully realized game world with:
    - Complete city map with all streets and buildings
    - Every building has interior rooms
    - NPCs with detailed personalities populate the city
    - Navigation system for moving through the world
    """

    def __init__(self, game: 'Game'):
        self.game = game
        self.event_bus = game.event_bus

        # World components
        self.city_map: Optional[CityMap] = None
        self.navigation: Optional[NavigationSystem] = None
        self.city_name: str = ""

        # World state
        self.weather: str = "clear"
        self.time_of_day: str = "morning"

        # Entity tracking by location
        self.entities_by_building: Dict[str, Set[str]] = {}
        self.entities_by_room: Dict[str, Set[str]] = {}
        self.entities_outdoor: Dict[Tuple[int, int], Set[str]] = {}

        # Player context
        self.player_context: Optional[NavigationContext] = None

        # Register event handlers
        self._setup_events()

    def _setup_events(self) -> None:
        """Set up event handlers."""
        self.event_bus.subscribe(EventTypes.HOUR_PASSED, self._on_hour_passed)
        self.event_bus.subscribe(EventTypes.DAY_PASSED, self._on_day_passed)

    def _on_hour_passed(self, event) -> None:
        """Update world on hour change."""
        self._update_time_of_day()
        self._update_npc_locations()

    def _on_day_passed(self, event) -> None:
        """Daily updates."""
        self._update_weather()

    def generate(self, city_name: str, size: str = "large") -> None:
        """
        Generate a complete world.

        Args:
            city_name: Name of the city
            size: "small", "medium", "large", or "huge"
        """
        self.city_name = city_name

        print(f"Generating the city of {city_name}...")

        # Generate city map
        print("  Creating city layout...")
        generator = FullCityGenerator(self.game)
        self.city_map = generator.generate(city_name, size)

        # Create navigation system
        self.navigation = NavigationSystem(self.city_map)

        # Populate with NPCs
        print("  Populating with inhabitants...")
        npcs = self._populate_city()

        # Create factions
        print("  Establishing factions...")
        self._create_factions()

        # Initialize player position at city gate
        self._init_player_position()

        print(f"City generation complete!")
        print(f"  Districts: {len(self.city_map.districts)}")
        print(f"  Streets: {len(self.city_map.streets)}")
        print(f"  Buildings: {len(self.city_map.buildings)}")
        print(f"  NPCs: {len(self.game.entities.get_by_type('npc'))}")

    def _populate_city(self) -> List['Entity']:
        """Populate the city with NPCs."""
        npcs = []
        npc_generator = DetailedNPCGenerator(self.game)

        for building in self.city_map.buildings.values():
            building_npcs = self._get_npcs_for_building(building)

            for occupation, count in building_npcs.items():
                for _ in range(count):
                    # Find a home for this NPC
                    home_building = self._find_home_for_npc(building, occupation)

                    npc = npc_generator.generate_npc(
                        occupation,
                        building,
                        home_building
                    )
                    npcs.append(npc)

                    # Track location
                    self._place_entity_in_building(npc.id, building.id)

        return npcs

    def _get_npcs_for_building(self, building: Building) -> Dict[str, int]:
        """Determine what NPCs should work in a building."""
        building_npcs = {
            'tavern': {'tavernkeeper': 1, 'barmaid': 2, 'cook': 1},
            'dive_bar': {'tavernkeeper': 1, 'barmaid': 1},
            'inn': {'innkeeper': 1, 'barmaid': 2, 'cook': 1, 'servant': 2},
            'general_store': {'shopkeeper': 1},
            'pawnshop': {'shopkeeper': 1},
            'bakery': {'baker': 1, 'apprentice': 1},
            'butcher': {'butcher': 1},
            'greengrocer': {'shopkeeper': 1},
            'fishmonger': {'shopkeeper': 1},
            'blacksmith': {'blacksmith': 1, 'apprentice': 1},
            'carpenter': {'carpenter': 1, 'apprentice': 1},
            'tailor': {'tailor': 1},
            'cobbler': {'cobbler': 1},
            'jeweler': {'jeweler': 1},
            'apothecary': {'apothecary': 1},
            'weaver': {'master_craftsman': 1, 'apprentice': 1},
            'tanner': {'tanner': 1},
            'potter': {'master_craftsman': 1},
            'temple': {'high_priest': 1, 'priest': 2, 'acolyte': 3},
            'monastery': {'monk': 5},
            'castle': {'lord': 1, 'noble': 2, 'knight': 4, 'guard': 8, 'servant': 10},
            'manor': {'noble': 2, 'servant': 4},
            'mansion': {'wealthy_merchant': 1, 'servant': 3},
            'townhouse': {'merchant': 1},
            'cottage': {'laborer': random.randint(1, 3)},
            'hovel': {'beggar': random.randint(1, 2)},
            'barracks': {'guard_captain': 1, 'guard': 10},
            'warehouse': {'merchant': 1, 'laborer': 4},
            'guild_hall': {'master_craftsman': 3, 'scribe': 1},
            'gambling_den': {'fence': 1, 'thief': 2, 'gang_member': 2},
            'thieves_den': {'crime_boss': 1, 'thief': 3, 'fence': 1},
            'pleasure_house': {'innkeeper': 1, 'entertainer': 4},
        }

        return building_npcs.get(building.building_type, {})

    def _find_home_for_npc(self, work_building: Building,
                          occupation: str) -> Optional[Building]:
        """Find an appropriate home for an NPC."""
        # Some NPCs live where they work
        live_at_work = ['innkeeper', 'tavernkeeper', 'monk', 'guard',
                       'servant', 'lord', 'noble', 'barmaid']

        if occupation in live_at_work:
            return work_building

        # Find a residential building in an appropriate district
        district = self.city_map.districts.get(work_building.district_id)
        if not district:
            return work_building

        # Get wealth level for this occupation
        wealth_map = {
            'wealthy_merchant': 80,
            'merchant': 60,
            'shopkeeper': 50,
            'master_craftsman': 55,
            'blacksmith': 45,
            'carpenter': 45,
            'baker': 40,
            'butcher': 40,
            'tailor': 45,
            'laborer': 25,
            'beggar': 10,
            'thief': 30,
        }
        target_wealth = wealth_map.get(occupation, 40)

        # Find appropriate housing
        residential_types = ['cottage', 'townhouse', 'mansion', 'hovel']
        candidates = []

        for building in self.city_map.buildings.values():
            if building.building_type in residential_types:
                bldg_district = self.city_map.districts.get(building.district_id)
                if bldg_district:
                    wealth_diff = abs(bldg_district.wealth_level - target_wealth)
                    if wealth_diff < 30:
                        candidates.append(building)

        if candidates:
            return random.choice(candidates)

        return work_building

    def _place_entity_in_building(self, entity_id: str, building_id: str) -> None:
        """Track an entity's location in a building."""
        if building_id not in self.entities_by_building:
            self.entities_by_building[building_id] = set()
        self.entities_by_building[building_id].add(entity_id)

    def _place_entity_in_room(self, entity_id: str, room_id: str) -> None:
        """Track an entity's location in a room."""
        if room_id not in self.entities_by_room:
            self.entities_by_room[room_id] = set()
        self.entities_by_room[room_id].add(entity_id)

    def _create_factions(self) -> None:
        """Create city factions."""
        from ..components.political import FactionComponent
        from ..components.identity import IdentityComponent

        faction_templates = [
            ('city_guard', 'City Watch', 'Military Order', 70),
            ('merchants_guild', "Merchants' Guild", 'Guild', 65),
            ('craftsmen_guild', "Craftsmen's Brotherhood", 'Guild', 55),
            ('temple', 'Order of the Light', 'Religious Order', 60),
            ('thieves_guild', 'Shadow Syndicate', 'Criminal Organization', 40),
            ('noble_house_ravencrest', 'House Ravencrest', 'Noble House', 75),
            ('noble_house_ironwood', 'House Ironwood', 'Noble House', 70),
        ]

        for faction_id, name, faction_type, influence in faction_templates:
            faction = self.game.entities.create('faction', faction_id)

            faction.add_component('identity', IdentityComponent(
                name=name,
                description=f"A {faction_type.lower()} in {self.city_name}."
            ))

            faction.add_component('faction', FactionComponent(
                faction_type=faction_type,
                influence=influence,
                wealth=random.randint(1000, 10000)
            ))

        # Assign NPCs to factions based on occupation
        self._assign_npcs_to_factions()

    def _assign_npcs_to_factions(self) -> None:
        """Assign NPCs to appropriate factions."""
        from ..components.political import FactionMembershipComponent

        faction_by_occupation = {
            'guard': 'city_guard',
            'guard_captain': 'city_guard',
            'soldier': 'city_guard',
            'merchant': 'merchants_guild',
            'wealthy_merchant': 'merchants_guild',
            'shopkeeper': 'merchants_guild',
            'innkeeper': 'merchants_guild',
            'blacksmith': 'craftsmen_guild',
            'carpenter': 'craftsmen_guild',
            'baker': 'craftsmen_guild',
            'tailor': 'craftsmen_guild',
            'cobbler': 'craftsmen_guild',
            'master_craftsman': 'craftsmen_guild',
            'priest': 'temple',
            'high_priest': 'temple',
            'monk': 'temple',
            'acolyte': 'temple',
            'thief': 'thieves_guild',
            'fence': 'thieves_guild',
            'crime_boss': 'thieves_guild',
            'gang_member': 'thieves_guild',
            'pickpocket': 'thieves_guild',
        }

        for npc in self.game.entities.get_by_type('npc'):
            identity = npc.get_component('identity')
            if not identity:
                continue

            occupation = identity.occupation.lower().replace(' ', '_')
            faction_id = faction_by_occupation.get(occupation)

            # Nobles get assigned to noble houses
            if identity.social_class == 'Noble' and not faction_id:
                faction_id = random.choice(['noble_house_ravencrest', 'noble_house_ironwood'])

            if faction_id:
                membership = npc.get_component('faction_membership')
                if not membership:
                    membership = FactionMembershipComponent()
                    npc.add_component('faction_membership', membership)

                membership.join_faction(faction_id, 'member',
                                       self.game.time.current_time.total_days)

                # Update faction's member list
                faction = self.game.entities.get(faction_id)
                if faction:
                    fc = faction.get_component('faction')
                    if fc:
                        fc.add_member(npc.id)

    def _init_player_position(self) -> None:
        """Initialize player position at city gate."""
        # Find the south gate
        gate_coord = Coordinate(self.city_map.width // 2, self.city_map.height - 2)

        self.player_context = NavigationContext(
            outdoor_coord=gate_coord,
            current_district='residential'  # Just outside
        )

        # Update player entity location
        if self.game.player and self.game.player.entity:
            location = self.game.player.entity.get_component('location')
            if location:
                location.current_location_id = f"outdoor_{gate_coord.x}_{gate_coord.y}"

    def _update_time_of_day(self) -> None:
        """Update time of day based on game time."""
        hour = self.game.time.current_time.hour
        if 5 <= hour < 7:
            self.time_of_day = 'dawn'
        elif 7 <= hour < 12:
            self.time_of_day = 'morning'
        elif 12 <= hour < 17:
            self.time_of_day = 'afternoon'
        elif 17 <= hour < 20:
            self.time_of_day = 'evening'
        else:
            self.time_of_day = 'night'

    def _update_weather(self) -> None:
        """Update weather."""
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
                self.weather = weather
                break

    def _update_npc_locations(self) -> None:
        """Update NPC locations based on schedules."""
        hour = self.game.time.current_time.hour

        for npc in self.game.entities.get_by_type('npc'):
            schedule = npc.get_component('schedule')
            location_comp = npc.get_component('location')

            if not schedule or not location_comp:
                continue

            entry = schedule.get_current_activity(hour)
            if entry and entry.location_id:
                # Move NPC to scheduled location
                location_comp.current_location_id = entry.location_id

    # Public API for game interaction

    def get_current_location_description(self) -> str:
        """Get description of player's current location."""
        if not self.player_context or not self.navigation:
            return "You are nowhere."

        desc = self.navigation.get_location_description(self.player_context)

        # Add time and weather
        desc += f"\n\nIt is {self.time_of_day}. The weather is {self.weather}."

        # Add NPCs present
        npcs_here = self._get_npcs_at_player_location()
        if npcs_here:
            desc += "\n\n**People here:**"
            for npc in npcs_here[:10]:
                identity = npc.get_component('identity')
                if identity:
                    desc += f"\n  • {identity.full_name} ({identity.occupation})"

        return desc

    def _get_npcs_at_player_location(self) -> List['Entity']:
        """Get NPCs at the player's current location."""
        if not self.player_context:
            return []

        npcs = []

        if self.player_context.is_indoors and self.player_context.room_id:
            # Get NPCs in this room
            entity_ids = self.entities_by_room.get(self.player_context.room_id, set())
            for eid in entity_ids:
                entity = self.game.entities.get(eid)
                if entity and entity.entity_type == 'npc':
                    npcs.append(entity)

        elif self.player_context.is_indoors and self.player_context.building_id:
            # Get NPCs in this building
            entity_ids = self.entities_by_building.get(self.player_context.building_id, set())
            for eid in entity_ids:
                entity = self.game.entities.get(eid)
                if entity and entity.entity_type == 'npc':
                    npcs.append(entity)

        return npcs

    def move_player(self, destination: str) -> str:
        """Move the player to a new location."""
        if not self.navigation or not self.player_context:
            return "You can't move right now."

        success, message, new_context = self.navigation.move(
            self.player_context, destination
        )

        if success:
            self.player_context = new_context

            # Update player entity location
            if self.game.player and self.game.player.entity:
                location = self.game.player.entity.get_component('location')
                if location:
                    if new_context.room_id:
                        location.current_location_id = new_context.room_id
                    elif new_context.building_id:
                        location.current_location_id = new_context.building_id
                    elif new_context.outdoor_coord:
                        location.current_location_id = f"outdoor_{new_context.outdoor_coord.x}_{new_context.outdoor_coord.y}"

            # Emit event
            self.event_bus.emit_simple(
                EventTypes.PLAYER_ENTERED_LOCATION,
                source_id=self.game.player.entity.id if self.game.player else None,
                destination=destination
            )

            # Advance time slightly
            self.game.time.advance_minutes(5)

            return message + "\n\n" + self.get_current_location_description()

        return message

    def get_local_map(self, radius: int = 15) -> str:
        """Get ASCII map of the local area."""
        if not self.navigation or not self.player_context:
            return "No map available."

        return self.navigation.render_local_map(self.player_context, radius)

    def get_city_overview(self) -> str:
        """Get an overview of the city."""
        if not self.city_map:
            return "No city data."

        return self.city_map.render_district_overview()

    def find_location(self, query: str) -> str:
        """Find a location by name and get directions."""
        if not self.navigation or not self.player_context:
            return "Unable to search."

        building = self.navigation.find_building_by_name(query)
        if building:
            directions = self.navigation.get_directions_to(self.player_context, building)
            return f"**{building.name}**\n{building.address}\n\n" + '\n'.join(directions)

        # Search by type
        buildings = self.navigation.find_building_by_type(query)
        if buildings:
            result = f"Found {len(buildings)} locations matching '{query}':\n"
            for b in buildings[:5]:
                result += f"\n  • {b.name} - {b.address}"
            return result

        return f"Couldn't find anything matching '{query}'."

    def get_district_info(self, district_id: str = None) -> str:
        """Get information about a district."""
        if not self.city_map:
            return "No city data."

        if not district_id and self.player_context:
            district_id = self.player_context.current_district

        if not district_id:
            return "Unknown district."

        district = self.city_map.districts.get(district_id)
        if not district:
            return f"District '{district_id}' not found."

        lines = [f"**{district.name}**"]
        lines.append(f"Type: {district.district_type}")
        lines.append(f"Wealth Level: {district.wealth_level}/100")
        lines.append(f"Danger Level: {district.danger_level}/100")
        lines.append(f"Buildings: {len(district.buildings)}")
        lines.append(f"Streets: {len(district.streets)}")

        return '\n'.join(lines)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize world state."""
        return {
            'city_name': self.city_name,
            'city_map': self.city_map.to_dict() if self.city_map else None,
            'weather': self.weather,
            'time_of_day': self.time_of_day,
            'player_context': self.player_context.to_dict() if self.player_context else None
        }

    def update(self) -> List[str]:
        """Called by the main game loop."""
        return []
