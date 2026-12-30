"""The named layer, and the creature record it holds.

His answer of 30 December 2026 settles what a creature record is for: **the named layer only**. The rest of
humanity exists inside weighted generations with no individual records. Being in the world is not a record:
an unnamed human has a computational existence inside its generation, and no individual identifier, no
individual word or decision attributed to it. So this module records named creatures and nothing else, and
it does not become a record per human.

What that answers, and how it is written here:

- **the reconciliation.** docs/life-plan-design.md line 14 says there is no object per human. This module
  keeps that line: no record per human, a record per named creature. `RECONCILIATION` states it in the tree.
- **the container is not a creature.** `NamedLayer` is a container record and an index of creatures, with a
  world, a source and a tick. It is not a creature and never counts as one.
- **types are two, from the entry path only.** `TYPES = ("human", "ai")`. Any other type is refused, because
  it has no source, and nothing is filled in by inference.
- **role is separate from type.** A messenger or an angel is a role on an existing creature, with its own
  source, and it creates neither a second creature nor a new type.
- **creation sources are a declared set.** `CREATION_SOURCES = ("entry", "displacement", "promotion")`. Any
  other source, a birth inside a named family included, needs explicit declaration before it is used, and
  the refusal says so by name.
- **one factory, a tick and a reason.** `NamedLayer.create` is the only way a creature comes to be, and it
  refuses without a tick and a reason.
- **promotion happens before the event.** `PROMOTION_ORDER` states the order: the light record with its
  source, tick and reason, then its pair, then the word or act. `every_event_actor_is_named` is the check
  that no individual event names an actor the named layer does not hold, so no creature is invented
  retroactively to cover an old event.
- **identity is written unknown, not filled.** Name, sex, birth tick, world of birth and layer of birth are
  each an `IdentityField` with a status: recorded, or unknown with its reason. The rules for them are not
  decided, so they are written as unknown rather than guessed.
- **class is not class-layer.** The layer of birth is an `IdentityField` and carries an unknown with its
  reason while the layer row is undecided. No class field is added, because no source for one exists.
- **dependents move by a relation, current_state does not move.** `Support` is the household-role relation
  between two named creatures, and it is what the dependents row needs. A creature record carrying identity
  alone moves nothing: the current_state row needs per-creature values with a source for each, and none is
  added here.

The identifier's form is a build decision, reversible by name: `ID_FORM` says what an identifier looks like
and `ID_FORM_IS_A_BUILD_DECISION` is true, so changing it means changing a named thing.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional

from engine.places import PlaceError, tick_number
from engine.visibility import undecided_for

RECONCILIATION = "no record per human, a record per named creature"
RECONCILIATION_SOURCE = "docs/life-plan-design.md line 14, and his answer of 30 December 2026"

TYPES = ("human", "ai")
TYPE_SOURCE = "the entry path: a human enters by invitation or login, and every human entry displaces an AI"

CREATION_SOURCES = ("entry", "displacement", "promotion")
NEEDS_DECLARATION = ("birth_in_named_family",)

PROMOTION_ORDER = ("the light creature record with its source, its tick and its promotion reason",
                   "its pair",
                   "the word or the act")
PROMOTION_ORDER_IS_A_RULE = True

CREATION_PATHS = ("enter", "displace", "promote")
PATH_SOURCES = {"enter": "entry", "displace": "displacement", "promote": "promotion"}

ID_FORM = "named:<world>:<counter>"
ID_FORM_IS_A_BUILD_DECISION = True

IDENTITY_FIELDS = ("name", "sex", "birth_tick", "world_of_birth", "layer_of_birth")
RECORDED = "recorded"
UNKNOWN = "unknown"


class NamedLayerError(ValueError):
    """A named-layer record that breaks its own contract."""


@dataclass(frozen=True)
class IdentityField:
    """One identity value: recorded, or unknown with the reason it is not."""

    name: str
    value: object = None
    status: str = UNKNOWN
    reason: Optional[str] = None
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if self.name not in IDENTITY_FIELDS:
            raise NamedLayerError(f"حقل هوية «{self.name}» مش من الحقول المعلنة")
        if self.status not in (RECORDED, UNKNOWN):
            raise NamedLayerError(f"حالة الحقل «{self.status}» مش من الحالتين")
        if self.status == RECORDED and self.value is None:
            raise NamedLayerError("حقل مقروء بقيمة فاضية: التناقض مرفوض")
        if self.status == UNKNOWN:
            if self.value is not None:
                raise NamedLayerError("حقل مجهول بقيمة: التناقض مرفوض")
            if not str(self.reason or "").strip():
                raise NamedLayerError("حقل مجهول بلا سبب مرفوض: ليه مش مسجل")
        object.__setattr__(self, "visibility", undecided_for(self))


@dataclass(frozen=True)
class Creature:
    """A named creature: light record, its type, its role, its creation and its identity."""

    id: str
    type: str
    creation_source: str
    created_at: int
    reason: str
    identity: tuple[IdentityField, ...]
    role: Optional[str] = None
    role_source: Optional[str] = None
    household: Optional[str] = None
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if not str(self.id).strip():
            raise NamedLayerError("مخلوق مسمّى بلا معرّف مرفوض")
        if self.type not in TYPES:
            raise NamedLayerError(
                f"النوع «{self.type}» مش من النوعين المعلنين، ومصدره مش موجود فمش بيتخترع")
        if self.creation_source not in CREATION_SOURCES:
            if self.creation_source in NEEDS_DECLARATION:
                raise NamedLayerError(
                    f"المصدر «{self.creation_source}» محتاج إعلان صريح قبل ما يستخدم")
            raise NamedLayerError(f"مصدر خلق «{self.creation_source}» مش من المجموعة المعلنة")
        try:
            tick_number(self.created_at, "وقت الخلق")
        except PlaceError as error:
            raise NamedLayerError(str(error))
        if not str(self.reason).strip():
            raise NamedLayerError("خلق بلا سبب مسجل مرفوض")
        if self.role is not None and not str(self.role_source or "").strip():
            raise NamedLayerError("دور بلا مصدر مرفوض: الدور مش بيدخل النوع")
        names = [one.name for one in self.identity]
        if sorted(names) != sorted(IDENTITY_FIELDS):
            raise NamedLayerError("الهوية لازم تكتب كل حقل: مقروء، أو مجهول بسبب")
        object.__setattr__(self, "visibility", undecided_for(self))


@dataclass(frozen=True)
class Support:
    """The household-role relation between two named creatures: who supports whom, since when."""

    provider: str
    dependent: str
    source: str
    since_tick: int
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if not str(self.provider).strip() or not str(self.dependent).strip():
            raise NamedLayerError("دعم بلا طرفين مرفوض")
        if self.provider == self.dependent:
            raise NamedLayerError("دعم النفس مش علاقة بين مخلوقين")
        if not str(self.source).strip():
            raise NamedLayerError("دعم بلا مصدر مرفوض")
        try:
            tick_number(self.since_tick, "بداية الدعم")
        except PlaceError as error:
            raise NamedLayerError(str(error))
        object.__setattr__(self, "visibility", undecided_for(self))


@dataclass(frozen=True)
class NamedLayer:
    """The container and index: a world, a source, a tick, and the creatures it holds."""

    id: str
    world: str
    source: str
    created_at: int
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if not str(self.id).strip():
            raise NamedLayerError("طبقة مسمّاة بلا معرّف مرفوضة")
        if not str(self.world).strip():
            raise NamedLayerError("طبقة مسمّاة بلا عالم مرفوضة")
        if not str(self.source).strip():
            raise NamedLayerError("طبقة مسمّاة بلا مصدر مرفوضة")
        object.__setattr__(self, "visibility", undecided_for(self))


class NamedCreatures:
    """The named layer's index, the one factory, and the checks that keep the order."""

    def __init__(self, layer: NamedLayer) -> None:
        self.layer = layer
        self._creatures: dict[str, Creature] = {}
        self._support: list[Support] = []
        self._counter = 0

    def next_id(self) -> str:
        """The identifier's form is a build decision, and it is the only place it is made."""
        self._counter += 1
        return ID_FORM.replace("<world>", self.layer.world).replace("<counter>",
                                                                   str(self._counter))

    def create(self, ident: str, type: str, creation_source: str, created_at: int,
               reason: str, identity: tuple[IdentityField, ...],
               role: Optional[str] = None, role_source: Optional[str] = None,
               household: Optional[str] = None) -> Creature:
        if ident in self._creatures:
            raise NamedLayerError(f"المخلوق «{ident}» مسجل بالفعل")
        creature = Creature(id=ident, type=type, creation_source=creation_source,
                            created_at=created_at, reason=reason, identity=tuple(identity),
                            role=role, role_source=role_source, household=household)
        self._creatures[ident] = creature
        return creature

    def enter(self, ident: str, created_at: int, reason: str,
              identity: tuple[IdentityField, ...], role: Optional[str] = None,
              role_source: Optional[str] = None, household: Optional[str] = None) -> Creature:
        """A human enters: the first of the three creation paths, and it goes through the factory."""
        return self.create(ident=ident, type="human", creation_source="entry",
                           created_at=created_at, reason=reason, identity=identity,
                           role=role, role_source=role_source, household=household)

    def displace(self, ident: str, created_at: int, reason: str,
                 identity: tuple[IdentityField, ...], role: Optional[str] = None,
                 role_source: Optional[str] = None, household: Optional[str] = None) -> Creature:
        """The AI a human entry displaces: the second path, and it goes through the same factory."""
        return self.create(ident=ident, type="ai", creation_source="displacement",
                           created_at=created_at, reason=reason, identity=identity,
                           role=role, role_source=role_source, household=household)

    def promote(self, ident: str, type: str, created_at: int, reason: str,
                identity: tuple[IdentityField, ...], role: Optional[str] = None,
                role_source: Optional[str] = None, household: Optional[str] = None) -> Creature:
        """A creature becomes named: the third path, and it goes through the same factory."""
        return self.create(ident=ident, type=type, creation_source="promotion",
                           created_at=created_at, reason=reason, identity=identity,
                           role=role, role_source=role_source, household=household)

    def support(self, provider: str, dependent: str, source: str, since_tick: int) -> Support:
        self.creature(provider)
        self.creature(dependent)
        relation = Support(provider=provider, dependent=dependent, source=source,
                           since_tick=since_tick)
        self._support.append(relation)
        return relation

    def creature(self, ident: str) -> Creature:
        if ident not in self._creatures:
            raise NamedLayerError(f"المخلوق «{ident}» مش في الطبقة المسمّاة")
        return self._creatures[ident]

    def named(self, ident: str) -> bool:
        return ident in self._creatures

    def all(self) -> tuple[Creature, ...]:
        return tuple(self._creatures.values())

    def dependents(self, provider: str) -> tuple[str, ...]:
        return tuple(one.dependent for one in self._support if one.provider == provider)

    def every_event_actor_is_named(self, events) -> bool:
        """No individual event names an actor the named layer does not hold."""
        for event in events.all():
            if not self.named(event.actor):
                return False
        return True


def factory_measurement(engine_dir: Optional[str] = None) -> dict:
    """Measure the three creation paths and direct construction from the source, not from memory.

    Three denominators, each counted on its own:
    - the declared creation paths, and how many of them reach the factory;
    - the `Creature(...)` constructions in the engine, and how many of them are outside the factory;
    - the constructions outside the factory, which is the number that must be zero.
    """
    import ast
    import os

    here = os.path.dirname(os.path.abspath(__file__))
    engine_dir = engine_dir or here
    constructions, inside_factory, outside = 0, 0, 0
    for name in sorted(os.listdir(engine_dir)):
        if not name.endswith(".py"):
            continue
        path = os.path.join(engine_dir, name)
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=path)
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            called = node.func
            if isinstance(called, ast.Name) and called.id == "Creature":
                constructions += 1
                if path == os.path.abspath(__file__):
                    inside_factory += 1
                else:
                    outside += 1
    paths_calling_factory = []
    with open(os.path.abspath(__file__), encoding="utf-8") as handle:
        module = ast.parse(handle.read(), filename=__file__)
    for node in ast.walk(module):
        if isinstance(node, ast.ClassDef) and node.name == "NamedCreatures":
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and item.name in CREATION_PATHS:
                    calls = [one for one in ast.walk(item)
                             if isinstance(one, ast.Call)
                             and isinstance(one.func, ast.Attribute)
                             and one.func.attr == "create"]
                    if calls:
                        paths_calling_factory.append(item.name)
    return {"paths_declared": len(CREATION_PATHS),
            "paths_calling_factory": len(paths_calling_factory),
            "paths_named": tuple(sorted(paths_calling_factory)),
            "creature_constructions": constructions,
            "constructions_inside_factory": inside_factory,
            "constructions_outside_factory": outside}
