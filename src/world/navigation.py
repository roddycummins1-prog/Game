"""
Navigation System.
Handles player movement through the detailed city map with rooms and streets.
"""

from typing import Dict, List, Tuple, Optional, Set, Any
from dataclasses import dataclass

from .city_map import CityMap, Building, Room, Street, District, Coordinate, TerrainType


@dataclass
class NavigationContext:
    """Current navigation context for an entity."""
    # Current position
    outdoor_coord: Optional[Coordinate] = None  # If outside
    building_id: Optional[str] = None  # If inside a building
    room_id: Optional[str] = None  # If inside a room

    # For display
    current_street: Optional[str] = None
    current_district: Optional[str] = None

    @property
    def is_outdoors(self) -> bool:
        return self.outdoor_coord is not None and self.building_id is None

    @property
    def is_indoors(self) -> bool:
        return self.building_id is not None

    def to_dict(self) -> Dict[str, Any]:
        return {
            'outdoor_coord': (self.outdoor_coord.x, self.outdoor_coord.y) if self.outdoor_coord else None,
            'building_id': self.building_id,
            'room_id': self.room_id,
            'current_street': self.current_street,
            'current_district': self.current_district
        }


class NavigationSystem:
    """
    Manages navigation through the detailed city.
    """

    def __init__(self, city_map: CityMap):
        self.city_map = city_map

    def get_location_description(self, context: NavigationContext) -> str:
        """Get a full description of the current location."""
        lines = []

        if context.is_outdoors:
            lines.extend(self._describe_outdoor_location(context))
        elif context.is_indoors:
            lines.extend(self._describe_indoor_location(context))
        else:
            lines.append("You are somewhere undefined.")

        return '\n'.join(lines)

    def _describe_outdoor_location(self, context: NavigationContext) -> List[str]:
        """Describe an outdoor location."""
        lines = []
        coord = context.outdoor_coord

        # Get district
        district = self.city_map.get_district_at(coord)
        if district:
            lines.append(f"**{district.name}**")
            context.current_district = district.id

        # Get street
        street = self.city_map.get_street_at(coord)
        if street:
            lines.append(f"You are on {street.name}.")
            context.current_street = street.id
        else:
            terrain = self.city_map.get_terrain(coord.x, coord.y)
            terrain_desc = {
                TerrainType.PLAZA: "You are in a public plaza.",
                TerrainType.PARK: "You are in a park with trees and greenery.",
                TerrainType.MARKET_STALL: "You are among market stalls.",
                TerrainType.GATE: "You are at a city gate.",
            }
            lines.append(terrain_desc.get(terrain, "You are in an open area."))

        # Describe surroundings
        nearby = self._get_nearby_locations(coord)
        if nearby['buildings']:
            lines.append("\n**Nearby Buildings:**")
            for bldg in nearby['buildings'][:8]:
                lines.append(f"  • {bldg.name} ({bldg.address})")

        if nearby['streets']:
            other_streets = [s for s in nearby['streets'] if s.id != context.current_street]
            if other_streets:
                lines.append("\n**Intersecting Streets:**")
                for st in other_streets[:4]:
                    lines.append(f"  • {st.name}")

        # Movement options
        lines.append("\n**You can:**")
        lines.append("  • Enter a building (enter <building name>)")
        lines.append("  • Walk along a street (go <direction/street name>)")
        if nearby['buildings']:
            lines.append("  • Look at buildings (look <building name>)")

        return lines

    def _describe_indoor_location(self, context: NavigationContext) -> List[str]:
        """Describe an indoor location."""
        lines = []

        building = self.city_map.buildings.get(context.building_id)
        if not building:
            return ["You are inside an unknown building."]

        room = building.rooms.get(context.room_id) if context.room_id else None

        # Building header
        lines.append(f"**{building.name}**")
        lines.append(f"_{building.address}_")

        # Room description
        if room:
            lines.append(f"\n**{room.name}** (Floor {room.floor})")
            if room.description:
                lines.append(room.description)

            # Connected rooms
            if room.connected_rooms:
                lines.append("\n**Exits:**")
                for connected_id in room.connected_rooms:
                    connected = building.rooms.get(connected_id)
                    if connected:
                        floor_diff = connected.floor - room.floor
                        if floor_diff > 0:
                            direction = f"up to {connected.name}"
                        elif floor_diff < 0:
                            direction = f"down to {connected.name}"
                        else:
                            direction = connected.name
                        lines.append(f"  • {direction}")

                # Can always exit to street
                lines.append(f"  • Exit to {building.address}")
        else:
            lines.append("\nYou are in the building's entrance.")

        # NPCs present
        if room and room.entities_here:
            lines.append("\n**People here:**")
            for entity_id in room.entities_here[:10]:
                lines.append(f"  • {entity_id}")  # Would resolve to name

        # Items
        if room and room.items:
            lines.append("\n**You notice:**")
            for item in room.items[:5]:
                lines.append(f"  • {item}")

        return lines

    def _get_nearby_locations(self, coord: Coordinate, radius: int = 5) -> Dict[str, List]:
        """Get buildings and streets near a coordinate."""
        nearby = {'buildings': [], 'streets': set()}

        for dx in range(-radius, radius + 1):
            for dy in range(-radius, radius + 1):
                check_coord = Coordinate(coord.x + dx, coord.y + dy)

                # Check for building entrances
                for building in self.city_map.buildings.values():
                    if building.entrance and building.entrance == check_coord:
                        if building not in nearby['buildings']:
                            nearby['buildings'].append(building)

                # Check for streets
                street = self.city_map.get_street_at(check_coord)
                if street:
                    nearby['streets'].add(street)

        # Sort buildings by distance
        nearby['buildings'].sort(key=lambda b: coord.distance_to(b.entrance) if b.entrance else 999)
        nearby['streets'] = list(nearby['streets'])

        return nearby

    def get_available_directions(self, context: NavigationContext) -> List[str]:
        """Get available movement directions."""
        directions = []

        if context.is_outdoors:
            coord = context.outdoor_coord
            # Cardinal directions
            for direction, (dx, dy) in [('north', (0, -1)), ('south', (0, 1)),
                                        ('east', (1, 0)), ('west', (-1, 0))]:
                new_coord = Coordinate(coord.x + dx, coord.y + dy)
                terrain = self.city_map.get_terrain(new_coord.x, new_coord.y)
                if terrain not in [TerrainType.WALL, TerrainType.BUILDING]:
                    directions.append(direction)

            # Nearby building entrances
            nearby = self._get_nearby_locations(coord, radius=2)
            for building in nearby['buildings']:
                directions.append(f"enter {building.name.lower()}")

        elif context.is_indoors:
            building = self.city_map.buildings.get(context.building_id)
            if building:
                room = building.rooms.get(context.room_id)
                if room:
                    for connected_id in room.connected_rooms:
                        connected = building.rooms.get(connected_id)
                        if connected:
                            directions.append(connected.name.lower())
                directions.append("exit")

        return directions

    def move(self, context: NavigationContext, destination: str) -> Tuple[bool, str, NavigationContext]:
        """
        Move to a new location.
        Returns: (success, message, new_context)
        """
        destination = destination.lower().strip()

        if context.is_outdoors:
            return self._move_outdoor(context, destination)
        elif context.is_indoors:
            return self._move_indoor(context, destination)
        else:
            return False, "You can't move from here.", context

    def _move_outdoor(self, context: NavigationContext, destination: str) -> Tuple[bool, str, NavigationContext]:
        """Handle outdoor movement."""
        coord = context.outdoor_coord

        # Check for entering a building
        if destination.startswith('enter ') or destination.startswith('go into '):
            building_name = destination.replace('enter ', '').replace('go into ', '')
            return self._enter_building(context, building_name)

        # Check for cardinal directions
        direction_map = {
            'north': (0, -1), 'n': (0, -1),
            'south': (0, 1), 's': (0, 1),
            'east': (1, 0), 'e': (1, 0),
            'west': (-1, 0), 'w': (-1, 0),
            'northeast': (1, -1), 'ne': (1, -1),
            'northwest': (-1, -1), 'nw': (-1, -1),
            'southeast': (1, 1), 'se': (1, 1),
            'southwest': (-1, 1), 'sw': (-1, 1),
        }

        if destination in direction_map:
            dx, dy = direction_map[destination]
            # Move multiple steps in that direction until hitting something
            steps = 0
            new_coord = coord
            for _ in range(10):  # Max 10 steps
                test_coord = Coordinate(new_coord.x + dx, new_coord.y + dy)
                terrain = self.city_map.get_terrain(test_coord.x, test_coord.y)

                if terrain in [TerrainType.WALL, TerrainType.BUILDING]:
                    break

                new_coord = test_coord
                steps += 1

                # Stop at intersections or interesting locations
                if terrain in [TerrainType.CROSSROAD, TerrainType.PLAZA, TerrainType.GATE]:
                    break

            if steps > 0:
                new_context = NavigationContext(outdoor_coord=new_coord)
                # Update district and street
                district = self.city_map.get_district_at(new_coord)
                street = self.city_map.get_street_at(new_coord)
                new_context.current_district = district.id if district else None
                new_context.current_street = street.id if street else None

                return True, f"You walk {destination}.", new_context
            else:
                return False, "You can't go that way.", context

        # Check for walking along a street by name
        nearby = self._get_nearby_locations(coord, radius=3)
        for street in nearby['streets']:
            if destination in street.name.lower() or street.name.lower() in destination:
                # Find a point further along this street
                for street_coord in street.coordinates:
                    if street_coord.distance_to(coord) > 5:
                        new_context = NavigationContext(
                            outdoor_coord=street_coord,
                            current_street=street.id
                        )
                        return True, f"You walk along {street.name}.", new_context

        return False, f"You don't know how to go to '{destination}'.", context

    def _enter_building(self, context: NavigationContext, building_name: str) -> Tuple[bool, str, NavigationContext]:
        """Enter a building."""
        coord = context.outdoor_coord
        nearby = self._get_nearby_locations(coord, radius=3)

        for building in nearby['buildings']:
            if building_name in building.name.lower():
                # Check if public or we have access
                if not building.is_public:
                    return False, f"You can't enter {building.name} - it's private.", context

                new_context = NavigationContext(
                    building_id=building.id,
                    room_id=building.entrance_room_id,
                    outdoor_coord=building.entrance
                )
                return True, f"You enter {building.name}.", new_context

        return False, f"You don't see a building called '{building_name}' nearby.", context

    def _move_indoor(self, context: NavigationContext, destination: str) -> Tuple[bool, str, NavigationContext]:
        """Handle indoor movement."""
        building = self.city_map.buildings.get(context.building_id)
        if not building:
            return False, "You're in an undefined building.", context

        # Check for exit
        if destination in ['exit', 'leave', 'outside', 'out']:
            if building.entrance:
                new_context = NavigationContext(
                    outdoor_coord=building.entrance
                )
                return True, f"You exit {building.name} onto the street.", new_context
            return False, "You can't find the exit.", context

        # Check for moving to another room
        current_room = building.rooms.get(context.room_id)
        if current_room:
            for connected_id in current_room.connected_rooms:
                connected = building.rooms.get(connected_id)
                if connected and destination in connected.name.lower():
                    new_context = NavigationContext(
                        building_id=building.id,
                        room_id=connected_id,
                        outdoor_coord=building.entrance
                    )

                    # Determine direction text
                    floor_diff = connected.floor - current_room.floor
                    if floor_diff > 0:
                        direction_text = "go up"
                    elif floor_diff < 0:
                        direction_text = "go down"
                    else:
                        direction_text = "go"

                    return True, f"You {direction_text} to {connected.name}.", new_context

        # Check for shortcuts like "upstairs", "downstairs"
        if destination in ['upstairs', 'up']:
            return self._move_floor(context, building, 1)
        elif destination in ['downstairs', 'down']:
            return self._move_floor(context, building, -1)

        return False, f"You can't go to '{destination}' from here.", context

    def _move_floor(self, context: NavigationContext, building: Building,
                    direction: int) -> Tuple[bool, str, NavigationContext]:
        """Move up or down a floor."""
        current_room = building.rooms.get(context.room_id)
        if not current_room:
            return False, "You don't know where you are.", context

        target_floor = current_room.floor + direction

        # Find a connected room on the target floor
        for connected_id in current_room.connected_rooms:
            connected = building.rooms.get(connected_id)
            if connected and connected.floor == target_floor:
                new_context = NavigationContext(
                    building_id=building.id,
                    room_id=connected_id,
                    outdoor_coord=building.entrance
                )
                direction_text = "upstairs" if direction > 0 else "downstairs"
                return True, f"You go {direction_text} to {connected.name}.", new_context

        direction_text = "up" if direction > 0 else "down"
        return False, f"You can't go {direction_text} from here.", context

    def render_local_map(self, context: NavigationContext, radius: int = 15) -> str:
        """Render an ASCII map of the immediate area."""
        if not context.outdoor_coord:
            return "No map available indoors."

        return self.city_map.render_ascii(context.outdoor_coord, radius)

    def find_building_by_name(self, name: str) -> Optional[Building]:
        """Find a building by partial name match."""
        name_lower = name.lower()
        for building in self.city_map.buildings.values():
            if name_lower in building.name.lower():
                return building
        return None

    def find_building_by_type(self, building_type: str) -> List[Building]:
        """Find all buildings of a type."""
        return [b for b in self.city_map.buildings.values()
                if building_type.lower() in b.building_type.lower()]

    def get_directions_to(self, from_context: NavigationContext,
                          target_building: Building) -> List[str]:
        """Get simple directions to a building."""
        if not from_context.outdoor_coord or not target_building.entrance:
            return ["Unable to provide directions."]

        start = from_context.outdoor_coord
        end = target_building.entrance

        directions = []

        dx = end.x - start.x
        dy = end.y - start.y

        if abs(dx) > abs(dy):
            primary = "east" if dx > 0 else "west"
            secondary = "south" if dy > 0 else "north"
        else:
            primary = "south" if dy > 0 else "north"
            secondary = "east" if dx > 0 else "west"

        distance = start.distance_to(end)

        if distance < 10:
            directions.append(f"{target_building.name} is very close, just to the {primary}.")
        elif distance < 30:
            directions.append(f"Head {primary}, then {secondary}. It's about a short walk.")
        else:
            # Get districts to pass through
            start_district = self.city_map.get_district_at(start)
            end_district = self.city_map.get_district_at(end)

            if start_district and end_district and start_district.id != end_district.id:
                directions.append(f"You'll need to travel from {start_district.name} to {end_district.name}.")

            directions.append(f"Head generally {primary}, it's quite a walk.")

        return directions
