"""Construction, the technology catalogue, influence zones, colonies, and power.

The rules this module holds are the owner's (task of 30 December 2026):

- building factories, airports and all the technology that exists is possible;
- a technology being in the world's catalogue does not mean every city or creature can build it now;
- building needs a site, resources, labour, expertise, build time and operation, and no cost,
  duration or resource quantity is invented before there is a plan, a source and a denominator;
- factories and airports are examples, not a closed list: the catalogue takes additions from a
  declared source and does not claim to hold "all the technology that exists" without a source and
  a declared time bound;
- every creature has a zone of influence;
- any creature that can own resources can build and have colonies;
- the right is general, but the actual execution belongs to whoever proves its power and can build,
  keep and operate what it built;
- the power measure follows the capabilities the creature actually has and changes when they change;
  no single numeric weight for power is invented, and any unapproved numeric aggregation stays a gap;
- the zone is dynamic: it grows and shrinks with ownership, control, construction, colonies and the
  ability to keep them;
- it is not settled whether colonies stay inside the same layer and world or can cross into another
  layer, so that is not decided here.

So this module has no default cost, no default duration and no weight: every requirement arrives with
its value, its source and its status, and a requirement that is not provided refuses the build by
name instead of letting it succeed silently.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Sequence

REQUIREMENTS = ("site", "resources", "labour", "expertise", "build_time", "operation")

BUILD_REFUSAL = "البناء مرفوض: ناقص "
CROSS_LAYER_PERMISSION_REQUIRED = "المستعمرة عبر طبقة تانية محتاجة إذن عبور مسجل"
COMPLETENESS_REFUSAL = "الاكتمال مش بيتعلن من غير مصدر وحدود زمنية"

# Control modes for a layer's cities, and the floor the owner's decision states: one city is not
# enough. Two is the smallest count that satisfies "one is not enough"; anything above it is not
# stated, so the floor is recorded with its source instead of being widened here.
CONTROL_MODES = ("unify", "occupy")
MINIMUM_CITIES = 2
MINIMUM_CITIES_SOURCE = "delegated"


class WorksError(ValueError):
    """A project, a catalogue entry or a capability that breaks its own contract."""


@dataclass(frozen=True)
class Technology:
    id: str
    name: str
    source: str


class Catalogue:
    """Technology entries, each with a declared source; no claim of completeness without one."""

    def __init__(self) -> None:
        self._entries: dict[str, Technology] = {}
        self._complete: Optional[dict] = None

    @property
    def entries(self) -> tuple[Technology, ...]:
        return tuple(self._entries.values())

    def add(self, technology: Technology) -> None:
        if not str(technology.id).strip():
            raise WorksError("مدخل تكنولوجيا بلا معرّف مرفوض")
        if not str(technology.source).strip():
            raise WorksError("كتالوج التكنولوجيا بيرفض مدخل من غير مصدر معلن")
        if technology.id in self._entries:
            raise WorksError(f"المدخل «{technology.id}» موجود بالفعل")
        self._entries[technology.id] = technology

    def get(self, technology_id: str) -> Technology:
        if technology_id not in self._entries:
            raise WorksError(f"المدخل «{technology_id}» مش في الكتالوج")
        return self._entries[technology_id]

    def completeness(self) -> dict:
        if self._complete is None:
            return {"claims_complete": False, "denominator": None,
                    "status": "no_source_no_time_bound"}
        return {"claims_complete": True, "denominator": None,
                "status": "declared_with_source_and_time_bound",
                "source": self._complete["source"], "time_bound": self._complete["time_bound"]}

    def declare_complete(self, source: str, time_bound: str) -> None:
        if not str(source).strip() or not str(time_bound).strip():
            raise WorksError(COMPLETENESS_REFUSAL)
        self._complete = {"source": source, "time_bound": time_bound}


@dataclass(frozen=True)
class Requirement:
    """One necessary condition of a build: its value, its source, and whether it is provided."""

    value: object
    source: Optional[str] = None
    status: str = "provided"

    @property
    def provided(self) -> bool:
        return (self.status == "provided" and self.value is not None
                and bool(str(self.source or "").strip()))


@dataclass
class ConstructionProject:
    id: str
    owner: str
    technology: str
    requirements: dict[str, Requirement] = field(default_factory=dict)
    state: str = "planned"

    def missing(self) -> tuple[str, ...]:
        missing = []
        for name in REQUIREMENTS:
            requirement = self.requirements.get(name)
            if requirement is None or not requirement.provided:
                missing.append(name)
        return tuple(missing)

    def start(self, catalogue: "Catalogue" = None) -> str:
        if self.state != "planned":
            raise WorksError(f"المشروع مش في حالة التخطيط، حالته «{self.state}»")
        if catalogue is not None:
            catalogue.get(self.technology)
        missing = self.missing()
        if missing:
            raise WorksError(BUILD_REFUSAL + ", ".join(missing))
        self.state = "building"
        return self.state

    def complete(self) -> str:
        if self.state != "building":
            raise WorksError(f"المشروع مش تحت البناء، حالته «{self.state}»")
        self.state = "complete"
        return self.state


@dataclass
class InfluenceZone:
    """A zone that grows and shrinks, with the cause of every move recorded."""

    owner: str
    cells: set[str] = field(default_factory=set)
    history: list[dict] = field(default_factory=list)

    @property
    def size(self) -> int:
        return len(self.cells)

    def _require_cause(self, cause: str) -> None:
        if not str(cause).strip():
            raise WorksError("حركة في منطقة النفوذ بلا سبب مسجل مرفوضة")

    def extend(self, cells: Sequence[str], cause: str) -> None:
        self._require_cause(cause)
        added = tuple(cell for cell in cells if cell not in self.cells)
        self.cells.update(added)
        self.history.append({"action": "extend", "cells": added, "cause": cause})

    def shrink(self, cells: Sequence[str], cause: str) -> None:
        self._require_cause(cause)
        removed = tuple(cell for cell in cells if cell in self.cells)
        self.cells.difference_update(removed)
        self.history.append({"action": "shrink", "cells": removed, "cause": cause})


@dataclass
class Colony:
    """A colony grows its owner's zone when it stands, not when it is declared."""

    id: str
    owner: str
    layer: str
    owner_layer: str
    site: str
    zone: InfluenceZone
    state: str = "planned"

    def declare(self) -> str:
        self.state = "declared"
        return self.state

    def scope(self) -> dict:
        if self.layer == self.owner_layer:
            return {"crosses_layer": False, "status": "same_layer"}
        return {"crosses_layer": True, "status": "cross_layer"}

    def stand(self, project: ConstructionProject,
              permission: "CrossingPermission" = None) -> str:
        if self.state != "declared":
            raise WorksError(f"المستعمرة مش معلنة، حالتها «{self.state}»")
        if self.scope()["status"] == "cross_layer":
            if permission is None or not permission.valid:
                raise WorksError(CROSS_LAYER_PERMISSION_REQUIRED)
        if project.state != "complete":
            raise WorksError("المستعمرة مش بتقوم قبل ما مشروعها يخلص")
        self.state = "standing"
        self.zone.extend((self.site,), cause="colony_standing")
        return self.state


@dataclass(frozen=True)
class CrossingPermission:
    """A recorded permission to cross into another layer; without a source and evidence it is none."""

    source: str
    scope: str = "cross_layer"
    evidence: tuple[str, ...] = ()

    @property
    def valid(self) -> bool:
        return bool(str(self.source).strip()) and bool(tuple(self.evidence))


@dataclass
class LayerControl:
    """A layer's owner inside the game: actual control of its cities, which falls with control.

    The owner's decision: ownership is actual control of the layer's cities by unification or
    occupation, it falls with the loss of control, and one city is not enough. The in-game owner is
    not the inventory row's owner, and the owner is held accountable too.
    """

    layer: str
    cities: dict[str, dict] = field(default_factory=dict)
    owner: Optional[str] = None
    _lost: bool = False

    def take(self, city: str, mode: str, source: str) -> None:
        if mode not in CONTROL_MODES:
            raise WorksError(f"طريقة السيطرة «{mode}» مش من التوحيد ولا الاحتلال")
        if not str(source).strip():
            raise WorksError("سيطرة على مدينة بلا مصدر مسجل مرفوضة")
        if not str(city).strip():
            raise WorksError("مدينة بلا معرّف مرفوضة")
        self.cities[city] = {"mode": mode, "source": source}

    def lose(self, city: str, cause: str) -> None:
        if city not in self.cities:
            raise WorksError(f"المدينة «{city}» مش تحت السيطرة")
        if not str(cause).strip():
            raise WorksError("فقد سيطرة بلا سبب مسجل مرفوض")
        del self.cities[city]
        if self.owner is not None and len(self.cities) < MINIMUM_CITIES:
            self.owner = None
            self._lost = True

    def claim(self, owner: str, inventory_owner: str = "UNASSIGNED") -> dict:
        if not str(owner).strip():
            raise WorksError("ملكية طبقة بلا مالك مرفوضة")
        if len(self.cities) < MINIMUM_CITIES:
            return {"layer": self.layer, "owner": None, "cities": len(self.cities),
                    "status": "insufficient", "minimum_cities": MINIMUM_CITIES,
                    "minimum_source": MINIMUM_CITIES_SOURCE,
                    "inventory_row_owner": inventory_owner, "accountable": True}
        self.owner = owner
        self._lost = False
        return {"layer": self.layer, "owner": owner, "cities": len(self.cities),
                "status": "controlled", "minimum_cities": MINIMUM_CITIES,
                "minimum_source": MINIMUM_CITIES_SOURCE,
                "inventory_row_owner": inventory_owner, "accountable": True}

    def ownership(self) -> dict:
        if self.owner is not None:
            status = "controlled"
        elif self._lost:
            status = "lost"
        elif len(self.cities) < MINIMUM_CITIES:
            status = "insufficient"
        else:
            status = "unclaimed"
        return {"layer": self.layer, "owner": self.owner, "cities": len(self.cities),
                "status": status}


@dataclass(frozen=True)
class Capability:
    """One capability a creature actually holds, with the source that records it."""

    id: str
    kind: str
    source: str


@dataclass(frozen=True)
class PowerReading:
    """The power measure: the capability set itself, with no invented numeric weight.

    A single number needs approved weights, and none are approved, so scalar stays None with its
    status. What the reading can say without weights is dominance: one set contains another.
    """

    creature_id: str
    capabilities: tuple[str, ...]
    scalar: None = None
    scalar_status: str = "undecided_weights"

    def dominates(self, other: "PowerReading") -> bool:
        return set(self.capabilities) > set(other.capabilities)


class CapabilitySnapshot:
    """A traceable snapshot of the capabilities a creature holds, in acquisition order."""

    def __init__(self, creature_id: str) -> None:
        if not creature_id:
            raise WorksError("لقطة إمكانيات بلا مخلوق مالهاش مالك")
        self.creature_id = creature_id
        self._capabilities: dict[str, Capability] = {}

    def acquire(self, capability: Capability) -> None:
        if not str(capability.id).strip():
            raise WorksError("إمكانية بلا معرّف مرفوضة")
        if not str(capability.source).strip():
            raise WorksError("إمكانية بلا مصدر مرفوضة: القوة بتتتبع من مصدرها")
        self._capabilities[capability.id] = capability

    def lose(self, capability_id: str) -> None:
        if capability_id not in self._capabilities:
            raise WorksError(f"الإمكانية «{capability_id}» مش موجودة عشان تتشال")
        del self._capabilities[capability_id]

    def held(self) -> tuple[str, ...]:
        return tuple(self._capabilities)

    def power(self) -> PowerReading:
        return PowerReading(creature_id=self.creature_id, capabilities=self.held())
