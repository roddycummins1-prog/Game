"""
Procedural city generation.
Creates a fully populated medieval city with locations, NPCs, and factions.
"""

from typing import Dict, Any, List, Tuple, Optional
from dataclasses import dataclass
import random

from .world import Location
from .npc_generator import NPCGenerator
from ..core.entity import Entity


class CityGenerator:
    """
    Generates a complete medieval city with:
    - Districts and locations
    - NPCs with jobs, homes, and relationships
    - Factions and power structures
    - Initial economic state
    """

    def __init__(self, game: 'Game'):
        self.game = game
        self.npc_generator = NPCGenerator(game)

        # City templates
        self.district_templates = [
            {
                'id': 'noble_quarter',
                'name': 'Noble Quarter',
                'type': 'noble_district',
                'locations': ['castle', 'manor', 'manor', 'gardens', 'noble_estate']
            },
            {
                'id': 'market_district',
                'name': 'Market District',
                'type': 'market',
                'locations': ['market_square', 'general_store', 'bakery', 'butcher', 'tailor']
            },
            {
                'id': 'craft_district',
                'name': 'Artisan Quarter',
                'type': 'craft',
                'locations': ['blacksmith', 'carpentry', 'tannery', 'pottery', 'jeweler']
            },
            {
                'id': 'temple_district',
                'name': 'Temple District',
                'type': 'religious',
                'locations': ['grand_temple', 'chapel', 'monastery', 'graveyard']
            },
            {
                'id': 'commons',
                'name': 'The Commons',
                'type': 'residential',
                'locations': ['tavern', 'inn', 'well_square', 'housing', 'housing', 'housing']
            },
            {
                'id': 'docks',
                'name': 'Dockside',
                'type': 'docks',
                'locations': ['warehouse', 'fishmonger', 'sailors_rest', 'shipyard']
            },
            {
                'id': 'slums',
                'name': 'The Warrens',
                'type': 'slums',
                'locations': ['rundown_tavern', 'gambling_den', 'thieves_den', 'poorhouse']
            },
        ]

        self.location_templates = {
            # Noble Quarter
            'castle': {'name': 'Castle {city}', 'type': 'castle', 'npcs': ['lord', 'lady', 'steward', 'guard', 'guard', 'servant', 'servant']},
            'manor': {'name': '{surname} Manor', 'type': 'manor', 'npcs': ['noble', 'noble_spouse', 'servant']},
            'noble_estate': {'name': 'Grand Estate', 'type': 'estate', 'npcs': ['noble', 'guard']},
            'gardens': {'name': 'Royal Gardens', 'type': 'outdoor', 'npcs': ['gardener']},

            # Market District
            'market_square': {'name': 'Market Square', 'type': 'square', 'npcs': ['merchant', 'merchant', 'guard'], 'outdoor': True},
            'general_store': {'name': 'General Goods', 'type': 'shop', 'npcs': ['shopkeeper']},
            'bakery': {'name': 'The Warm Loaf', 'type': 'shop', 'npcs': ['baker']},
            'butcher': {'name': 'Cleaver & Block', 'type': 'shop', 'npcs': ['butcher']},
            'tailor': {'name': 'Fine Threads', 'type': 'shop', 'npcs': ['tailor']},

            # Artisan Quarter
            'blacksmith': {'name': 'The Iron Forge', 'type': 'workshop', 'npcs': ['blacksmith', 'apprentice']},
            'carpentry': {'name': 'Woodworker\'s Shop', 'type': 'workshop', 'npcs': ['carpenter']},
            'tannery': {'name': 'The Tannery', 'type': 'workshop', 'npcs': ['tanner']},
            'pottery': {'name': 'Clay & Kiln', 'type': 'workshop', 'npcs': ['potter']},
            'jeweler': {'name': 'Gems & Gold', 'type': 'shop', 'npcs': ['jeweler']},

            # Temple District
            'grand_temple': {'name': 'Temple of the Light', 'type': 'temple', 'npcs': ['high_priest', 'priest', 'acolyte', 'acolyte']},
            'chapel': {'name': 'Chapel of Mercy', 'type': 'chapel', 'npcs': ['priest']},
            'monastery': {'name': 'The Monastery', 'type': 'monastery', 'npcs': ['monk', 'monk', 'monk']},
            'graveyard': {'name': 'City Cemetery', 'type': 'outdoor', 'npcs': ['gravedigger'], 'outdoor': True},

            # Commons
            'tavern': {'name': 'The Rusty Tankard', 'type': 'tavern', 'npcs': ['innkeeper', 'barmaid', 'regular']},
            'inn': {'name': 'The Weary Traveler', 'type': 'inn', 'npcs': ['innkeeper']},
            'well_square': {'name': 'Well Square', 'type': 'square', 'npcs': [], 'outdoor': True},
            'housing': {'name': 'Commoner\'s Home', 'type': 'house', 'npcs': ['commoner', 'commoner']},

            # Docks
            'warehouse': {'name': 'Harbor Warehouse', 'type': 'warehouse', 'npcs': ['dockworker', 'dockworker']},
            'fishmonger': {'name': 'Fresh Catch', 'type': 'shop', 'npcs': ['fishmonger']},
            'sailors_rest': {'name': 'The Salty Dog', 'type': 'tavern', 'npcs': ['innkeeper', 'sailor', 'sailor']},
            'shipyard': {'name': 'City Shipyard', 'type': 'workshop', 'npcs': ['shipwright']},

            # Slums
            'rundown_tavern': {'name': 'The Rat\'s Nest', 'type': 'tavern', 'npcs': ['shady_innkeeper', 'beggar']},
            'gambling_den': {'name': 'Fortune\'s Folly', 'type': 'den', 'npcs': ['gambler', 'thug']},
            'thieves_den': {'name': 'Hidden Cellar', 'type': 'hideout', 'npcs': ['thief', 'thief', 'fence']},
            'poorhouse': {'name': 'Beggar\'s Rest', 'type': 'shelter', 'npcs': ['beggar', 'beggar', 'beggar']},
        }

        # Faction templates
        self.faction_templates = [
            {'id': 'city_guard', 'name': 'City Watch', 'type': 'Military Order', 'alignment': 'lawful'},
            {'id': 'merchants_guild', 'name': 'Merchants\' Guild', 'type': 'Guild', 'alignment': 'neutral'},
            {'id': 'craftsmen_guild', 'name': 'Craftsmen\'s Brotherhood', 'type': 'Guild', 'alignment': 'neutral'},
            {'id': 'temple', 'name': 'Order of the Light', 'type': 'Religious Order', 'alignment': 'lawful'},
            {'id': 'thieves_guild', 'name': 'Shadow Syndicate', 'type': 'Criminal Organization', 'alignment': 'chaotic'},
            {'id': 'noble_house_1', 'name': 'House Ravencrest', 'type': 'Noble House', 'alignment': 'lawful'},
            {'id': 'noble_house_2', 'name': 'House Ironwood', 'type': 'Noble House', 'alignment': 'neutral'},
        ]

        self.noble_surnames = [
            'Ravencrest', 'Ironwood', 'Goldmane', 'Stormwind', 'Blackwater',
            'Thornhill', 'Silvermark', 'Duskhollow', 'Brightblade', 'Ashford'
        ]

    def generate(self, city_name: str) -> Tuple[List[Location], List[Entity], List[Entity]]:
        """
        Generate a complete city.
        Returns: (locations, npcs, factions)
        """
        locations = []
        all_npcs = []
        factions = []

        # Create factions first
        factions = self._generate_factions()

        # Generate city gate (entry point)
        city_gate = Location(
            id='city_gate',
            name=f'Gates of {city_name}',
            location_type='gate',
            description=f'The main gates of {city_name}, guarded by the city watch.',
            is_indoor=False,
            is_public=True
        )
        locations.append(city_gate)

        # Generate each district
        previous_district_main = 'city_gate'
        for district_template in self.district_templates:
            district_locations, district_npcs = self._generate_district(
                district_template, city_name, previous_district_main
            )
            locations.extend(district_locations)
            all_npcs.extend(district_npcs)

            # Connect to previous area
            if district_locations:
                main_loc = district_locations[0]
                locations[0].connected_to.append(main_loc.id)  # Connect gate
                main_loc.connected_to.append('city_gate')
                previous_district_main = main_loc.id

        # Assign NPCs to factions
        self._assign_npcs_to_factions(all_npcs, factions)

        # Create relationships between NPCs
        self._generate_relationships(all_npcs)

        # Assign political offices
        self._assign_political_offices(all_npcs, factions)

        return locations, all_npcs, factions

    def _generate_district(self, template: Dict, city_name: str,
                          connect_to: str) -> Tuple[List[Location], List[Entity]]:
        """Generate a single district."""
        locations = []
        npcs = []

        district_id = template['id']
        district_name = template['name']

        # Create main district location
        main_location = Location(
            id=district_id,
            name=district_name,
            location_type=template['type'],
            description=f'The {district_name} of {city_name}.',
            is_indoor=False,
            is_public=True
        )
        main_location.connected_to.append(connect_to)
        locations.append(main_location)

        # Generate each location in the district
        location_counter = {}
        for loc_type in template['locations']:
            if loc_type not in location_counter:
                location_counter[loc_type] = 0
            location_counter[loc_type] += 1

            loc_template = self.location_templates.get(loc_type, {})
            loc_id = f"{district_id}_{loc_type}_{location_counter[loc_type]}"

            # Generate name
            name = loc_template.get('name', loc_type.replace('_', ' ').title())
            if '{city}' in name:
                name = name.format(city=city_name)
            if '{surname}' in name:
                name = name.format(surname=random.choice(self.noble_surnames))

            location = Location(
                id=loc_id,
                name=name,
                location_type=loc_template.get('type', 'building'),
                parent_id=district_id,
                is_indoor=not loc_template.get('outdoor', False),
                is_public=True
            )

            # Connect to district
            location.connected_to.append(district_id)
            main_location.connected_to.append(loc_id)

            locations.append(location)

            # Generate NPCs for this location
            for npc_type in loc_template.get('npcs', []):
                npc = self.npc_generator.generate(npc_type, loc_id)
                npcs.append(npc)
                location.add_entity(npc.id)

        # Connect nearby locations within district
        for i, loc in enumerate(locations[1:], 1):
            if i < len(locations) - 1:
                # Connect to next location
                next_loc = locations[i + 1]
                loc.connected_to.append(next_loc.id)
                next_loc.connected_to.append(loc.id)

        return locations, npcs

    def _generate_factions(self) -> List[Entity]:
        """Generate all city factions."""
        factions = []

        for template in self.faction_templates:
            faction = self.game.entities.create('faction', template['id'])

            from ..components.political import FactionComponent
            from ..components.identity import IdentityComponent

            faction.add_component('identity', IdentityComponent(
                name=template['name'],
                description=f"A {template['type'].lower()} in the city."
            ))

            faction.add_component('faction', FactionComponent(
                faction_type=template['type'],
                influence=random.randint(30, 70),
                wealth=random.randint(1000, 10000)
            ))

            factions.append(faction)

        # Set up faction relationships
        # Noble houses are rivals
        nobles = [f for f in factions if 'noble' in f.id]
        for i, noble in enumerate(nobles):
            for j, other in enumerate(nobles):
                if i != j:
                    fc = noble.get_component('faction')
                    fc.enemies.append(other.id)

        # Thieves guild opposes city guard
        for faction in factions:
            fc = faction.get_component('faction')
            if faction.id == 'thieves_guild':
                fc.enemies.append('city_guard')
            elif faction.id == 'city_guard':
                fc.enemies.append('thieves_guild')

        return factions

    def _assign_npcs_to_factions(self, npcs: List[Entity], factions: List[Entity]) -> None:
        """Assign NPCs to appropriate factions."""
        faction_map = {f.id: f for f in factions}

        for npc in npcs:
            identity = npc.get_component('identity')
            if not identity:
                continue

            occupation = identity.occupation.lower()
            social_class = identity.social_class

            # Determine appropriate faction
            faction_id = None
            if 'guard' in occupation or 'captain' in occupation:
                faction_id = 'city_guard'
            elif occupation in ['merchant', 'shopkeeper', 'innkeeper']:
                faction_id = 'merchants_guild'
            elif occupation in ['blacksmith', 'carpenter', 'tanner', 'potter', 'tailor']:
                faction_id = 'craftsmen_guild'
            elif occupation in ['priest', 'acolyte', 'monk', 'high_priest']:
                faction_id = 'temple'
            elif occupation in ['thief', 'fence', 'gambler']:
                faction_id = 'thieves_guild'
            elif social_class == 'Noble':
                # Assign to a noble house
                noble_factions = [f.id for f in factions if 'noble' in f.id]
                if noble_factions:
                    faction_id = random.choice(noble_factions)

            if faction_id and faction_id in faction_map:
                from ..components.political import FactionMembershipComponent
                membership = npc.get_component('faction_membership')
                if not membership:
                    membership = FactionMembershipComponent()
                    npc.add_component('faction_membership', membership)

                membership.join_faction(faction_id, 'member',
                                       self.game.time.current_time.total_days)

                # Add to faction's member list
                fc = faction_map[faction_id].get_component('faction')
                fc.add_member(npc.id)

    def _generate_relationships(self, npcs: List[Entity]) -> None:
        """Generate relationships between NPCs."""
        from ..components.social import RelationshipComponent, Relationship

        # Group NPCs by location
        location_groups: Dict[str, List[Entity]] = {}
        for npc in npcs:
            loc = npc.get_component('location')
            if loc and loc.work_location_id:
                if loc.work_location_id not in location_groups:
                    location_groups[loc.work_location_id] = []
                location_groups[loc.work_location_id].append(npc)

        # Create relationships for NPCs at same location
        for loc_id, group in location_groups.items():
            for i, npc1 in enumerate(group):
                for npc2 in group[i + 1:]:
                    rel1 = npc1.get_component('relationship')
                    rel2 = npc2.get_component('relationship')

                    if rel1 and rel2:
                        # Coworkers have positive relationships
                        rel1.get_relationship(npc2.id).modify(
                            trust=20, affection=10, respect=15
                        )
                        rel1.get_relationship(npc2.id).relation_type = 'acquaintance'

                        rel2.get_relationship(npc1.id).modify(
                            trust=20, affection=10, respect=15
                        )
                        rel2.get_relationship(npc1.id).relation_type = 'acquaintance'

        # Create some random friendships
        for _ in range(len(npcs) // 5):
            if len(npcs) >= 2:
                npc1, npc2 = random.sample(npcs, 2)
                rel1 = npc1.get_component('relationship')
                rel2 = npc2.get_component('relationship')

                if rel1 and rel2:
                    rel1.get_relationship(npc2.id).modify(
                        trust=40, affection=40, respect=30
                    )
                    rel1.get_relationship(npc2.id).relation_type = 'friend'

                    rel2.get_relationship(npc1.id).modify(
                        trust=40, affection=40, respect=30
                    )
                    rel2.get_relationship(npc1.id).relation_type = 'friend'

        # Create some rivalries
        for _ in range(len(npcs) // 10):
            if len(npcs) >= 2:
                npc1, npc2 = random.sample(npcs, 2)
                rel1 = npc1.get_component('relationship')
                rel2 = npc2.get_component('relationship')

                if rel1 and rel2:
                    rel1.get_relationship(npc2.id).modify(
                        trust=-30, affection=-20, respect=-10
                    )
                    rel1.get_relationship(npc2.id).relation_type = 'rival'

                    rel2.get_relationship(npc1.id).modify(
                        trust=-30, affection=-20, respect=-10
                    )
                    rel2.get_relationship(npc1.id).relation_type = 'rival'

    def _assign_political_offices(self, npcs: List[Entity], factions: List[Entity]) -> None:
        """Assign NPCs to political offices."""
        if not self.game.politics:
            return

        # Find the lord
        for npc in npcs:
            identity = npc.get_component('identity')
            if identity and identity.occupation == 'Lord':
                self.game.politics._appoint_to_office(npc.id, 'lord')
                break

        # Find the high priest
        for npc in npcs:
            identity = npc.get_component('identity')
            if identity and identity.occupation == 'High Priest':
                self.game.politics._appoint_to_office(npc.id, 'high_priest')
                break

        # Find guard captain
        for npc in npcs:
            identity = npc.get_component('identity')
            if identity and 'Captain' in identity.occupation:
                self.game.politics._appoint_to_office(npc.id, 'captain')
                break
