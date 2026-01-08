#!/usr/bin/env python3
"""
Medieval City Simulation - A DnD-style game with a fully simulated city.

Run this file to start the game:
    python main.py

Commands:
    new [city_name]  - Start a new game
    load [filename]  - Load a saved game
    save [filename]  - Save the current game
    quit             - Exit the game

In-game commands:
    look [thing]     - Look around or at something
    go <place>       - Travel to a connected location
    talk <person>    - Talk to an NPC
    buy <item>       - Buy an item
    sell <item>      - Sell an item
    wait [hours]     - Wait for time to pass
    status           - Show your status
    inventory        - Show your inventory
    time             - Show the current time
    map              - Show nearby locations
    factions         - Show faction standings
    laws             - Show city laws
    economy          - Show economic status
    help             - Show available commands
"""

import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.core.game import Game


class GameCLI:
    """Command-line interface for the game."""

    def __init__(self):
        self.game = Game()
        self.running = True

    def print_header(self) -> None:
        """Print the game header."""
        print("\n" + "=" * 60)
        print("    MEDIEVAL CITY SIMULATION")
        print("    A DnD-Style Adventure in a Living World")
        print("=" * 60)
        print("\nType 'new' to start a new game, 'load' to load a save,")
        print("or 'help' for available commands.\n")

    def print_help(self) -> None:
        """Print help text."""
        print("""
=== MAIN MENU COMMANDS ===
  new [city_name]  - Start a new game (default: Ravenholm)
  load [filename]  - Load a saved game
  quit / exit      - Exit the game

=== IN-GAME COMMANDS ===
  look [target]    - Look around or at something specific
  go <location>    - Travel to a connected location
  talk <person>    - Talk to an NPC
  buy <item>       - Buy an item from a merchant
  sell <item>      - Sell an item to a merchant
  wait [hours]     - Wait for time to pass (default: 1 hour)
  status           - Show your character status
  inventory / inv  - Show your inventory
  time             - Show the current game time

=== INFORMATION COMMANDS ===
  map              - Show nearby locations
  factions         - Show city factions and standings
  laws             - Show city laws
  economy          - Show economic status
  politics         - Show political status

=== GAME COMMANDS ===
  save [filename]  - Save the current game
  help / ?         - Show this help
  quit / exit      - Return to main menu / Exit game
""")

    def run(self) -> None:
        """Main game loop."""
        self.print_header()

        while self.running:
            try:
                # Get input
                if self.game.running:
                    # Get location info for prompt
                    loc_name = self._get_current_location_name()
                    time_str = self.game.time.current_time.format_time()
                    prompt = f"\n[{time_str}] {loc_name}> "
                else:
                    prompt = "\n> "

                user_input = input(prompt).strip()

                if not user_input:
                    continue

                # Process command
                result = self.process_command(user_input)
                if result:
                    print(result)

            except KeyboardInterrupt:
                print("\n\nUse 'quit' to exit the game.")
            except EOFError:
                self.running = False

        print("\nFarewell, adventurer!")

    def _get_current_location_name(self) -> str:
        """Get the name of the player's current location."""
        if not self.game.world:
            return "Unknown"

        # For new complete world system
        if hasattr(self.game.world, 'player_context') and self.game.world.player_context:
            ctx = self.game.world.player_context
            if ctx.building_id:
                building = self.game.world.city_map.buildings.get(ctx.building_id)
                if building:
                    if ctx.room_id:
                        room = building.rooms.get(ctx.room_id)
                        return f"{building.name} - {room.name}" if room else building.name
                    return building.name
            elif ctx.current_street:
                street = self.game.world.city_map.streets.get(ctx.current_street)
                if street:
                    return street.name
            return "City Streets"

        # Fallback for old world system
        if hasattr(self.game.world, 'get_location'):
            location = self.game.player.entity.get_component('location')
            if location and location.current_location_id:
                loc = self.game.world.get_location(location.current_location_id)
                if loc:
                    return loc.name

        return "Unknown"

    def process_command(self, command: str) -> str:
        """Process a command and return the result."""
        parts = command.lower().split()
        cmd = parts[0]
        args = parts[1:]

        # Meta commands
        if cmd in ['quit', 'exit']:
            if self.game.running:
                return self._cmd_quit_game(args)
            else:
                self.running = False
                return ""

        if cmd == 'help' or cmd == '?':
            self.print_help()
            return ""

        if cmd == 'new':
            return self._cmd_new_game(args)

        if cmd == 'load':
            return self._cmd_load_game(args)

        if cmd == 'save':
            return self._cmd_save_game(args)

        # In-game commands
        if not self.game.running:
            return "No game in progress. Type 'new' to start a new game."

        # Extended commands
        if cmd == 'map':
            return self._cmd_map(args)
        if cmd == 'factions':
            return self._cmd_factions(args)
        if cmd == 'laws':
            return self._cmd_laws(args)
        if cmd == 'economy':
            return self._cmd_economy(args)
        if cmd == 'politics':
            return self._cmd_politics(args)

        # Pass to game's command processor
        return self.game.process_command(command)

    def _cmd_new_game(self, args: list) -> str:
        """Start a new game."""
        city_name = ' '.join(args) if args else 'Ravenholm'

        print(f"\nGenerating the city of {city_name}...")

        try:
            self.game.initialize(city_name, use_full_city=True)

            # Get stats
            npc_count = len(self.game.entities.get_by_type('npc'))
            faction_count = len(self.game.entities.get_by_type('faction'))

            # Get building/street count from new world system
            if hasattr(self.game.world, 'city_map'):
                building_count = len(self.game.world.city_map.buildings)
                street_count = len(self.game.world.city_map.streets)
                district_count = len(self.game.world.city_map.districts)
            else:
                building_count = len(getattr(self.game.world, 'locations', {}))
                street_count = 0
                district_count = 0

            law_count = len(self.game.politics.laws) if self.game.politics else 0

            # Get starting location description
            if hasattr(self.game.world, 'get_current_location_description'):
                start_desc = self.game.world.get_current_location_description()
            else:
                start_desc = "You stand at the city gates."

            return f"""
{'=' * 60}
Welcome to {city_name}!
{'=' * 60}

You are an adventurer who has just arrived at the city gates.
A bustling medieval city awaits you, full of opportunity and danger.

**The City of {city_name}:**
  • {district_count} districts
  • {street_count} named streets
  • {building_count} buildings (each with detailed interiors)
  • {npc_count} inhabitants with unique personalities
  • {law_count} laws in effect
  • {faction_count} factions vying for power

{start_desc}

Type 'help' for a list of commands.
Type 'map' to see your surroundings.
"""
        except Exception as e:
            import traceback
            traceback.print_exc()
            return f"Error starting game: {e}"

    def _cmd_load_game(self, args: list) -> str:
        """Load a saved game."""
        filename = args[0] if args else 'savegame.json'
        if not filename.endswith('.json'):
            filename += '.json'

        filepath = os.path.join('saves', filename)

        if not os.path.exists(filepath):
            return f"Save file not found: {filepath}"

        if self.game.load(filepath):
            return f"Game loaded from {filepath}"
        else:
            return "Failed to load game."

    def _cmd_save_game(self, args: list) -> str:
        """Save the current game."""
        if not self.game.running:
            return "No game to save."

        filename = args[0] if args else 'savegame.json'
        if not filename.endswith('.json'):
            filename += '.json'

        filepath = os.path.join('saves', filename)

        if self.game.save(filepath):
            return f"Game saved to {filepath}"
        else:
            return "Failed to save game."

    def _cmd_quit_game(self, args: list) -> str:
        """Quit the current game."""
        self.game.running = False
        return "Game ended. You can start a new game with 'new' or exit with 'quit'."

    def _cmd_map(self, args: list) -> str:
        """Show the map of nearby locations."""
        # Use game's map command which handles both world systems
        return self.game.process_command('map ' + ' '.join(args))

    def _cmd_factions(self, args: list) -> str:
        """Show faction information."""
        factions = self.game.entities.get_by_type('faction')

        if not factions:
            return "There are no major factions in the city."

        lines = ["**City Factions:**\n"]

        for faction in factions:
            identity = faction.get_component('identity')
            fc = faction.get_component('faction')

            if identity and fc:
                lines.append(f"  **{identity.name}** ({fc.faction_type})")
                lines.append(f"    Influence: {fc.influence}/100 | "
                           f"Wealth: {fc.wealth}g | Members: {len(fc.member_ids)}")

                # Show player standing
                player_rep = self.game.player.entity.get_component('reputation')
                if player_rep:
                    standing = player_rep.get_faction_standing(faction.id)
                    lines.append(f"    Your standing: {standing.rank} ({standing.standing})")

                lines.append("")

        return '\n'.join(lines)

    def _cmd_laws(self, args: list) -> str:
        """Show city laws."""
        if not self.game.politics:
            return "No political system active."

        active_laws = [l for l in self.game.politics.laws.values() if l.active]

        if not active_laws:
            return "There are no laws in this city."

        lines = ["**City Laws:**\n"]

        for law in active_laws:
            lines.append(f"  **{law.name}** ({law.category})")
            lines.append(f"    {law.description}")
            if law.penalty:
                lines.append(f"    Penalty: {law.penalty}")
            lines.append("")

        return '\n'.join(lines)

    def _cmd_economy(self, args: list) -> str:
        """Show economic status."""
        if not self.game.economy:
            return "No economic system active."

        summary = self.game.economy.get_market_summary()

        lines = ["**Economic Status:**\n"]
        lines.append(f"  City Treasury: {summary['treasury']} copper")
        lines.append(f"  Tax Rate: {summary['tax_rate'] * 100:.0f}%")
        lines.append(f"  Inflation: {summary['inflation']:.2f}x")
        lines.append(f"  Total GDP: {summary['gdp']} copper")
        lines.append(f"\n**Sample Prices:**")

        for resource_id, price in list(summary['prices'].items())[:8]:
            resource = self.game.economy.resources.get(resource_id)
            if resource:
                lines.append(f"  {resource.name}: {price} copper")

        return '\n'.join(lines)

    def _cmd_politics(self, args: list) -> str:
        """Show political status."""
        if not self.game.politics:
            return "No political system active."

        summary = self.game.politics.get_political_summary()

        lines = ["**Political Status:**\n"]
        lines.append(f"  Government: {summary['government']}")
        lines.append(f"  Stability: {summary['stability']}/100")
        lines.append(f"  Unrest: {summary['unrest']}/100")
        lines.append(f"  Corruption: {summary['corruption']}/100")
        lines.append(f"\n**Offices:**")

        for office_id, office in self.game.politics.offices.items():
            holder_name = "Vacant"
            if office.current_holder_id:
                holder = self.game.entities.get(office.current_holder_id)
                if holder:
                    identity = holder.get_component('identity')
                    if identity:
                        holder_name = identity.full_name

            lines.append(f"  {office.name}: {holder_name}")

        return '\n'.join(lines)


def main():
    """Main entry point."""
    cli = GameCLI()
    cli.run()


if __name__ == '__main__':
    main()
