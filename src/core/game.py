"""
Main Game class for the Medieval City Simulation.
Orchestrates all game systems and manages the main game loop.
"""

from typing import Dict, Any, Optional, List
import json
import os
from pathlib import Path

from .entity import Entity, EntityManager
from .event import Event, EventBus, EventTypes
from .time_system import TimeSystem, GameTime


class Game:
    """
    The main game orchestrator.
    Manages all subsystems and the main game loop.
    """

    def __init__(self):
        # Core systems
        self.event_bus = EventBus()
        self.entities = EntityManager()
        self.time = TimeSystem(self.event_bus)

        # Subsystems (will be initialized later)
        self.economy = None
        self.politics = None
        self.social = None
        self.world = None
        self.player = None

        # Game state
        self.running = False
        self.city_name = "Unnamed City"
        self.save_path: Optional[Path] = None

        # Register core event handlers
        self._setup_event_handlers()

    def _setup_event_handlers(self) -> None:
        """Set up core game event handlers."""
        # Log major events for debugging
        self.event_bus.subscribe(EventTypes.DAY_PASSED, self._on_day_passed)
        self.event_bus.subscribe(EventTypes.SEASON_CHANGED, self._on_season_changed)

    def _on_day_passed(self, event: Event) -> None:
        """Handle daily updates for all systems."""
        # This will trigger daily updates in all subsystems
        pass

    def _on_season_changed(self, event: Event) -> None:
        """Handle seasonal changes."""
        # This affects economy (harvests), NPC behavior, etc.
        pass

    def initialize(self, city_name: str = "Ravenholm", use_full_city: bool = True) -> None:
        """
        Initialize a new game with all subsystems.
        Call this to start a fresh game.

        Args:
            city_name: Name of the city
            use_full_city: If True, generate a complete detailed city with all streets and buildings
        """
        self.city_name = city_name

        # Import and initialize subsystems
        from ..systems.economy import EconomySystem
        from ..systems.politics import PoliticsSystem
        from ..systems.social import SocialSystem
        from ..player.player import Player

        self.economy = EconomySystem(self)
        self.politics = PoliticsSystem(self)
        self.social = SocialSystem(self)

        if use_full_city:
            # Use the new complete world system
            from ..world.complete_world import CompleteWorld
            self.world = CompleteWorld(self)
            self.world.generate(city_name, "large")
        else:
            # Use the simpler world system
            from ..world.world import World
            self.world = World(self)
            self.world.generate_city(city_name)

        self.player = Player(self)

        self.running = True

    def update(self, hours: int = 1) -> Dict[str, Any]:
        """
        Advance the game by the specified number of hours.
        Returns a summary of what happened.
        """
        if not self.running:
            return {'error': 'Game not initialized'}

        summary = {
            'time_events': [],
            'world_events': [],
            'economic_changes': [],
            'political_changes': [],
            'social_changes': []
        }

        # Advance time (this triggers time-based events)
        time_events = self.time.advance_hours(hours)
        summary['time_events'] = time_events

        # Update all subsystems
        if self.economy:
            summary['economic_changes'] = self.economy.update()
        if self.politics:
            summary['political_changes'] = self.politics.update()
        if self.social:
            summary['social_changes'] = self.social.update()
        if self.world:
            summary['world_events'] = self.world.update()

        return summary

    def get_status(self) -> Dict[str, Any]:
        """Get the current game status."""
        return {
            'city_name': self.city_name,
            'time': str(self.time.current_time),
            'season': self.time.current_time.season.value,
            'time_of_day': self.time.current_time.time_of_day.value,
            'entity_count': self.entities.count,
            'running': self.running
        }

    def save(self, filepath: str) -> bool:
        """Save the game to a file."""
        try:
            save_data = {
                'version': '0.1.0',
                'city_name': self.city_name,
                'time': self.time.to_dict(),
                'entities': self.entities.to_dict(),
            }

            # Add subsystem data
            if self.economy:
                save_data['economy'] = self.economy.to_dict()
            if self.politics:
                save_data['politics'] = self.politics.to_dict()
            if self.social:
                save_data['social'] = self.social.to_dict()
            if self.world:
                save_data['world'] = self.world.to_dict()
            if self.player:
                save_data['player'] = self.player.to_dict()

            path = Path(filepath)
            path.parent.mkdir(parents=True, exist_ok=True)

            with open(path, 'w') as f:
                json.dump(save_data, f, indent=2)

            self.save_path = path
            return True

        except Exception as e:
            print(f"Error saving game: {e}")
            return False

    def load(self, filepath: str) -> bool:
        """Load a game from a file."""
        try:
            with open(filepath, 'r') as f:
                save_data = json.load(f)

            self.city_name = save_data.get('city_name', 'Unknown City')

            # Restore time system
            if 'time' in save_data:
                self.time = TimeSystem.from_dict(save_data['time'], self.event_bus)

            # TODO: Restore other systems when they're implemented
            self.running = True
            self.save_path = Path(filepath)
            return True

        except Exception as e:
            print(f"Error loading game: {e}")
            return False

    def process_command(self, command: str) -> str:
        """
        Process a player command and return the result.
        This is the main interface for player interaction.
        """
        if not self.running:
            return "Game not initialized. Use 'new' to start a new game."

        parts = command.strip().lower().split()
        if not parts:
            return ""

        cmd = parts[0]
        args = parts[1:]

        # Route command to appropriate handler
        if cmd in ['look', 'l']:
            return self._cmd_look(args)
        elif cmd in ['go', 'move', 'walk', 'n', 's', 'e', 'w', 'north', 'south', 'east', 'west']:
            # Handle direction shortcuts
            if cmd in ['n', 'north', 's', 'south', 'e', 'east', 'w', 'west']:
                args = [cmd] + args
            return self._cmd_go(args)
        elif cmd in ['enter']:
            return self._cmd_enter(args)
        elif cmd in ['exit', 'leave', 'out']:
            return self._cmd_go(['exit'])
        elif cmd in ['talk', 'speak']:
            return self._cmd_talk(args)
        elif cmd in ['buy', 'purchase']:
            return self._cmd_buy(args)
        elif cmd in ['sell']:
            return self._cmd_sell(args)
        elif cmd in ['wait', 'rest']:
            return self._cmd_wait(args)
        elif cmd in ['status', 'stats']:
            return self._cmd_status(args)
        elif cmd in ['inventory', 'inv', 'i']:
            return self._cmd_inventory(args)
        elif cmd in ['time']:
            return self._cmd_time(args)
        elif cmd in ['map', 'm']:
            return self._cmd_map(args)
        elif cmd in ['find', 'search', 'where']:
            return self._cmd_find(args)
        elif cmd in ['district', 'area']:
            return self._cmd_district(args)
        elif cmd in ['help', '?']:
            return self._cmd_help(args)
        else:
            return f"Unknown command: {cmd}. Type 'help' for available commands."

    def _cmd_look(self, args: List[str]) -> str:
        """Look at the current location or a specific thing."""
        if not args:
            # Look at current location
            if hasattr(self.world, 'get_current_location_description'):
                return self.world.get_current_location_description()
            elif self.player and self.world:
                return self.player.look(args)
        else:
            # Look at something specific
            if self.player:
                return self.player.look(args)
        return "You look around but see nothing."

    def _cmd_go(self, args: List[str]) -> str:
        """Move to a different location."""
        if not args:
            return "Go where? Specify a direction (n/s/e/w) or location name."
        destination = ' '.join(args)
        if hasattr(self.world, 'move_player'):
            return self.world.move_player(destination)
        elif self.player:
            return self.player.go(destination)
        return "You cannot move right now."

    def _cmd_enter(self, args: List[str]) -> str:
        """Enter a building."""
        if not args:
            return "Enter where? Specify a building name."
        destination = "enter " + ' '.join(args)
        if hasattr(self.world, 'move_player'):
            return self.world.move_player(destination)
        return "You cannot enter that."

    def _cmd_map(self, args: List[str]) -> str:
        """Show a map of the area."""
        if hasattr(self.world, 'get_local_map'):
            if args and args[0] == 'city':
                return self.world.get_city_overview()
            return self.world.get_local_map()
        return "No map available."

    def _cmd_find(self, args: List[str]) -> str:
        """Find a location."""
        if not args:
            return "Find what? Specify a place name or type (e.g., 'tavern', 'blacksmith')."
        query = ' '.join(args)
        if hasattr(self.world, 'find_location'):
            return self.world.find_location(query)
        return f"Cannot search for '{query}'."

    def _cmd_district(self, args: List[str]) -> str:
        """Get information about the current or specified district."""
        district_id = ' '.join(args) if args else None
        if hasattr(self.world, 'get_district_info'):
            return self.world.get_district_info(district_id)
        return "No district information available."

    def _cmd_talk(self, args: List[str]) -> str:
        """Talk to an NPC."""
        if not args:
            return "Talk to whom?"
        if self.player:
            return self.player.talk(' '.join(args))
        return "There's no one to talk to."

    def _cmd_buy(self, args: List[str]) -> str:
        """Buy an item."""
        if not args:
            return "Buy what?"
        if self.player:
            return self.player.buy(' '.join(args))
        return "You cannot buy anything here."

    def _cmd_sell(self, args: List[str]) -> str:
        """Sell an item."""
        if not args:
            return "Sell what?"
        if self.player:
            return self.player.sell(' '.join(args))
        return "You cannot sell anything here."

    def _cmd_wait(self, args: List[str]) -> str:
        """Wait/rest for a period of time."""
        hours = 1
        if args:
            try:
                hours = int(args[0])
            except ValueError:
                pass
        hours = min(max(1, hours), 24)  # Clamp between 1 and 24

        self.update(hours)
        return f"You wait for {hours} hour(s). It is now {self.time.current_time}"

    def _cmd_status(self, args: List[str]) -> str:
        """Show player or game status."""
        if self.player:
            return self.player.get_status_text()
        return str(self.get_status())

    def _cmd_inventory(self, args: List[str]) -> str:
        """Show player inventory."""
        if self.player:
            return self.player.get_inventory_text()
        return "You have nothing."

    def _cmd_time(self, args: List[str]) -> str:
        """Show the current time."""
        return f"It is {self.time.current_time}"

    def _cmd_help(self, args: List[str]) -> str:
        """Show help text."""
        return """
**MOVEMENT**
  n/s/e/w          - Walk in a direction (north, south, east, west)
  go <place>       - Go to a named location or street
  enter <building> - Enter a building
  exit / leave     - Exit current building to the street

**EXPLORATION**
  look [thing]     - Look around or examine something specific
  map              - Show ASCII map of immediate area
  map city         - Show city district overview
  find <place>     - Find a location and get directions
  district         - Get info about current district

**INTERACTION**
  talk <person>    - Talk to someone
  buy <item>       - Purchase an item
  sell <item>      - Sell an item

**CHARACTER**
  status           - Show your status and stats
  inventory (i)    - Show your inventory

**TIME**
  time             - Show the current time
  wait [hours]     - Wait for time to pass (default: 1 hour)

**OTHER**
  help             - Show this help
  save [filename]  - Save the game
  quit             - Exit
"""
