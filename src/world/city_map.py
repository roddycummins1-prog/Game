"""
Comprehensive City Map System.
Creates a fully realized city with streets, buildings, and spatial coordinates.
"""

from typing import Dict, List, Tuple, Optional, Set, Any
from dataclasses import dataclass, field
from enum import Enum
import random


class TerrainType(Enum):
    """Types of terrain on the city map."""
    EMPTY = "."
    ROAD = "═"
    ROAD_V = "║"
    CROSSROAD = "╬"
    BUILDING = "█"
    WALL = "#"
    GATE = "G"
    WATER = "~"
    BRIDGE = "B"
    PLAZA = "○"
    PARK = "♣"
    MARKET_STALL = "▪"


class DistrictType(Enum):
    """Types of city districts."""
    CASTLE = "castle"
    NOBLE = "noble"
    TEMPLE = "temple"
    MARKET = "market"
    ARTISAN = "artisan"
    RESIDENTIAL = "residential"
    DOCKS = "docks"
    SLUMS = "slums"
    MILITARY = "military"
    WAREHOUSE = "warehouse"


@dataclass
class Coordinate:
    """A position on the city map."""
    x: int
    y: int

    def __hash__(self):
        return hash((self.x, self.y))

    def __eq__(self, other):
        return self.x == other.x and self.y == other.y

    def distance_to(self, other: 'Coordinate') -> int:
        """Manhattan distance to another coordinate."""
        return abs(self.x - other.x) + abs(self.y - other.y)

    def neighbors(self) -> List['Coordinate']:
        """Get adjacent coordinates."""
        return [
            Coordinate(self.x + 1, self.y),
            Coordinate(self.x - 1, self.y),
            Coordinate(self.x, self.y + 1),
            Coordinate(self.x, self.y - 1)
        ]


@dataclass
class Street:
    """A named street in the city."""
    id: str
    name: str
    coordinates: List[Coordinate] = field(default_factory=list)
    is_main: bool = False
    district_id: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'coordinates': [(c.x, c.y) for c in self.coordinates],
            'is_main': self.is_main,
            'district_id': self.district_id
        }


@dataclass
class Room:
    """A room inside a building."""
    id: str
    name: str
    room_type: str  # common_room, bedroom, kitchen, cellar, etc.
    description: str = ""
    connected_rooms: List[str] = field(default_factory=list)
    entities_here: List[str] = field(default_factory=list)
    items: List[str] = field(default_factory=list)
    is_private: bool = False
    floor: int = 0  # 0 = ground, -1 = cellar, 1+ = upper floors

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'room_type': self.room_type,
            'description': self.description,
            'connected_rooms': self.connected_rooms.copy(),
            'entities_here': self.entities_here.copy(),
            'items': self.items.copy(),
            'is_private': self.is_private,
            'floor': self.floor
        }


@dataclass
class Building:
    """A building in the city with full interior."""
    id: str
    name: str
    building_type: str
    address: str  # e.g., "14 Market Street"
    coordinates: List[Coordinate] = field(default_factory=list)  # Footprint
    entrance: Optional[Coordinate] = None
    floors: int = 1
    rooms: Dict[str, Room] = field(default_factory=dict)
    owner_id: Optional[str] = None
    district_id: Optional[str] = None
    street_id: Optional[str] = None
    is_public: bool = True
    businesses: List[str] = field(default_factory=list)  # Business types here
    residents: List[str] = field(default_factory=list)  # NPC IDs who live here
    workers: List[str] = field(default_factory=list)  # NPC IDs who work here

    @property
    def entrance_room_id(self) -> Optional[str]:
        """Get the main entrance room."""
        for room_id, room in self.rooms.items():
            if room.room_type in ['entrance', 'common_room', 'shop_floor', 'nave']:
                return room_id
        return next(iter(self.rooms.keys()), None) if self.rooms else None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'building_type': self.building_type,
            'address': self.address,
            'coordinates': [(c.x, c.y) for c in self.coordinates],
            'entrance': (self.entrance.x, self.entrance.y) if self.entrance else None,
            'floors': self.floors,
            'rooms': {k: v.to_dict() for k, v in self.rooms.items()},
            'owner_id': self.owner_id,
            'district_id': self.district_id,
            'street_id': self.street_id,
            'is_public': self.is_public,
            'businesses': self.businesses.copy(),
            'residents': self.residents.copy(),
            'workers': self.workers.copy()
        }


@dataclass
class District:
    """A district of the city."""
    id: str
    name: str
    district_type: str
    bounds: Tuple[Coordinate, Coordinate]  # Top-left and bottom-right
    description: str = ""
    wealth_level: int = 50  # 0-100
    danger_level: int = 20  # 0-100
    streets: List[str] = field(default_factory=list)
    buildings: List[str] = field(default_factory=list)
    landmarks: List[str] = field(default_factory=list)

    @property
    def width(self) -> int:
        return self.bounds[1].x - self.bounds[0].x

    @property
    def height(self) -> int:
        return self.bounds[1].y - self.bounds[0].y

    @property
    def center(self) -> Coordinate:
        return Coordinate(
            (self.bounds[0].x + self.bounds[1].x) // 2,
            (self.bounds[0].y + self.bounds[1].y) // 2
        )

    def contains(self, coord: Coordinate) -> bool:
        return (self.bounds[0].x <= coord.x <= self.bounds[1].x and
                self.bounds[0].y <= coord.y <= self.bounds[1].y)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'district_type': self.district_type,
            'bounds': [(self.bounds[0].x, self.bounds[0].y),
                      (self.bounds[1].x, self.bounds[1].y)],
            'description': self.description,
            'wealth_level': self.wealth_level,
            'danger_level': self.danger_level,
            'streets': self.streets.copy(),
            'buildings': self.buildings.copy(),
            'landmarks': self.landmarks.copy()
        }


class CityMap:
    """
    The complete city map with all spatial data.
    """

    def __init__(self, width: int = 100, height: int = 80):
        self.width = width
        self.height = height
        self.city_name = ""

        # Grid data
        self.terrain: Dict[Tuple[int, int], TerrainType] = {}
        self.grid_to_location: Dict[Tuple[int, int], str] = {}  # coord -> location_id

        # City components
        self.districts: Dict[str, District] = {}
        self.streets: Dict[str, Street] = {}
        self.buildings: Dict[str, Building] = {}

        # Counters for IDs
        self._street_counter = 0
        self._building_counter = 0
        self._room_counter = 0

        # Initialize empty grid
        for x in range(width):
            for y in range(height):
                self.terrain[(x, y)] = TerrainType.EMPTY

    def get_terrain(self, x: int, y: int) -> TerrainType:
        """Get terrain at coordinates."""
        return self.terrain.get((x, y), TerrainType.EMPTY)

    def set_terrain(self, x: int, y: int, terrain: TerrainType) -> None:
        """Set terrain at coordinates."""
        if 0 <= x < self.width and 0 <= y < self.height:
            self.terrain[(x, y)] = terrain

    def get_district_at(self, coord: Coordinate) -> Optional[District]:
        """Get the district at a coordinate."""
        for district in self.districts.values():
            if district.contains(coord):
                return district
        return None

    def get_building_at(self, coord: Coordinate) -> Optional[Building]:
        """Get the building at a coordinate."""
        for building in self.buildings.values():
            if coord in building.coordinates:
                return building
        return None

    def get_street_at(self, coord: Coordinate) -> Optional[Street]:
        """Get the street at a coordinate."""
        for street in self.streets.values():
            if coord in street.coordinates:
                return street
        return None

    def new_street_id(self) -> str:
        self._street_counter += 1
        return f"street_{self._street_counter}"

    def new_building_id(self) -> str:
        self._building_counter += 1
        return f"building_{self._building_counter}"

    def new_room_id(self) -> str:
        self._room_counter += 1
        return f"room_{self._room_counter}"

    def render_ascii(self, center: Optional[Coordinate] = None,
                     radius: int = 20, show_npcs: bool = False) -> str:
        """Render a portion of the map as ASCII art."""
        if center is None:
            center = Coordinate(self.width // 2, self.height // 2)

        lines = []
        min_x = max(0, center.x - radius)
        max_x = min(self.width, center.x + radius)
        min_y = max(0, center.y - radius)
        max_y = min(self.height, center.y + radius)

        # Header with coordinates
        header = "    "
        for x in range(min_x, max_x):
            if x % 5 == 0:
                header += str(x % 100).zfill(2)[0]
            else:
                header += " "
        lines.append(header)

        header2 = "    "
        for x in range(min_x, max_x):
            if x % 5 == 0:
                header2 += str(x % 100).zfill(2)[1]
            else:
                header2 += " "
        lines.append(header2)

        for y in range(min_y, max_y):
            row = f"{y:3d} "
            for x in range(min_x, max_x):
                terrain = self.get_terrain(x, y)
                if x == center.x and y == center.y:
                    row += "@"  # Player position
                else:
                    row += terrain.value
            lines.append(row)

        return "\n".join(lines)

    def render_district_overview(self) -> str:
        """Render an overview showing district boundaries."""
        lines = []
        district_chars = {}
        chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        for i, district in enumerate(self.districts.values()):
            district_chars[district.id] = chars[i % len(chars)]

        # Create a smaller overview (1 char per 5 cells)
        scale = 5
        overview_width = self.width // scale
        overview_height = self.height // scale

        lines.append("District Overview:")
        lines.append("=" * (overview_width + 4))

        for y in range(overview_height):
            row = "  "
            for x in range(overview_width):
                coord = Coordinate(x * scale + scale // 2, y * scale + scale // 2)
                district = self.get_district_at(coord)
                if district:
                    row += district_chars.get(district.id, '?')
                else:
                    row += '.'
            lines.append(row)

        lines.append("=" * (overview_width + 4))

        # Legend
        lines.append("\nDistricts:")
        for district_id, char in district_chars.items():
            district = self.districts[district_id]
            lines.append(f"  {char} = {district.name}")

        return "\n".join(lines)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the city map."""
        return {
            'width': self.width,
            'height': self.height,
            'city_name': self.city_name,
            'districts': {k: v.to_dict() for k, v in self.districts.items()},
            'streets': {k: v.to_dict() for k, v in self.streets.items()},
            'buildings': {k: v.to_dict() for k, v in self.buildings.items()},
        }
