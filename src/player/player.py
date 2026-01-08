"""
Player character management.
Handles player entity, inventory, actions, and UI interaction.
"""

from typing import Dict, Any, List, Optional
from ..core.entity import Entity
from ..core.event import Event, EventTypes


class Player:
    """
    Manages the player character and their interactions with the world.
    """

    def __init__(self, game: 'Game'):
        self.game = game
        self.entity: Optional[Entity] = None
        self._create_player_entity()

    def _create_player_entity(self) -> None:
        """Create the player entity with all components."""
        self.entity = self.game.entities.create('player', 'player')

        from ..components.identity import IdentityComponent
        from ..components.physical import PhysicalComponent, LocationComponent
        from ..components.economic import WealthComponent, InventoryComponent
        from ..components.social import RelationshipComponent, ReputationComponent
        from ..components.stats import StatsComponent, SkillsComponent, CharacterClassComponent
        from ..components.political import FactionMembershipComponent, TitleComponent

        # Identity - will be customized by player
        self.entity.add_component('identity', IdentityComponent(
            name='Adventurer',
            title='',
            gender='male',
            age=25,
            social_class='Commoner',
            occupation='Adventurer',
            description='A wandering adventurer seeking fortune and glory.'
        ))

        # Stats - standard adventurer
        self.entity.add_component('stats', StatsComponent(
            strength=12,
            dexterity=14,
            constitution=13,
            intelligence=10,
            wisdom=11,
            charisma=12,
            level=1,
            hit_points=10,
            max_hit_points=10,
            armor_class=12
        ))

        self.entity.add_component('skills', SkillsComponent())
        self.entity.add_component('class', CharacterClassComponent(
            primary_class='Adventurer',
            background='Wanderer',
            alignment='True Neutral'
        ))

        # Physical
        self.entity.add_component('physical', PhysicalComponent(
            health=100,
            max_health=100
        ))

        self.entity.add_component('location', LocationComponent(
            current_location_id='city_gate'
        ))

        # Economic
        self.entity.add_component('wealth', WealthComponent(
            gold=10,
            silver=5,
            copper=20
        ))

        self.entity.add_component('inventory', InventoryComponent())

        # Social
        self.entity.add_component('relationship', RelationshipComponent())
        self.entity.add_component('reputation', ReputationComponent(
            general_reputation=50,
            notoriety=0
        ))

        # Political
        self.entity.add_component('faction_membership', FactionMembershipComponent())
        self.entity.add_component('title', TitleComponent())

        self.entity.add_tag('player')

    def look(self, args: List[str]) -> str:
        """Look at the current location or a specific thing."""
        location = self.entity.get_component('location')
        if not location or not location.current_location_id:
            return "You are nowhere."

        if not args:
            # Look at current location
            return self.game.world.describe_location(
                location.current_location_id, detailed=True
            )

        # Look at something specific
        target = ' '.join(args).lower()

        # Check for NPCs
        npcs = self.game.world.get_npcs_at(location.current_location_id)
        for npc in npcs:
            identity = npc.get_component('identity')
            if identity:
                if target in identity.name.lower() or target in identity.full_name.lower():
                    return self._describe_npc(npc)

        return f"You don't see any '{target}' here."

    def _describe_npc(self, npc: Entity) -> str:
        """Get a description of an NPC."""
        identity = npc.get_component('identity')
        stats = npc.get_component('stats')
        physical = npc.get_component('physical')
        reputation = npc.get_component('reputation')

        lines = [f"**{identity.full_name}**"]

        # Basic info
        lines.append(f"{identity.race} {identity.gender}, Age {identity.age}")
        lines.append(f"Occupation: {identity.occupation}")
        lines.append(f"Social Class: {identity.social_class}")

        if identity.description:
            lines.append(f"\n{identity.description}")

        # Physical appearance
        if physical:
            health_pct = (physical.health / physical.max_health) * 100
            if health_pct < 25:
                lines.append("\nThey look severely injured.")
            elif health_pct < 50:
                lines.append("\nThey appear wounded.")
            elif health_pct < 75:
                lines.append("\nThey have some minor injuries.")

        # Reputation hints
        if reputation and reputation.notoriety > 50:
            lines.append("\nYou've heard of this person.")

        # Check relationship
        player_rel = self.entity.get_component('relationship')
        if player_rel:
            rel = player_rel.relationships.get(npc.id)
            if rel:
                if rel.is_friendly:
                    lines.append("\nThey seem friendly toward you.")
                elif rel.is_hostile:
                    lines.append("\nThey regard you with hostility.")

        return '\n'.join(lines)

    def go(self, destination: str) -> str:
        """Move to a different location."""
        location = self.entity.get_component('location')
        if not location or not location.current_location_id:
            return "You are nowhere and cannot move."

        current_loc = self.game.world.get_location(location.current_location_id)
        if not current_loc:
            return "You are in an unknown place."

        # Find the destination
        destination_lower = destination.lower()
        target_loc = None

        for loc_id in current_loc.connected_to:
            loc = self.game.world.get_location(loc_id)
            if loc and destination_lower in loc.name.lower():
                target_loc = loc
                break

        if not target_loc:
            # List available destinations
            available = [self.game.world.get_location(lid).name
                        for lid in current_loc.connected_to
                        if self.game.world.get_location(lid)]
            return f"You can't go to '{destination}'. Available: {', '.join(available)}"

        # Move the player
        old_loc = location.current_location_id
        self.game.world.move_entity(self.entity.id, target_loc.id)

        # Emit event
        self.game.event_bus.emit_simple(
            EventTypes.PLAYER_ENTERED_LOCATION,
            source_id=self.entity.id,
            old_location_id=old_loc,
            new_location_id=target_loc.id
        )

        # Advance time slightly for travel
        self.game.update(1)

        return f"You travel to {target_loc.name}.\n\n" + \
               self.game.world.describe_location(target_loc.id)

    def talk(self, target_name: str) -> str:
        """Talk to an NPC."""
        location = self.entity.get_component('location')
        if not location:
            return "You are nowhere."

        # Find the NPC
        npcs = self.game.world.get_npcs_at(location.current_location_id)
        target_npc = None

        for npc in npcs:
            identity = npc.get_component('identity')
            if identity:
                if target_name.lower() in identity.name.lower() or \
                   target_name.lower() in identity.full_name.lower():
                    target_npc = npc
                    break

        if not target_npc:
            return f"There's no one called '{target_name}' here."

        return self._conversation(target_npc)

    def _conversation(self, npc: Entity) -> str:
        """Have a conversation with an NPC."""
        identity = npc.get_component('identity')
        ai = npc.get_component('ai')
        reputation = npc.get_component('reputation')
        player_rel = self.entity.get_component('relationship')

        # Get relationship
        disposition = 0
        if player_rel:
            rel = player_rel.get_relationship(npc.id)
            disposition = rel.disposition

        # Generate greeting based on disposition and occupation
        greetings = {
            'guard': [
                "Move along, citizen.",
                "Keep your nose clean.",
                "What brings you here?"
            ],
            'merchant': [
                "Welcome! Looking to buy or sell?",
                "I have the finest wares!",
                "What can I get for you today?"
            ],
            'innkeeper': [
                "Welcome, traveler! Need a room or a drink?",
                "What'll it be?",
                "Make yourself at home!"
            ],
            'noble': [
                "What is it?",
                "Speak quickly, I'm busy.",
                "You may address me."
            ],
            'priest': [
                "Blessings upon you, child.",
                "How may I guide you?",
                "The Light welcomes all."
            ],
            'beggar': [
                "Spare a coin for the poor?",
                "Anything helps, friend.",
                "The gods bless the generous."
            ]
        }

        import random
        occ = identity.occupation.lower()
        greeting_pool = greetings.get(occ, ["Hello.", "What do you want?", "Yes?"])

        if disposition > 25:
            greeting_pool = [
                f"Ah, {self.entity.get_component('identity').name}! Good to see you!",
                "Friend! What brings you here?",
                "Always a pleasure!"
            ]
        elif disposition < -25:
            greeting_pool = [
                "What do YOU want?",
                "Go away.",
                "*glares*"
            ]

        greeting = random.choice(greeting_pool)

        # Update relationship slightly
        if player_rel:
            player_rel.modify_relationship(npc.id, trust=1, affection=1)
            player_rel.get_relationship(npc.id).last_interaction_day = \
                self.game.time.current_time.total_days

        # Emit event
        self.game.event_bus.emit_simple(
            EventTypes.PLAYER_SPOKE,
            source_id=self.entity.id,
            target_id=npc.id
        )

        lines = [f"**{identity.full_name}** says:"]
        lines.append(f'"{greeting}"')

        # Add hints about what they might know
        if ai and ai.memories:
            lines.append("\n(They seem to know something...)")

        # Show relationship status
        if disposition > 50:
            lines.append("\n(They consider you a friend)")
        elif disposition < -50:
            lines.append("\n(They clearly dislike you)")

        return '\n'.join(lines)

    def buy(self, item_name: str) -> str:
        """Buy an item from a merchant."""
        location = self.entity.get_component('location')
        if not location:
            return "You are nowhere."

        # Find a merchant at the location
        npcs = self.game.world.get_npcs_at(location.current_location_id)
        merchant = None

        for npc in npcs:
            identity = npc.get_component('identity')
            if identity and identity.social_class in ['Merchant', 'Artisan']:
                merchant = npc
                break

        if not merchant:
            return "There's no one selling things here."

        # Check if merchant has the item
        merchant_inv = merchant.get_component('inventory')
        player_wealth = self.entity.get_component('wealth')
        player_inv = self.entity.get_component('inventory')

        if not merchant_inv or not player_wealth or not player_inv:
            return "Cannot complete transaction."

        # Find item in merchant's inventory
        for item in merchant_inv.items.values():
            if item_name.lower() in item.name.lower():
                price = item.base_value

                if not player_wealth.can_afford(price):
                    return f"You cannot afford {item.name} ({price} copper)."

                # Execute trade
                player_wealth.spend(price)
                removed = merchant_inv.remove_item(item.item_id, 1)
                if removed:
                    player_inv.add_item(removed)

                    # Emit event
                    self.game.event_bus.emit_simple(
                        EventTypes.PLAYER_TRADED,
                        source_id=self.entity.id,
                        target_id=merchant.id,
                        item_id=item.item_id,
                        price=price,
                        action='buy'
                    )

                    return f"You bought {item.name} for {price} copper."

        return f"'{item_name}' is not available for purchase."

    def sell(self, item_name: str) -> str:
        """Sell an item to a merchant."""
        location = self.entity.get_component('location')
        if not location:
            return "You are nowhere."

        # Find a merchant
        npcs = self.game.world.get_npcs_at(location.current_location_id)
        merchant = None

        for npc in npcs:
            identity = npc.get_component('identity')
            if identity and identity.social_class in ['Merchant', 'Artisan']:
                merchant = npc
                break

        if not merchant:
            return "There's no one buying things here."

        merchant_wealth = merchant.get_component('wealth')
        player_inv = self.entity.get_component('inventory')
        player_wealth = self.entity.get_component('wealth')

        if not merchant_wealth or not player_inv or not player_wealth:
            return "Cannot complete transaction."

        # Find item in player inventory
        for item in player_inv.items.values():
            if item_name.lower() in item.name.lower():
                price = item.base_value // 2  # Merchants buy at half price

                if not merchant_wealth.can_afford(price):
                    return f"The merchant cannot afford to buy your {item.name}."

                removed = player_inv.remove_item(item.item_id, 1)
                if removed:
                    player_wealth.copper += price

                    # Emit event
                    self.game.event_bus.emit_simple(
                        EventTypes.PLAYER_TRADED,
                        source_id=self.entity.id,
                        target_id=merchant.id,
                        item_id=item.item_id,
                        price=price,
                        action='sell'
                    )

                    return f"You sold {item.name} for {price} copper."

        return f"You don't have '{item_name}' to sell."

    def get_status_text(self) -> str:
        """Get the player's status as formatted text."""
        identity = self.entity.get_component('identity')
        stats = self.entity.get_component('stats')
        physical = self.entity.get_component('physical')
        wealth = self.entity.get_component('wealth')
        reputation = self.entity.get_component('reputation')

        lines = [f"**{identity.full_name}**"]
        lines.append(f"{identity.race} {identity.occupation}, Level {stats.level}")
        lines.append("")

        # Stats
        lines.append(f"HP: {stats.hit_points}/{stats.max_hit_points} | AC: {stats.armor_class}")
        lines.append(f"STR: {stats.strength:2d} ({stats.strength_mod:+d}) | "
                    f"DEX: {stats.dexterity:2d} ({stats.dexterity_mod:+d}) | "
                    f"CON: {stats.constitution:2d} ({stats.constitution_mod:+d})")
        lines.append(f"INT: {stats.intelligence:2d} ({stats.intelligence_mod:+d}) | "
                    f"WIS: {stats.wisdom:2d} ({stats.wisdom_mod:+d}) | "
                    f"CHA: {stats.charisma:2d} ({stats.charisma_mod:+d})")
        lines.append("")

        # Wealth
        lines.append(f"Gold: {wealth.gold} | Silver: {wealth.silver} | Copper: {wealth.copper}")

        # Reputation
        lines.append(f"Reputation: {reputation.general_reputation}/100 | "
                    f"Notoriety: {reputation.notoriety}/100")

        return '\n'.join(lines)

    def get_inventory_text(self) -> str:
        """Get the player's inventory as formatted text."""
        inventory = self.entity.get_component('inventory')

        if not inventory.items:
            return "Your inventory is empty."

        lines = ["**Inventory:**"]
        for item in inventory.items.values():
            lines.append(f"  - {item.name} x{item.quantity} (value: {item.base_value}c)")

        lines.append(f"\nWeight: {inventory.current_weight:.1f}/{inventory.max_weight}")

        return '\n'.join(lines)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize player state."""
        return {
            'entity_id': self.entity.id
        }
