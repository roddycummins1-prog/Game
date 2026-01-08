"""
Economic Simulation System.
Handles production, trade, markets, and wealth distribution.
"""

from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum
import random

from ..core.event import Event, EventBus, EventTypes


class ResourceCategory(Enum):
    """Categories of economic resources."""
    RAW = "raw"           # Raw materials (ore, timber, grain)
    PROCESSED = "processed"  # Processed goods (iron, lumber, flour)
    FINISHED = "finished"    # Finished products (swords, furniture, bread)
    LUXURY = "luxury"        # Luxury goods (jewelry, fine wine, silk)
    SERVICE = "service"      # Services (healing, entertainment, education)


@dataclass
class Resource:
    """Definition of a tradeable resource."""
    id: str
    name: str
    category: str
    base_price: int  # In copper
    weight: float
    decay_rate: float = 0.0  # Per day, for perishables
    is_essential: bool = False  # Food, basic clothing
    production_inputs: Dict[str, int] = field(default_factory=dict)  # Resource ID: amount needed


@dataclass
class MarketListing:
    """A listing in the market."""
    resource_id: str
    seller_id: str
    quantity: int
    price_per_unit: int  # In copper
    quality: str = "common"
    days_listed: int = 0


class EconomySystem:
    """
    Manages the city's economy including:
    - Resource production and consumption
    - Market prices based on supply/demand
    - Trade between entities
    - Tax collection and distribution
    - Economic events
    """

    def __init__(self, game: 'Game'):
        self.game = game
        self.event_bus = game.event_bus

        # Resource definitions
        self.resources: Dict[str, Resource] = {}
        self._init_resources()

        # Market state
        self.market_listings: List[MarketListing] = []
        self.price_history: Dict[str, List[int]] = {}  # Resource ID: [prices]
        self.supply_levels: Dict[str, int] = {}
        self.demand_levels: Dict[str, int] = {}

        # Economic state
        self.city_treasury: int = 10000  # In copper
        self.tax_rate: float = 0.1  # 10% tax
        self.total_gdp: int = 0
        self.inflation_rate: float = 1.0

        # Register event handlers
        self._setup_events()

    def _init_resources(self) -> None:
        """Initialize the resource definitions."""
        resources = [
            # Raw materials
            Resource("grain", "Grain", "raw", 5, 1.0, 0.1, True),
            Resource("ore", "Iron Ore", "raw", 20, 5.0),
            Resource("timber", "Timber", "raw", 15, 10.0),
            Resource("wool", "Wool", "raw", 10, 0.5),
            Resource("leather_raw", "Raw Leather", "raw", 12, 1.0),
            Resource("clay", "Clay", "raw", 5, 3.0),
            Resource("stone", "Stone", "raw", 8, 15.0),
            Resource("herbs", "Medicinal Herbs", "raw", 25, 0.1, 0.2),

            # Processed materials
            Resource("iron", "Iron Ingot", "processed", 50, 2.0,
                     production_inputs={"ore": 3}),
            Resource("lumber", "Lumber", "processed", 25, 5.0,
                     production_inputs={"timber": 2}),
            Resource("flour", "Flour", "processed", 10, 0.5, 0.05, True,
                     production_inputs={"grain": 2}),
            Resource("leather", "Leather", "processed", 30, 0.5,
                     production_inputs={"leather_raw": 2}),
            Resource("cloth", "Cloth", "processed", 20, 0.3,
                     production_inputs={"wool": 3}),
            Resource("bricks", "Bricks", "processed", 15, 8.0,
                     production_inputs={"clay": 4}),

            # Finished goods
            Resource("bread", "Bread", "finished", 3, 0.2, 0.3, True,
                     production_inputs={"flour": 1}),
            Resource("sword", "Iron Sword", "finished", 200, 3.0,
                     production_inputs={"iron": 2, "leather": 1}),
            Resource("armor", "Iron Armor", "finished", 500, 15.0,
                     production_inputs={"iron": 5, "leather": 3}),
            Resource("furniture", "Furniture", "finished", 100, 20.0,
                     production_inputs={"lumber": 3}),
            Resource("clothing", "Clothing", "finished", 40, 0.5, is_essential=True,
                     production_inputs={"cloth": 2}),
            Resource("pottery", "Pottery", "finished", 15, 1.0,
                     production_inputs={"clay": 2}),
            Resource("medicine", "Medicine", "finished", 50, 0.1,
                     production_inputs={"herbs": 3}),
            Resource("ale", "Ale", "finished", 8, 1.0,
                     production_inputs={"grain": 2}),

            # Luxury goods
            Resource("jewelry", "Jewelry", "luxury", 500, 0.1),
            Resource("fine_wine", "Fine Wine", "luxury", 100, 1.0),
            Resource("silk", "Silk Clothing", "luxury", 300, 0.3,
                     production_inputs={"cloth": 1}),  # Simplified
            Resource("art", "Artwork", "luxury", 250, 5.0),

            # Services (represented as resources)
            Resource("healing", "Healing Service", "service", 50, 0.0),
            Resource("education", "Education", "service", 100, 0.0),
            Resource("entertainment", "Entertainment", "service", 20, 0.0),
            Resource("lodging", "Lodging", "service", 15, 0.0),
        ]

        for resource in resources:
            self.resources[resource.id] = resource
            self.supply_levels[resource.id] = 100
            self.demand_levels[resource.id] = 100
            self.price_history[resource.id] = [resource.base_price]

    def _setup_events(self) -> None:
        """Set up event handlers."""
        self.event_bus.subscribe(EventTypes.DAY_PASSED, self._on_day_passed)
        self.event_bus.subscribe(EventTypes.WEEK_PASSED, self._on_week_passed)
        self.event_bus.subscribe(EventTypes.MONTH_PASSED, self._on_month_passed)
        self.event_bus.subscribe(EventTypes.SEASON_CHANGED, self._on_season_changed)

    def _on_day_passed(self, event: Event) -> None:
        """Daily economic updates."""
        self._update_prices()
        self._process_production()
        self._decay_perishables()
        self._age_market_listings()

    def _on_week_passed(self, event: Event) -> None:
        """Weekly economic updates."""
        self._pay_wages()
        self._collect_rents()

    def _on_month_passed(self, event: Event) -> None:
        """Monthly economic updates."""
        self._collect_taxes()
        self._economic_events()

    def _on_season_changed(self, event: Event) -> None:
        """Seasonal economic impacts."""
        season = event.get('new_season')
        self._apply_seasonal_modifiers(season)

    def get_current_price(self, resource_id: str) -> int:
        """Get the current market price for a resource."""
        if resource_id not in self.resources:
            return 0

        resource = self.resources[resource_id]
        base = resource.base_price

        # Supply/demand modifier
        supply = max(1, self.supply_levels.get(resource_id, 100))
        demand = max(1, self.demand_levels.get(resource_id, 100))
        sd_modifier = demand / supply

        # Apply inflation
        price = int(base * sd_modifier * self.inflation_rate)

        # Clamp to reasonable bounds
        return max(1, min(price, base * 10))

    def _update_prices(self) -> None:
        """Update all resource prices based on supply/demand."""
        for resource_id in self.resources:
            price = self.get_current_price(resource_id)
            history = self.price_history[resource_id]
            history.append(price)
            if len(history) > 30:  # Keep 30 days of history
                history.pop(0)

    def _process_production(self) -> None:
        """Process daily production for all businesses."""
        businesses = self.game.entities.get_with_component('business')

        for entity in businesses:
            business = entity.get_component('business')
            if not business or not business.is_open:
                continue

            # Produce goods
            for product_id in business.produces:
                self._try_produce(entity, product_id)

    def _try_produce(self, entity: 'Entity', product_id: str) -> bool:
        """Try to produce a product if inputs are available."""
        if product_id not in self.resources:
            return False

        resource = self.resources[product_id]
        inventory = entity.get_component('inventory')
        if not inventory:
            return False

        # Check if all inputs are available
        for input_id, amount in resource.production_inputs.items():
            if not inventory.has_item(input_id, amount):
                return False

        # Consume inputs and produce output
        for input_id, amount in resource.production_inputs.items():
            inventory.remove_item(input_id, amount)

        from ..components.economic import InventoryItem
        item = InventoryItem(
            product_id, resource.name, 1,
            self.get_current_price(product_id),
            resource.weight, resource.category
        )
        inventory.add_item(item)

        # Emit production event
        self.event_bus.emit_simple(
            EventTypes.GOODS_PRODUCED,
            source_id=entity.id,
            resource_id=product_id,
            quantity=1
        )

        # Update supply
        self.supply_levels[product_id] = self.supply_levels.get(product_id, 100) + 1

        return True

    def _decay_perishables(self) -> None:
        """Handle decay of perishable goods."""
        for resource_id, resource in self.resources.items():
            if resource.decay_rate > 0:
                # Reduce supply based on decay
                current = self.supply_levels.get(resource_id, 100)
                decay = int(current * resource.decay_rate)
                self.supply_levels[resource_id] = max(0, current - decay)

    def _age_market_listings(self) -> None:
        """Age market listings and remove old ones."""
        for listing in self.market_listings:
            listing.days_listed += 1

        # Remove listings older than 30 days
        self.market_listings = [
            l for l in self.market_listings if l.days_listed < 30
        ]

    def _pay_wages(self) -> None:
        """Pay weekly wages to all employed NPCs."""
        npcs = self.game.entities.get_by_type('npc')

        for npc in npcs:
            wealth = npc.get_component('wealth')
            identity = npc.get_component('identity')
            if not wealth or not identity:
                continue

            # Base wage by social class
            wage_table = {
                'Noble': 100,  # Gold per week
                'Merchant': 50,
                'Artisan': 20,
                'Commoner': 5,
                'Peasant': 2,
                'Beggar': 0,
            }

            wage = wage_table.get(identity.social_class, 5) * 100  # Convert to copper
            wealth.copper += wage % 10
            wealth.silver += (wage // 10) % 10
            wealth.gold += wage // 100

    def _collect_rents(self) -> None:
        """Collect rent from building tenants."""
        buildings = self.game.entities.get_by_type('building')

        for building in buildings:
            bldg = building.get_component('building')
            if not bldg or not bldg.owner_id:
                continue

            # Get owner
            owner = self.game.entities.get(bldg.owner_id)
            if not owner:
                continue

            owner_wealth = owner.get_component('wealth')
            if not owner_wealth:
                continue

            # Calculate rent (simplified)
            rent = bldg.monthly_upkeep * 4  # Weekly
            owner_wealth.copper += rent

    def _collect_taxes(self) -> None:
        """Collect monthly taxes."""
        total_collected = 0

        # Tax businesses
        businesses = self.game.entities.get_with_component('business')
        for entity in businesses:
            wealth = entity.get_component('wealth')
            if wealth:
                tax = int(wealth.total_liquid * self.tax_rate)
                if wealth.spend(tax):
                    total_collected += tax

        # Tax wealthy individuals
        npcs = self.game.entities.get_by_type('npc')
        for npc in npcs:
            wealth = npc.get_component('wealth')
            identity = npc.get_component('identity')
            if wealth and identity:
                if identity.social_class in ['Noble', 'Merchant']:
                    tax = int(wealth.total_liquid * self.tax_rate)
                    if wealth.spend(tax):
                        total_collected += tax

        self.city_treasury += total_collected

        self.event_bus.emit_simple(
            EventTypes.TAX_COLLECTED,
            amount=total_collected,
            treasury=self.city_treasury
        )

    def _economic_events(self) -> None:
        """Generate random economic events."""
        events = [
            ('trade_boom', 0.1),
            ('trade_bust', 0.1),
            ('shortage', 0.15),
            ('surplus', 0.15),
        ]

        for event_type, chance in events:
            if random.random() < chance:
                self._trigger_economic_event(event_type)

    def _trigger_economic_event(self, event_type: str) -> None:
        """Trigger a specific economic event."""
        if event_type == 'trade_boom':
            self.inflation_rate *= 1.1
        elif event_type == 'trade_bust':
            self.inflation_rate *= 0.9
        elif event_type == 'shortage':
            # Random resource becomes scarce
            resource_id = random.choice(list(self.resources.keys()))
            self.supply_levels[resource_id] = max(10, self.supply_levels.get(resource_id, 100) // 2)
        elif event_type == 'surplus':
            # Random resource becomes abundant
            resource_id = random.choice(list(self.resources.keys()))
            self.supply_levels[resource_id] = self.supply_levels.get(resource_id, 100) * 2

    def _apply_seasonal_modifiers(self, season: str) -> None:
        """Apply seasonal modifiers to the economy."""
        if season == 'Winter':
            # Less agricultural production
            for resource_id in ['grain', 'herbs', 'wool']:
                self.supply_levels[resource_id] = int(self.supply_levels.get(resource_id, 100) * 0.5)
            # Higher demand for food and heating
            self.demand_levels['bread'] = int(self.demand_levels.get('bread', 100) * 1.5)
            self.demand_levels['timber'] = int(self.demand_levels.get('timber', 100) * 1.5)

        elif season == 'Summer':
            # Good agricultural production
            for resource_id in ['grain', 'herbs']:
                self.supply_levels[resource_id] = int(self.supply_levels.get(resource_id, 100) * 1.5)

        elif season == 'Autumn':
            # Harvest time
            self.supply_levels['grain'] = int(self.supply_levels.get('grain', 100) * 2)

    def execute_trade(self, buyer_id: str, seller_id: str,
                      resource_id: str, quantity: int, price: int) -> bool:
        """Execute a trade between two entities."""
        buyer = self.game.entities.get(buyer_id)
        seller = self.game.entities.get(seller_id)

        if not buyer or not seller:
            return False

        buyer_wealth = buyer.get_component('wealth')
        seller_wealth = seller.get_component('wealth')
        seller_inv = seller.get_component('inventory')
        buyer_inv = buyer.get_component('inventory')

        if not all([buyer_wealth, seller_wealth, seller_inv, buyer_inv]):
            return False

        total_cost = price * quantity

        # Check buyer can afford
        if not buyer_wealth.can_afford(total_cost):
            return False

        # Check seller has goods
        if not seller_inv.has_item(resource_id, quantity):
            return False

        # Execute trade
        buyer_wealth.spend(total_cost)
        seller_wealth.copper += total_cost

        item = seller_inv.remove_item(resource_id, quantity)
        if item:
            buyer_inv.add_item(item)

        # Emit trade event
        self.event_bus.emit_simple(
            EventTypes.TRADE_COMPLETED,
            buyer_id=buyer_id,
            seller_id=seller_id,
            resource_id=resource_id,
            quantity=quantity,
            price=total_cost
        )

        # Update GDP
        self.total_gdp += total_cost

        return True

    def get_market_summary(self) -> Dict[str, Any]:
        """Get a summary of the market state."""
        return {
            'treasury': self.city_treasury,
            'tax_rate': self.tax_rate,
            'inflation': self.inflation_rate,
            'gdp': self.total_gdp,
            'listings': len(self.market_listings),
            'prices': {
                rid: self.get_current_price(rid)
                for rid in list(self.resources.keys())[:10]
            }
        }

    def update(self) -> List[str]:
        """Called by the main game loop. Returns list of economic events."""
        return []  # Events are handled through the event system

    def to_dict(self) -> Dict[str, Any]:
        """Serialize economy state."""
        return {
            'city_treasury': self.city_treasury,
            'tax_rate': self.tax_rate,
            'total_gdp': self.total_gdp,
            'inflation_rate': self.inflation_rate,
            'supply_levels': self.supply_levels.copy(),
            'demand_levels': self.demand_levels.copy(),
            'price_history': {k: v.copy() for k, v in self.price_history.items()},
            'market_listings': [
                {
                    'resource_id': l.resource_id,
                    'seller_id': l.seller_id,
                    'quantity': l.quantity,
                    'price_per_unit': l.price_per_unit,
                    'quality': l.quality,
                    'days_listed': l.days_listed
                }
                for l in self.market_listings
            ]
        }
