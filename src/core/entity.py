"""
Entity and Component System for the Medieval City Simulation.
Provides a flexible way to compose game objects from reusable components.
"""

from typing import Dict, Any, Optional, Type, List, Set
from dataclasses import dataclass, field
from uuid import uuid4
import json


@dataclass
class Component:
    """Base class for all components."""

    def to_dict(self) -> Dict[str, Any]:
        """Serialize component to dictionary."""
        return {k: v for k, v in self.__dict__.items()}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Component':
        """Deserialize component from dictionary."""
        return cls(**data)


class Entity:
    """
    A game entity composed of various components.
    Entities can be NPCs, buildings, items, factions, etc.
    """

    def __init__(self, entity_id: Optional[str] = None, entity_type: str = "generic"):
        self.id = entity_id or str(uuid4())
        self.entity_type = entity_type
        self._components: Dict[str, Component] = {}
        self._tags: Set[str] = set()
        self.active = True

    def add_component(self, name: str, component: Component) -> 'Entity':
        """Add a component to this entity. Returns self for chaining."""
        self._components[name] = component
        return self

    def get_component(self, name: str) -> Optional[Component]:
        """Get a component by name."""
        return self._components.get(name)

    def has_component(self, name: str) -> bool:
        """Check if entity has a component."""
        return name in self._components

    def remove_component(self, name: str) -> Optional[Component]:
        """Remove and return a component."""
        return self._components.pop(name, None)

    def add_tag(self, tag: str) -> 'Entity':
        """Add a tag to this entity."""
        self._tags.add(tag)
        return self

    def has_tag(self, tag: str) -> bool:
        """Check if entity has a tag."""
        return tag in self._tags

    def remove_tag(self, tag: str) -> None:
        """Remove a tag from this entity."""
        self._tags.discard(tag)

    @property
    def tags(self) -> Set[str]:
        return self._tags.copy()

    @property
    def components(self) -> Dict[str, Component]:
        return self._components.copy()

    def to_dict(self) -> Dict[str, Any]:
        """Serialize entity to dictionary."""
        return {
            'id': self.id,
            'entity_type': self.entity_type,
            'tags': list(self._tags),
            'active': self.active,
            'components': {
                name: {
                    'type': comp.__class__.__name__,
                    'data': comp.to_dict()
                }
                for name, comp in self._components.items()
            }
        }

    def __repr__(self) -> str:
        return f"Entity({self.entity_type}, id={self.id[:8]}..., components={list(self._components.keys())})"


class EntityManager:
    """
    Manages all entities in the game world.
    Provides efficient querying and lifecycle management.
    """

    def __init__(self):
        self._entities: Dict[str, Entity] = {}
        self._by_type: Dict[str, Set[str]] = {}
        self._by_tag: Dict[str, Set[str]] = {}
        self._by_component: Dict[str, Set[str]] = {}

    def create(self, entity_type: str, entity_id: Optional[str] = None) -> Entity:
        """Create and register a new entity."""
        entity = Entity(entity_id, entity_type)
        self.register(entity)
        return entity

    def register(self, entity: Entity) -> None:
        """Register an existing entity with the manager."""
        self._entities[entity.id] = entity

        # Index by type
        if entity.entity_type not in self._by_type:
            self._by_type[entity.entity_type] = set()
        self._by_type[entity.entity_type].add(entity.id)

        # Index by tags
        for tag in entity.tags:
            if tag not in self._by_tag:
                self._by_tag[tag] = set()
            self._by_tag[tag].add(entity.id)

    def unregister(self, entity_id: str) -> Optional[Entity]:
        """Remove an entity from management."""
        entity = self._entities.pop(entity_id, None)
        if entity:
            # Clean up indices
            if entity.entity_type in self._by_type:
                self._by_type[entity.entity_type].discard(entity_id)
            for tag in entity.tags:
                if tag in self._by_tag:
                    self._by_tag[tag].discard(entity_id)
        return entity

    def get(self, entity_id: str) -> Optional[Entity]:
        """Get an entity by ID."""
        return self._entities.get(entity_id)

    def get_by_type(self, entity_type: str) -> List[Entity]:
        """Get all entities of a specific type."""
        ids = self._by_type.get(entity_type, set())
        return [self._entities[eid] for eid in ids if eid in self._entities]

    def get_by_tag(self, tag: str) -> List[Entity]:
        """Get all entities with a specific tag."""
        ids = self._by_tag.get(tag, set())
        return [self._entities[eid] for eid in ids if eid in self._entities]

    def get_with_component(self, component_name: str) -> List[Entity]:
        """Get all entities that have a specific component."""
        return [e for e in self._entities.values() if e.has_component(component_name)]

    def query(self,
              entity_type: Optional[str] = None,
              tags: Optional[List[str]] = None,
              components: Optional[List[str]] = None,
              active_only: bool = True) -> List[Entity]:
        """
        Query entities with multiple filters.
        All conditions must match (AND logic).
        """
        results = list(self._entities.values())

        if active_only:
            results = [e for e in results if e.active]

        if entity_type:
            results = [e for e in results if e.entity_type == entity_type]

        if tags:
            results = [e for e in results if all(e.has_tag(t) for t in tags)]

        if components:
            results = [e for e in results if all(e.has_component(c) for c in components)]

        return results

    def update_tag_index(self, entity: Entity, tag: str, added: bool) -> None:
        """Update the tag index when a tag is added or removed."""
        if added:
            if tag not in self._by_tag:
                self._by_tag[tag] = set()
            self._by_tag[tag].add(entity.id)
        else:
            if tag in self._by_tag:
                self._by_tag[tag].discard(entity.id)

    @property
    def all_entities(self) -> List[Entity]:
        """Get all entities."""
        return list(self._entities.values())

    @property
    def count(self) -> int:
        """Get total entity count."""
        return len(self._entities)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize all entities."""
        return {
            'entities': [e.to_dict() for e in self._entities.values()]
        }
