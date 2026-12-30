"""Place units and a creature's current position.

His build order of 30 December 2026 puts these first, because the location press stands on them: a
city and a building are units with identifiers, and a creature's current position carries its layer,
the time it was last updated and its source.

What is not decided, and is not invented here:

- the layer. docs/life-plan-design.md carries the row "تعريف طبقات العالم" as undecided with its owner
  UNASSIGNED, so a position writes the layer as unknown with that reason, exactly as
  engine/creature.py does, and the caller passes the row's status and owner in. The reason string is
  imported from that module rather than copied, so the two cannot drift apart.
- the geometry. No coordinate, no polygon and no distance is recorded, because none is decided. A
  place is known by its identifier and by the unit that contains it.
- the building kinds. No closed list is invented: a building carries the kind it was given and the
  source that names it, and a kind without a source is refused.

An old place is not a current place. A place written once, at entry, is where a creature entered the
game; the current position is the last one recorded, and the press reads that. A creature with no
recorded position cannot be found, and that is a refusal rather than a default.

Findability itself is PROVISIONAL. "A creature is findable while it has a recorded position" stands in
for a creature registry the tree does not have yet, and it is not a world rule: its only meaning is that
a creature without a position cannot own a file, and its only replacement is a creature registry. The
constants below carry that limit, so a later change has to name what it is replacing.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional

from engine.creature import LAYER_ROW_REASON, LayerDefinition
from engine.visibility import undecided_for

NO_LAYER_RECORDED = "مفيش طبقة مسجلة للموضع"

# Findability, and the limit on it. See the module docstring: provisional, and replaceable only by a
# creature registry.
FINDABILITY = "provisional_position_stand_in"
FINDABILITY_IS_NOT_A_WORLD_RULE = True
FINDABILITY_REPLACED_ONLY_BY = "creature_registry"
FINDABILITY_MEANS = "a creature with no recorded position cannot own a file"


class PlaceError(ValueError):
    """A place unit, a position or a move that breaks its own contract."""


def tick_number(value, what):
    """The world's clock is a tick number, so a time is one. A boolean is not one."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise PlaceError(f"{what} لازم يكون رقم تكة صحيح مش سالب")
    return value


def resolve_layer(layer_definition: LayerDefinition,
                  layer: Optional[str]) -> tuple[Optional[str], str, Optional[str]]:
    """The layer, its status, and the reason it has none: the same rule as a biography entry."""
    if layer_definition.decided:
        if layer:
            return layer, "recorded", None
        return None, "unknown", NO_LAYER_RECORDED
    return None, "unknown", LAYER_ROW_REASON


@dataclass(frozen=True)
class City:
    """A city unit: an identifier, and the state it is in."""

    id: str
    state: str
    name: Optional[str] = None
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if not str(self.id).strip():
            raise PlaceError("مدينة بلا معرّف مرفوضة")
        if not str(self.state).strip():
            raise PlaceError("مدينة بلا دولة مرفوضة")
        object.__setattr__(self, "visibility", undecided_for(self))


@dataclass(frozen=True)
class Building:
    """A building unit: an identifier, the city it stands in, and its kind with its source."""

    id: str
    city: str
    kind: str
    kind_source: str
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if not str(self.id).strip():
            raise PlaceError("مبنى بلا معرّف مرفوض")
        if not str(self.city).strip():
            raise PlaceError("مبنى بلا مدينة مرفوض")
        if not str(self.kind).strip():
            raise PlaceError("مبنى بلا نوع مرفوض")
        if not str(self.kind_source).strip():
            raise PlaceError("نوع المبنى بلا مصدر مرفوض")
        object.__setattr__(self, "visibility", undecided_for(self))


class Places:
    """The place units that exist, each with the unit that contains it."""

    def __init__(self) -> None:
        self._cities: dict[str, City] = {}
        self._buildings: dict[str, Building] = {}

    def add_city(self, city: City) -> City:
        if city.id in self._cities:
            raise PlaceError(f"المدينة «{city.id}» مسجلة بالفعل")
        self._cities[city.id] = city
        return city

    def add_building(self, building: Building) -> Building:
        if building.id in self._buildings:
            raise PlaceError(f"المبنى «{building.id}» مسجل بالفعل")
        if building.city not in self._cities:
            raise PlaceError(f"المبنى «{building.id}» في مدينة مش مسجلة: «{building.city}»")
        self._buildings[building.id] = building
        return building

    def city(self, ident: str) -> City:
        if ident not in self._cities:
            raise PlaceError(f"المدينة «{ident}» مش مسجلة")
        return self._cities[ident]

    def building(self, ident: str) -> Building:
        if ident not in self._buildings:
            raise PlaceError(f"المبنى «{ident}» مش مسجل")
        return self._buildings[ident]

    def in_city(self, city_id: str) -> tuple[str, ...]:
        return tuple(b.id for b in self._buildings.values() if b.city == city_id)

    def resolve(self, ident: str) -> tuple[str, str]:
        """What a place identifier is: a city or a building. Nothing else is a place."""
        if ident in self._buildings:
            return "building", ident
        if ident in self._cities:
            return "city", ident
        raise PlaceError(f"المكان «{ident}» مش مدينة ولا مبنى مسجل")


@dataclass(frozen=True)
class Position:
    """Where a creature is now: the place, the layer, the tick it was recorded at, and the source."""

    creature: str
    city: str
    building: Optional[str]
    layer: Optional[str]
    layer_status: str
    layer_reason: Optional[str]
    updated_at: int
    source: str
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "visibility", undecided_for(self))

    @property
    def place(self) -> str:
        """The finest place the position names: the building when there is one, else the city."""
        return self.building or self.city


class Positions:
    """The current position of every placed creature, and the record of how it moved."""

    def __init__(self, places: Places) -> None:
        self.places = places
        self._history: dict[str, list[Position]] = {}

    def move(self, creature: str, city: str, building: Optional[str],
             layer_definition: LayerDefinition, tick: int, source: str,
             layer: Optional[str] = None) -> Position:
        """Record where a creature is now. The source is what says so, and it is required."""
        if not str(creature).strip():
            raise PlaceError("موضع لمخلوق بلا معرّف مرفوض")
        self.places.city(city)
        if building is not None:
            recorded = self.places.building(building)
            if recorded.city != city:
                raise PlaceError(
                    f"المبنى «{building}» مش في المدينة «{city}»، هو في «{recorded.city}»")
        tick_number(tick, "وقت الموضع")
        if not str(source).strip():
            raise PlaceError("موضع بلا مصدر مرفوض: مين اللي قال إن المخلوق هنا")
        current = self._current_or_none(creature)
        if current is not None and current.city == city and current.building == building:
            raise PlaceError("الحركة دي مش حركة: المخلوق في نفس المكان")
        layer, status, reason = resolve_layer(layer_definition, layer)
        position = Position(creature=creature, city=city, building=building, layer=layer,
                            layer_status=status, layer_reason=reason, updated_at=tick,
                            source=source)
        self._history.setdefault(creature, []).append(position)
        return position

    def _current_or_none(self, creature: str) -> Optional[Position]:
        history = self._history.get(creature)
        return history[-1] if history else None

    def placed(self, creature: str) -> bool:
        return bool(self._history.get(creature))

    def current(self, creature: str) -> Position:
        """The last position recorded. A creature with none cannot be found, and that is a refusal."""
        current = self._current_or_none(creature)
        if current is None:
            raise PlaceError(f"المخلوق «{creature}» مش موجود في اللعبة: مفيش موضع مسجل له")
        return current

    def history(self, creature: str) -> tuple[Position, ...]:
        return tuple(self._history.get(creature, ()))

    def moved_since(self, creature: str, tick: int) -> bool:
        """True when a position was recorded after that tick, so the creature has moved since."""
        current = self.current(creature)
        return current.updated_at > tick
