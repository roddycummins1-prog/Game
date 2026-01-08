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

    def initialize(self, city_name: str = "Ravenholm") -> None:
        """
        Initialize a new game with all subsystems.
        Call this to start a fresh game.
        """
        self.city_name = city_name

        # Import and initialize subsystems
        from ..systems.economy import EconomySystem
        from ..systems.politics import PoliticsSystem
        from ..systems.social import SocialSystem
        from ..world.world import World
        from ..player.player import Player

        self.economy = EconomySystem(self)
        self.politics = PoliticsSystem(self)
        self.social = SocialSystem(self)
        self.world = World(self)
        self.player = Player(self)

        # Generate the initial city
        self.world.generate_city(city_name)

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
        elif cmd in ['go', 'move', 'walk']:
            return self._cmd_go(args)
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
        elif cmd in ['help', '?']:
            return self._cmd_help(args)
        else:
            return f"Unknown command: {cmd}. Type 'help' for available commands."

    def _cmd_look(self, args: List[str]) -> str:
        """Look at the current location or a specific thing."""
        if self.player and self.world:
            return self.player.look(args)
        return "You look around but see nothing."

    def _cmd_go(self, args: List[str]) -> str:
        """Move to a different location."""
        if not args:
            return "Go where? Specify a direction or location."
        if self.player:
            return self.player.go(' '.join(args))
        return "You cannot move right now."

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
Available Commands:
  look [thing]     - Look around or at something specific
  go <place>       - Move to a location
  talk <person>    - Talk to someone
  buy <item>       - Purchase an item
  sell <item>      - Sell an item
  wait [hours]     - Wait for time to pass
  status           - Show your status
  inventory        - Show your inventory
  time             - Show the current time
  help             - Show this help
"""
