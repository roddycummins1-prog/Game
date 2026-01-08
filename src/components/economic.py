"""
Economic components for wealth, inventory, and trade.
"""

from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, Tuple
from ..core.entity import Component


@dataclass
class WealthComponent(Component):
    """Tracks an entity's wealth in various currencies."""
    gold: int = 0
    silver: int = 0
    copper: int = 0
    gems: int = 0  # Value in gold equivalent
    property_value: int = 0  # Value of owned buildings/land
    debt: int = 0
    income_daily: int = 0
    expenses_daily: int = 0

    @property
    def total_liquid(self) -> int:
        """Total liquid wealth in copper pieces."""
        return self.gold * 100 + self.silver * 10 + self.copper

    @property
    def total_wealth(self) -> int:
        """Total wealth including property (in copper)."""
        return self.total_liquid + (self.gems * 100) + (self.property_value * 100) - (self.debt * 100)

    def add_gold(self, amount: int) -> None:
        """Add gold coins."""
        self.gold += amount

    def spend(self, copper_amount: int) -> bool:
        """Spend money (in copper). Returns True if successful."""
        if copper_amount > self.total_liquid:
            return False

        # Convert all to copper, subtract, then convert back
        total = self.total_liquid - copper_amount
        self.gold = total // 100
        remaining = total % 100
        self.silver = remaining // 10
        self.copper = remaining % 10
        return True

    def can_afford(self, copper_amount: int) -> bool:
        """Check if can afford an amount (in copper)."""
        return self.total_liquid >= copper_amount

    def to_dict(self) -> Dict[str, Any]:
        return {
            'gold': self.gold,
            'silver': self.silver,
            'copper': self.copper,
            'gems': self.gems,
            'property_value': self.property_value,
            'debt': self.debt,
            'income_daily': self.income_daily,
            'expenses_daily': self.expenses_daily
        }


@dataclass
class InventoryItem:
    """Represents an item in inventory."""
    item_id: str
    name: str
    quantity: int = 1
    base_value: int = 0  # In copper
    weight: float = 0.0
    category: str = "misc"  # weapon, armor, food, material, etc.
    quality: str = "common"  # poor, common, good, excellent, masterwork

    def to_dict(self) -> Dict[str, Any]:
        return {
            'item_id': self.item_id,
            'name': self.name,
            'quantity': self.quantity,
            'base_value': self.base_value,
            'weight': self.weight,
            'category': self.category,
            'quality': self.quality
        }


@dataclass
class InventoryComponent(Component):
    """Tracks items owned by an entity."""
    items: Dict[str, InventoryItem] = field(default_factory=dict)
    max_weight: float = 100.0
    max_slots: int = 20

    @property
    def current_weight(self) -> float:
        return sum(item.weight * item.quantity for item in self.items.values())

    @property
    def is_full(self) -> bool:
        return len(self.items) >= self.max_slots

    @property
    def is_overloaded(self) -> bool:
        return self.current_weight > self.max_weight

    def add_item(self, item: InventoryItem) -> bool:
        """Add an item to inventory."""
        if item.item_id in self.items:
            self.items[item.item_id].quantity += item.quantity
        else:
            if self.is_full:
                return False
            self.items[item.item_id] = item
        return True

    def remove_item(self, item_id: str, quantity: int = 1) -> Optional[InventoryItem]:
        """Remove an item from inventory."""
        if item_id not in self.items:
            return None

        item = self.items[item_id]
        if item.quantity <= quantity:
            del self.items[item_id]
            return item
        else:
            item.quantity -= quantity
            # Return a copy with the removed quantity
            removed = InventoryItem(
                item.item_id, item.name, quantity,
                item.base_value, item.weight, item.category, item.quality
            )
            return removed

    def has_item(self, item_id: str, quantity: int = 1) -> bool:
        """Check if inventory has an item."""
        if item_id not in self.items:
            return False
        return self.items[item_id].quantity >= quantity

    def get_items_by_category(self, category: str) -> List[InventoryItem]:
        """Get all items of a category."""
        return [item for item in self.items.values() if item.category == category]

    def to_dict(self) -> Dict[str, Any]:
        return {
            'items': {k: v.to_dict() for k, v in self.items.items()},
            'max_weight': self.max_weight,
            'max_slots': self.max_slots
        }


@dataclass
class PriceComponent(Component):
    """Component for entities that have prices (goods, services)."""
    base_price: int = 0  # In copper
    current_price: int = 0
    price_modifier: float = 1.0  # Market modifier
    supply: int = 0
    demand: int = 0
    category: str = "misc"
    is_luxury: bool = False
    is_essential: bool = False

    def calculate_price(self) -> int:
        """Calculate current price based on supply/demand."""
        if self.supply <= 0:
            # Scarce item - high price
            modifier = 3.0
        elif self.demand <= 0:
            # No demand - low price
            modifier = 0.5
        else:
            ratio = self.demand / self.supply
            modifier = max(0.5, min(3.0, ratio))

        self.current_price = int(self.base_price * modifier * self.price_modifier)
        return self.current_price

    def to_dict(self) -> Dict[str, Any]:
        return {
            'base_price': self.base_price,
            'current_price': self.current_price,
            'price_modifier': self.price_modifier,
            'supply': self.supply,
            'demand': self.demand,
            'category': self.category,
            'is_luxury': self.is_luxury,
            'is_essential': self.is_essential
        }


@dataclass
class BusinessComponent(Component):
    """Component for business entities (shops, workshops, etc.)."""
    business_type: str = "shop"
    produces: List[str] = field(default_factory=list)  # Item IDs produced
    consumes: List[str] = field(default_factory=list)  # Item IDs consumed
    sells: List[str] = field(default_factory=list)  # Item IDs for sale
    employees: List[str] = field(default_factory=list)  # NPC IDs
    max_employees: int = 3
    production_rate: int = 1  # Per day
    is_open: bool = True
    reputation: int = 50  # 0-100
    profit_margin: float = 0.2  # 20% markup

    def add_employee(self, npc_id: str) -> bool:
        if len(self.employees) >= self.max_employees:
            return False
        if npc_id not in self.employees:
            self.employees.append(npc_id)
        return True

    def remove_employee(self, npc_id: str) -> bool:
        if npc_id in self.employees:
            self.employees.remove(npc_id)
            return True
        return False

    def to_dict(self) -> Dict[str, Any]:
        return {
            'business_type': self.business_type,
            'produces': self.produces.copy(),
            'consumes': self.consumes.copy(),
            'sells': self.sells.copy(),
            'employees': self.employees.copy(),
            'max_employees': self.max_employees,
            'production_rate': self.production_rate,
            'is_open': self.is_open,
            'reputation': self.reputation,
            'profit_margin': self.profit_margin
        }
