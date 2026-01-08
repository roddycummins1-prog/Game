"""
Full City Generator.
Creates a completely realized city with every street, building, and room.
"""

from typing import Dict, List, Tuple, Optional, Set, Any
from dataclasses import dataclass, field
import random
import math

from .city_map import (
    CityMap, District, Street, Building, Room, Coordinate,
    TerrainType, DistrictType
)


class FullCityGenerator:
    """
    Generates a complete, fully-realized city with:
    - Street grid with named streets
    - Every building placed and named
    - Full interiors with rooms
    - Appropriate NPCs for each location
    """

    def __init__(self, game: 'Game'):
        self.game = game
        self.city_map: Optional[CityMap] = None

        # Street names
        self.street_prefixes = [
            "High", "Low", "Old", "New", "King's", "Queen's", "Duke's",
            "Lord's", "Crown", "Silver", "Gold", "Iron", "Copper", "Stone",
            "River", "Bridge", "Gate", "Tower", "Castle", "Temple", "Church",
            "Mill", "Forge", "Market", "Harbor", "Sailor's", "Merchant's",
            "Baker's", "Smith's", "Weaver's", "Potter's", "Tanner's"
        ]

        self.street_suffixes = [
            "Street", "Road", "Lane", "Way", "Alley", "Avenue", "Row",
            "Walk", "Path", "Court", "Close", "Gate", "Passage", "Steps"
        ]

        # Building name templates
        self.tavern_names = [
            "The {adj} {animal}", "The {animal} & {animal2}", "The {adj} {object}",
            "{name}'s Rest", "The {animal}'s Den", "The Old {object}",
            "The {color} {animal}", "The Dancing {animal}", "The Laughing {animal}",
            "The Prancing {animal}", "The Sleeping {animal}", "The Golden {object}"
        ]

        self.tavern_adjectives = [
            "Rusty", "Golden", "Silver", "Drunken", "Merry", "Jolly", "Weary",
            "Happy", "Wandering", "Lost", "Lucky", "Crooked", "Broken", "Noble"
        ]

        self.tavern_animals = [
            "Dragon", "Griffin", "Lion", "Bear", "Stag", "Boar", "Fox",
            "Wolf", "Raven", "Crow", "Swan", "Horse", "Hound", "Cat", "Owl"
        ]

        self.tavern_objects = [
            "Tankard", "Barrel", "Crown", "Shield", "Sword", "Anchor", "Wheel",
            "Lantern", "Bell", "Hammer", "Anvil", "Helm", "Boot", "Key"
        ]

        self.colors = ["Red", "Blue", "Green", "Black", "White", "Grey", "Brown"]

        self.shop_names = {
            'bakery': ["{name}'s Bakery", "The Warm Loaf", "Daily Bread", "Golden Crust"],
            'butcher': ["{name}'s Meats", "The Cleaver", "Prime Cuts", "The Butcher's Block"],
            'blacksmith': ["{name}'s Forge", "The Iron Anvil", "Hammer & Steel", "The Smithy"],
            'tailor': ["{name}'s Tailoring", "Fine Threads", "The Needle & Thread", "Elegant Attire"],
            'cobbler': ["{name}'s Shoes", "The Cobbler's Last", "Sturdy Soles", "Fine Footwear"],
            'apothecary': ["{name}'s Remedies", "The Mortar & Pestle", "Healing Herbs", "The Apothecary"],
            'jeweler': ["{name}'s Jewels", "Gems & Gold", "The Gilded Ring", "Precious Things"],
            'general': ["{name}'s Goods", "The Trading Post", "General Merchandise", "Sundries & More"],
            'armorer': ["{name}'s Armory", "Steel & Scale", "The Armorer's Art", "Battle Ready"],
            'weaponsmith': ["{name}'s Blades", "Sharp Steel", "The Weapon Master", "Edge & Point"],
            'carpenter': ["{name}'s Woodworks", "The Carpenter's Shop", "Fine Furniture", "Oak & Pine"],
            'mason': ["{name}'s Stonework", "The Mason's Yard", "Solid Stone", "The Quarryman"],
            'chandler': ["{name}'s Candles", "Light & Wax", "The Chandlery", "Bright Flames"],
            'tanner': ["{name}'s Leather", "The Tannery", "Hide & Seek", "Fine Leather"],
            'potter': ["{name}'s Pottery", "Clay & Kiln", "The Potter's Wheel", "Ceramic Arts"],
            'brewer': ["{name}'s Brewery", "The Brewhouse", "Barley & Hops", "Fine Ales"],
            'herbalist': ["{name}'s Herbs", "The Green Thumb", "Nature's Bounty", "Herb & Root"],
            'bookshop': ["{name}'s Books", "The Dusty Tome", "Scrolls & Quills", "The Scriptorium"],
            'stables': ["{name}'s Stables", "The Horse Master", "Saddle & Bridle", "Fine Steeds"],
        }

        # Common first names for shop owners
        self.owner_names = [
            "Aldric", "Bram", "Cedric", "Dunstan", "Edmund", "Fulke", "Godwin",
            "Harold", "Ivo", "Jasper", "Kenric", "Lambert", "Magnus", "Nigel",
            "Oswald", "Piers", "Quentin", "Roderick", "Simon", "Tobias",
            "Agnes", "Beatrix", "Clara", "Dorothy", "Edith", "Flora", "Greta",
            "Hilda", "Ida", "Joan", "Katherine", "Lucia", "Margaret", "Nora"
        ]

        # Room templates by building type
        self.room_templates = {
            'tavern': {
                0: [  # Ground floor
                    ('common_room', 'Common Room', "A warm room with a crackling fire, filled with tables and benches."),
                    ('kitchen', 'Kitchen', "A busy kitchen with pots bubbling and meat roasting."),
                    ('pantry', 'Pantry', "Shelves lined with provisions and barrels of ale."),
                ],
                1: [  # Upper floor
                    ('bedroom', 'Guest Room', "A simple room with a bed and washbasin."),
                    ('bedroom', 'Guest Room', "A modest chamber for travelers."),
                    ('bedroom', 'Guest Room', "A small but clean sleeping room."),
                ],
                -1: [  # Cellar
                    ('cellar', 'Wine Cellar', "Cool stone walls lined with casks and bottles."),
                ]
            },
            'inn': {
                0: [
                    ('lobby', 'Lobby', "A welcoming entrance hall with a front desk."),
                    ('common_room', 'Dining Hall', "Tables set for meals, with a warm hearth."),
                    ('kitchen', 'Kitchen', "Where meals are prepared for guests."),
                ],
                1: [
                    ('bedroom', 'Room 1', "A comfortable guest room."),
                    ('bedroom', 'Room 2', "A well-appointed chamber."),
                    ('bedroom', 'Room 3', "A cozy room for travelers."),
                    ('bedroom', 'Room 4', "A private sleeping chamber."),
                ],
                2: [
                    ('bedroom', 'Suite', "A luxurious suite with fine furnishings."),
                    ('bedroom', 'Room 5', "An upper floor room with a view."),
                ]
            },
            'shop': {
                0: [
                    ('shop_floor', 'Shop Floor', "The main retail area with goods on display."),
                    ('storeroom', 'Storeroom', "Where extra stock is kept."),
                ],
                1: [
                    ('bedroom', 'Owner\'s Quarters', "Living quarters above the shop."),
                    ('sitting_room', 'Sitting Room', "A small living area."),
                ]
            },
            'workshop': {
                0: [
                    ('workshop', 'Workshop', "The main work area with tools and materials."),
                    ('storeroom', 'Material Storage', "Raw materials and supplies."),
                    ('shop_floor', 'Showroom', "Where finished goods are displayed."),
                ],
                1: [
                    ('bedroom', 'Master\'s Quarters', "Living quarters for the craftsman."),
                    ('bedroom', 'Apprentice Room', "Simple quarters for apprentices."),
                ]
            },
            'temple': {
                0: [
                    ('nave', 'Nave', "The main hall of worship, filled with pews and an altar."),
                    ('vestry', 'Vestry', "Where clergy prepare for services."),
                    ('chapel', 'Side Chapel', "A smaller area for private prayer."),
                ],
                1: [
                    ('library', 'Temple Library', "Scrolls and holy texts line the walls."),
                    ('office', 'High Priest\'s Office', "Administrative chambers."),
                ],
                -1: [
                    ('crypt', 'Crypt', "A solemn chamber where the faithful are interred."),
                ]
            },
            'house_small': {
                0: [
                    ('common_room', 'Main Room', "A simple living space with a hearth."),
                    ('kitchen', 'Kitchen', "A small cooking area."),
                ],
                1: [
                    ('bedroom', 'Bedroom', "A modest sleeping chamber."),
                ]
            },
            'house_medium': {
                0: [
                    ('entrance', 'Entrance Hall', "A small foyer."),
                    ('common_room', 'Parlor', "A comfortable sitting room."),
                    ('dining_room', 'Dining Room', "Where meals are taken."),
                    ('kitchen', 'Kitchen', "A well-equipped kitchen."),
                ],
                1: [
                    ('bedroom', 'Master Bedroom', "The main sleeping chamber."),
                    ('bedroom', 'Second Bedroom', "A guest or children's room."),
                    ('study', 'Study', "A small room for reading and writing."),
                ]
            },
            'house_large': {
                0: [
                    ('entrance', 'Grand Foyer', "An impressive entrance hall."),
                    ('common_room', 'Drawing Room', "An elegant sitting room."),
                    ('dining_room', 'Dining Hall', "A formal dining room."),
                    ('kitchen', 'Kitchen', "A large kitchen with a cook's station."),
                    ('pantry', 'Pantry', "Food storage and preparation."),
                ],
                1: [
                    ('bedroom', 'Master Suite', "Luxurious private chambers."),
                    ('bedroom', 'Guest Room', "Finely appointed guest quarters."),
                    ('bedroom', 'Children\'s Room', "Quarters for children."),
                    ('study', 'Library', "Books line the walls."),
                ],
                2: [
                    ('bedroom', 'Servant Quarters', "Simple rooms for household staff."),
                    ('storage', 'Attic Storage', "Trunks and old furniture."),
                ],
                -1: [
                    ('cellar', 'Wine Cellar', "Bottles and casks of fine vintage."),
                    ('storage', 'Root Cellar', "Cold storage for provisions."),
                ]
            },
            'manor': {
                0: [
                    ('entrance', 'Grand Hall', "A magnificent entrance with family portraits."),
                    ('common_room', 'Great Hall', "A vast hall for gatherings and feasts."),
                    ('dining_room', 'Banquet Hall', "A formal dining space for grand occasions."),
                    ('study', 'Lord\'s Study', "Private office and library."),
                    ('kitchen', 'Manor Kitchen', "A bustling kitchen with many servants."),
                    ('pantry', 'Larder', "Stocked with provisions."),
                ],
                1: [
                    ('bedroom', 'Lord\'s Chambers', "Opulent private quarters."),
                    ('bedroom', 'Lady\'s Chambers', "Elegant rooms with fine furnishings."),
                    ('bedroom', 'Guest Suite', "Quarters for important visitors."),
                    ('bedroom', 'Heir\'s Room', "Chambers for the family heir."),
                    ('sitting_room', 'Solar', "A bright sitting room."),
                ],
                2: [
                    ('bedroom', 'Servant Quarters', "Simple but adequate rooms."),
                    ('storage', 'Storage', "Household goods and supplies."),
                ],
                -1: [
                    ('cellar', 'Wine Vault', "Rare and valuable vintages."),
                    ('dungeon', 'Dungeon', "Cells for prisoners."),
                    ('storage', 'Vault', "Secure storage for valuables."),
                ]
            },
            'castle': {
                0: [
                    ('entrance', 'Gatehouse', "The fortified entrance to the castle."),
                    ('courtyard', 'Inner Courtyard', "An open area within the walls."),
                    ('common_room', 'Great Hall', "A massive hall for court and feasts."),
                    ('kitchen', 'Castle Kitchen', "Enormous kitchens to feed the household."),
                    ('armory', 'Armory', "Weapons and armor for the garrison."),
                    ('barracks', 'Guard Barracks', "Quarters for the castle guard."),
                ],
                1: [
                    ('throne_room', 'Throne Room', "Where the lord holds court."),
                    ('study', 'Council Chamber', "For private meetings and planning."),
                    ('bedroom', 'Royal Chambers', "The lord's private quarters."),
                    ('sitting_room', 'Solar', "Private family quarters."),
                ],
                2: [
                    ('tower', 'Tower Room', "A high room with commanding views."),
                    ('library', 'Castle Library', "Ancient tomes and records."),
                ],
                -1: [
                    ('dungeon', 'Dungeon', "Dark cells for prisoners."),
                    ('storage', 'Treasury', "The castle's wealth, under guard."),
                    ('cellar', 'Deep Cellar', "Long-term storage."),
                ]
            },
            'barracks': {
                0: [
                    ('common_room', 'Common Room', "Where guards gather off duty."),
                    ('armory', 'Armory', "Weapons and equipment storage."),
                    ('training', 'Training Yard', "Where guards practice."),
                ],
                1: [
                    ('bedroom', 'Bunk Room', "Rows of beds for guards."),
                    ('bedroom', 'Bunk Room', "More sleeping quarters."),
                    ('office', 'Captain\'s Office', "The captain's quarters."),
                ]
            },
            'guild_hall': {
                0: [
                    ('entrance', 'Entry Hall', "A grand entrance befitting the guild."),
                    ('common_room', 'Meeting Hall', "Where guild business is conducted."),
                    ('office', 'Guild Office', "Administrative chambers."),
                ],
                1: [
                    ('library', 'Guild Archives', "Records and trade secrets."),
                    ('office', 'Guildmaster\'s Office', "Private quarters of the leader."),
                    ('sitting_room', 'Members\' Lounge', "A comfortable gathering space."),
                ]
            },
            'warehouse': {
                0: [
                    ('storage', 'Main Floor', "Crates, barrels, and goods stacked high."),
                    ('office', 'Clerk\'s Office', "Where records are kept."),
                ],
                1: [
                    ('storage', 'Upper Storage', "More goods and merchandise."),
                ],
                -1: [
                    ('storage', 'Basement Storage', "Cool storage for perishables."),
                ]
            },
        }

    def generate(self, city_name: str, size: str = "large") -> CityMap:
        """
        Generate a complete city.

        Args:
            city_name: Name of the city
            size: "small" (50x40), "medium" (75x60), "large" (100x80), "huge" (150x120)
        """
        sizes = {
            "small": (50, 40),
            "medium": (75, 60),
            "large": (100, 80),
            "huge": (150, 120)
        }
        width, height = sizes.get(size, sizes["large"])

        self.city_map = CityMap(width, height)
        self.city_map.city_name = city_name

        # Generate city layout
        self._generate_walls()
        self._generate_districts()
        self._generate_main_streets()
        self._generate_district_streets()
        self._generate_buildings()
        self._generate_special_locations()

        return self.city_map

    def _generate_walls(self) -> None:
        """Generate city walls around the perimeter."""
        cm = self.city_map

        # Simple rectangular walls with some gates
        for x in range(cm.width):
            cm.set_terrain(x, 0, TerrainType.WALL)
            cm.set_terrain(x, cm.height - 1, TerrainType.WALL)

        for y in range(cm.height):
            cm.set_terrain(0, y, TerrainType.WALL)
            cm.set_terrain(cm.width - 1, y, TerrainType.WALL)

        # Gates
        gate_positions = [
            (cm.width // 2, 0, "North Gate"),
            (cm.width // 2, cm.height - 1, "South Gate"),
            (0, cm.height // 2, "West Gate"),
            (cm.width - 1, cm.height // 2, "East Gate"),
        ]

        for x, y, name in gate_positions:
            cm.set_terrain(x, y, TerrainType.GATE)
            cm.set_terrain(x - 1 if x > 0 else x + 1, y, TerrainType.GATE)
            cm.set_terrain(x + 1 if x < cm.width - 1 else x - 1, y, TerrainType.GATE)

    def _generate_districts(self) -> None:
        """Generate city districts."""
        cm = self.city_map
        margin = 3  # Inside the walls

        # Calculate district layout based on city size
        # Simple grid of districts
        districts_config = [
            # (id, name, type, position (grid), wealth, danger)
            ("castle", "Castle District", DistrictType.CASTLE, (0, 0), 90, 5),
            ("noble", "Noble Quarter", DistrictType.NOBLE, (1, 0), 85, 10),
            ("temple", "Temple District", DistrictType.TEMPLE, (2, 0), 70, 5),
            ("market", "Market Square", DistrictType.MARKET, (0, 1), 60, 15),
            ("artisan", "Artisan Quarter", DistrictType.ARTISAN, (1, 1), 50, 20),
            ("guild", "Guild Row", DistrictType.WAREHOUSE, (2, 1), 55, 15),
            ("residential", "The Commons", DistrictType.RESIDENTIAL, (0, 2), 40, 25),
            ("docks", "Dockside", DistrictType.DOCKS, (1, 2), 35, 35),
            ("slums", "The Warrens", DistrictType.SLUMS, (2, 2), 15, 60),
        ]

        grid_cols = 3
        grid_rows = 3
        cell_width = (cm.width - 2 * margin) // grid_cols
        cell_height = (cm.height - 2 * margin) // grid_rows

        for d_id, name, d_type, (col, row), wealth, danger in districts_config:
            x1 = margin + col * cell_width
            y1 = margin + row * cell_height
            x2 = x1 + cell_width - 1
            y2 = y1 + cell_height - 1

            district = District(
                id=d_id,
                name=name,
                district_type=d_type.value,
                bounds=(Coordinate(x1, y1), Coordinate(x2, y2)),
                wealth_level=wealth,
                danger_level=danger
            )
            cm.districts[d_id] = district

    def _generate_main_streets(self) -> None:
        """Generate the main thoroughfares of the city."""
        cm = self.city_map

        # Main north-south road
        main_ns = Street(
            id=cm.new_street_id(),
            name="King's Way",
            is_main=True
        )
        center_x = cm.width // 2
        for y in range(1, cm.height - 1):
            coord = Coordinate(center_x, y)
            main_ns.coordinates.append(coord)
            cm.set_terrain(center_x, y, TerrainType.ROAD_V)
        cm.streets[main_ns.id] = main_ns

        # Main east-west road
        main_ew = Street(
            id=cm.new_street_id(),
            name="High Street",
            is_main=True
        )
        center_y = cm.height // 2
        for x in range(1, cm.width - 1):
            coord = Coordinate(x, center_y)
            main_ew.coordinates.append(coord)
            if cm.get_terrain(x, center_y) == TerrainType.ROAD_V:
                cm.set_terrain(x, center_y, TerrainType.CROSSROAD)
            else:
                cm.set_terrain(x, center_y, TerrainType.ROAD)
        cm.streets[main_ew.id] = main_ew

    def _generate_district_streets(self) -> None:
        """Generate streets within each district."""
        cm = self.city_map

        for district in cm.districts.values():
            # Generate a grid of streets within the district
            self._generate_street_grid(district)

    def _generate_street_grid(self, district: District) -> None:
        """Generate a street grid within a district."""
        cm = self.city_map

        # Calculate street spacing based on district size
        d_width = district.width
        d_height = district.height

        # Streets every 8-12 tiles
        h_spacing = random.randint(8, 12)
        v_spacing = random.randint(8, 12)

        # Horizontal streets
        y = district.bounds[0].y + v_spacing
        while y < district.bounds[1].y - 2:
            street = Street(
                id=cm.new_street_id(),
                name=self._generate_street_name(),
                district_id=district.id
            )

            for x in range(district.bounds[0].x + 1, district.bounds[1].x):
                coord = Coordinate(x, y)
                current_terrain = cm.get_terrain(x, y)

                if current_terrain in [TerrainType.ROAD_V, TerrainType.ROAD]:
                    cm.set_terrain(x, y, TerrainType.CROSSROAD)
                elif current_terrain == TerrainType.EMPTY:
                    cm.set_terrain(x, y, TerrainType.ROAD)
                    street.coordinates.append(coord)

            if street.coordinates:
                cm.streets[street.id] = street
                district.streets.append(street.id)

            y += v_spacing

        # Vertical streets
        x = district.bounds[0].x + h_spacing
        while x < district.bounds[1].x - 2:
            street = Street(
                id=cm.new_street_id(),
                name=self._generate_street_name(),
                district_id=district.id
            )

            for y in range(district.bounds[0].y + 1, district.bounds[1].y):
                coord = Coordinate(x, y)
                current_terrain = cm.get_terrain(x, y)

                if current_terrain in [TerrainType.ROAD, TerrainType.ROAD_V]:
                    cm.set_terrain(x, y, TerrainType.CROSSROAD)
                elif current_terrain == TerrainType.EMPTY:
                    cm.set_terrain(x, y, TerrainType.ROAD_V)
                    street.coordinates.append(coord)

            if street.coordinates:
                cm.streets[street.id] = street
                district.streets.append(street.id)

            x += h_spacing

    def _generate_street_name(self) -> str:
        """Generate a random street name."""
        return f"{random.choice(self.street_prefixes)} {random.choice(self.street_suffixes)}"

    def _generate_buildings(self) -> None:
        """Generate all buildings in the city."""
        cm = self.city_map

        for district in cm.districts.values():
            self._fill_district_with_buildings(district)

    def _fill_district_with_buildings(self, district: District) -> None:
        """Fill a district with appropriate buildings."""
        cm = self.city_map

        # Get building types appropriate for this district
        building_types = self._get_district_building_types(district)

        # Find all empty spaces near roads
        buildable_spots = self._find_buildable_spots(district)

        # Place buildings
        address_counter = {}

        for spot in buildable_spots:
            # Check if spot is still empty
            if cm.get_terrain(spot.x, spot.y) != TerrainType.EMPTY:
                continue

            # Determine building size based on district and random chance
            size = self._determine_building_size(district)
            width, height = size

            # Check if we can place a building here
            if not self._can_place_building(spot, width, height, district):
                continue

            # Choose building type
            building_type = random.choice(building_types)

            # Find adjacent street for address
            adjacent_street = self._find_adjacent_street(spot)
            street_name = adjacent_street.name if adjacent_street else "Unknown Street"

            # Generate address
            if street_name not in address_counter:
                address_counter[street_name] = random.randint(1, 20)
            address_counter[street_name] += random.randint(1, 4)
            address = f"{address_counter[street_name]} {street_name}"

            # Create building
            building = self._create_building(
                building_type, spot, width, height, district, adjacent_street, address
            )

            if building:
                cm.buildings[building.id] = building
                district.buildings.append(building.id)

                # Mark terrain
                for coord in building.coordinates:
                    cm.set_terrain(coord.x, coord.y, TerrainType.BUILDING)

    def _get_district_building_types(self, district: District) -> List[str]:
        """Get appropriate building types for a district."""
        type_map = {
            'castle': ['castle', 'barracks', 'armory', 'stables'],
            'noble': ['manor', 'house_large', 'garden', 'stables'],
            'temple': ['temple', 'monastery', 'shrine', 'graveyard', 'house_medium'],
            'market': ['shop_general', 'shop_food', 'tavern', 'inn', 'warehouse'],
            'artisan': ['workshop', 'shop_craft', 'house_medium', 'house_small'],
            'warehouse': ['warehouse', 'guild_hall', 'shop_general', 'office'],
            'residential': ['house_medium', 'house_small', 'tavern', 'shop_food'],
            'docks': ['warehouse', 'tavern', 'shop_general', 'house_small', 'brothel'],
            'slums': ['house_small', 'house_tiny', 'tavern_cheap', 'gambling_den', 'hideout'],
        }
        return type_map.get(district.district_type, ['house_small'])

    def _find_buildable_spots(self, district: District) -> List[Coordinate]:
        """Find spots where buildings can be placed."""
        cm = self.city_map
        spots = []

        for x in range(district.bounds[0].x + 1, district.bounds[1].x - 1):
            for y in range(district.bounds[0].y + 1, district.bounds[1].y - 1):
                if cm.get_terrain(x, y) == TerrainType.EMPTY:
                    # Check if adjacent to a road
                    for nx, ny in [(x-1, y), (x+1, y), (x, y-1), (x, y+1)]:
                        if cm.get_terrain(nx, ny) in [TerrainType.ROAD, TerrainType.ROAD_V, TerrainType.CROSSROAD]:
                            spots.append(Coordinate(x, y))
                            break

        random.shuffle(spots)
        return spots

    def _determine_building_size(self, district: District) -> Tuple[int, int]:
        """Determine building size based on district wealth."""
        if district.wealth_level > 70:
            # Large buildings
            return random.choice([(4, 4), (5, 4), (4, 5), (5, 5), (6, 5)])
        elif district.wealth_level > 40:
            # Medium buildings
            return random.choice([(3, 3), (3, 4), (4, 3), (4, 4)])
        else:
            # Small buildings
            return random.choice([(2, 2), (2, 3), (3, 2), (3, 3)])

    def _can_place_building(self, start: Coordinate, width: int, height: int,
                            district: District) -> bool:
        """Check if a building can be placed at the given location."""
        cm = self.city_map

        for dx in range(width):
            for dy in range(height):
                x, y = start.x + dx, start.y + dy
                coord = Coordinate(x, y)

                # Check bounds
                if not district.contains(coord):
                    return False

                # Check terrain
                terrain = cm.get_terrain(x, y)
                if terrain != TerrainType.EMPTY:
                    return False

        return True

    def _find_adjacent_street(self, coord: Coordinate) -> Optional[Street]:
        """Find a street adjacent to the given coordinate."""
        cm = self.city_map

        for neighbor in coord.neighbors():
            street = cm.get_street_at(neighbor)
            if street:
                return street

        return None

    def _create_building(self, building_type: str, start: Coordinate,
                         width: int, height: int, district: District,
                         street: Optional[Street], address: str) -> Optional[Building]:
        """Create a fully detailed building."""
        cm = self.city_map

        # Expand building type to specific subtype
        specific_type, template_key = self._expand_building_type(building_type, district)

        # Generate building name
        name = self._generate_building_name(specific_type)

        building = Building(
            id=cm.new_building_id(),
            name=name,
            building_type=specific_type,
            address=address,
            district_id=district.id,
            street_id=street.id if street else None,
            is_public=specific_type in ['tavern', 'inn', 'shop', 'temple', 'market']
        )

        # Set coordinates
        for dx in range(width):
            for dy in range(height):
                building.coordinates.append(Coordinate(start.x + dx, start.y + dy))

        # Set entrance (facing the street)
        building.entrance = start

        # Determine floors based on size and type
        if specific_type in ['castle', 'manor', 'temple', 'guild_hall']:
            building.floors = random.randint(2, 3)
        elif specific_type in ['house_large', 'inn', 'warehouse']:
            building.floors = random.randint(2, 3)
        elif specific_type in ['house_medium', 'tavern', 'workshop']:
            building.floors = random.randint(1, 2)
        else:
            building.floors = 1

        # Generate rooms
        self._generate_rooms(building, template_key)

        return building

    def _expand_building_type(self, building_type: str, district: District) -> Tuple[str, str]:
        """Expand a generic building type to a specific type with template key."""
        expansions = {
            'shop_general': [
                ('general_store', 'shop'),
                ('pawnshop', 'shop'),
                ('curiosity_shop', 'shop'),
            ],
            'shop_food': [
                ('bakery', 'shop'),
                ('butcher', 'shop'),
                ('greengrocer', 'shop'),
                ('fishmonger', 'shop'),
            ],
            'shop_craft': [
                ('blacksmith', 'workshop'),
                ('tailor', 'shop'),
                ('cobbler', 'shop'),
                ('jeweler', 'shop'),
                ('apothecary', 'shop'),
            ],
            'workshop': [
                ('blacksmith', 'workshop'),
                ('carpenter', 'workshop'),
                ('tanner', 'workshop'),
                ('potter', 'workshop'),
                ('weaver', 'workshop'),
            ],
            'tavern': [('tavern', 'tavern')],
            'tavern_cheap': [('dive_bar', 'tavern')],
            'inn': [('inn', 'inn')],
            'temple': [('temple', 'temple')],
            'monastery': [('monastery', 'temple')],
            'house_small': [('cottage', 'house_small')],
            'house_tiny': [('hovel', 'house_small')],
            'house_medium': [('townhouse', 'house_medium')],
            'house_large': [('mansion', 'house_large')],
            'manor': [('manor', 'manor')],
            'castle': [('castle', 'castle')],
            'barracks': [('barracks', 'barracks')],
            'warehouse': [('warehouse', 'warehouse')],
            'guild_hall': [('guild_hall', 'guild_hall')],
            'gambling_den': [('gambling_den', 'tavern')],
            'hideout': [('thieves_den', 'house_small')],
            'brothel': [('pleasure_house', 'tavern')],
        }

        options = expansions.get(building_type, [(building_type, 'house_small')])
        return random.choice(options)

    def _generate_building_name(self, building_type: str) -> str:
        """Generate an appropriate name for a building."""
        if building_type in ['tavern', 'dive_bar', 'gambling_den', 'pleasure_house']:
            template = random.choice(self.tavern_names)
            return template.format(
                adj=random.choice(self.tavern_adjectives),
                animal=random.choice(self.tavern_animals),
                animal2=random.choice(self.tavern_animals),
                object=random.choice(self.tavern_objects),
                color=random.choice(self.colors),
                name=random.choice(self.owner_names)
            )

        elif building_type in self.shop_names:
            templates = self.shop_names[building_type]
            template = random.choice(templates)
            return template.format(name=random.choice(self.owner_names))

        elif building_type in ['cottage', 'hovel', 'townhouse', 'mansion']:
            return f"{random.choice(self.owner_names)}'s {building_type.title()}"

        elif building_type == 'temple':
            gods = ['The Light', 'The Divine', 'All Gods', 'The Eternal', 'The Blessed']
            return f"Temple of {random.choice(gods)}"

        elif building_type == 'monastery':
            orders = ['Silence', 'Mercy', 'Justice', 'Wisdom', 'Healing']
            return f"Monastery of {random.choice(orders)}"

        elif building_type == 'guild_hall':
            guilds = ['Merchants', 'Craftsmen', 'Traders', 'Artisans']
            return f"{random.choice(guilds)}' Guild Hall"

        else:
            return building_type.replace('_', ' ').title()

    def _generate_rooms(self, building: Building, template_key: str) -> None:
        """Generate rooms for a building."""
        cm = self.city_map
        template = self.room_templates.get(template_key, self.room_templates['house_small'])

        # Generate rooms for each floor
        for floor in range(-1, building.floors + 1):
            if floor not in template:
                continue

            room_configs = template[floor]
            prev_room_id = None

            for room_type, room_name, description in room_configs:
                room = Room(
                    id=cm.new_room_id(),
                    name=room_name,
                    room_type=room_type,
                    description=description,
                    floor=floor,
                    is_private=(room_type in ['bedroom', 'study', 'office', 'treasury'])
                )

                # Connect to previous room on same floor
                if prev_room_id:
                    room.connected_rooms.append(prev_room_id)
                    building.rooms[prev_room_id].connected_rooms.append(room.id)

                building.rooms[room.id] = room
                prev_room_id = room.id

        # Connect floors via stairs
        self._connect_floors(building)

    def _connect_floors(self, building: Building) -> None:
        """Connect rooms on different floors with stairs."""
        floors: Dict[int, List[str]] = {}

        for room_id, room in building.rooms.items():
            if room.floor not in floors:
                floors[room.floor] = []
            floors[room.floor].append(room_id)

        # Connect each floor to adjacent floors
        sorted_floors = sorted(floors.keys())
        for i, floor in enumerate(sorted_floors[:-1]):
            next_floor = sorted_floors[i + 1]

            if floors[floor] and floors[next_floor]:
                # Connect first room of each floor
                room1 = building.rooms[floors[floor][0]]
                room2 = building.rooms[floors[next_floor][0]]

                room1.connected_rooms.append(room2.id)
                room2.connected_rooms.append(room1.id)

    def _generate_special_locations(self) -> None:
        """Generate special landmark locations."""
        cm = self.city_map

        # Create central plaza in market district
        market = cm.districts.get('market')
        if market:
            center = market.center
            for dx in range(-3, 4):
                for dy in range(-3, 4):
                    x, y = center.x + dx, center.y + dy
                    if abs(dx) + abs(dy) <= 4:
                        cm.set_terrain(x, y, TerrainType.PLAZA)

        # Add parks in noble district
        noble = cm.districts.get('noble')
        if noble:
            park_x = noble.bounds[0].x + noble.width // 2
            park_y = noble.bounds[0].y + noble.height // 2
            for dx in range(-2, 3):
                for dy in range(-2, 3):
                    cm.set_terrain(park_x + dx, park_y + dy, TerrainType.PARK)


def generate_full_city(game: 'Game', city_name: str, size: str = "large") -> CityMap:
    """Convenience function to generate a complete city."""
    generator = FullCityGenerator(game)
    return generator.generate(city_name, size)
