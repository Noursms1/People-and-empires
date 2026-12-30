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

TYPE_BY_SOURCE = {"entry": ("human",), "displacement": ("ai",), "promotion": TYPES}
TYPE_BY_SOURCE_IS_A_BUILD_READING = True

# Where the type comes from, recorded with the creation. A promotion carries the type the creature already
# had, and before promotion there is no creature record, so the basis has to be named: an unknown basis
# stops the promotion instead of producing a human or an ai by default.
PATH_BASIS = {"entry": "the entry path", "displacement": "the displacement path"}
TYPE_BASIS_SOURCES = {
    "weighted_human_generation": "the weighted human generation the creature was counted in",
    "ai_sample": "the AI sample the creature was drawn from",
}


def declare_type_basis(name: str, source: str) -> str:
    """Another declared source, added by name and with its own source, never inferred."""
    if not str(name).strip() or not str(source).strip():
        raise NamedLayerError("أساس نوع بلا اسم أو بلا مصدر مرفوض")
    if name in TYPE_BASIS_SOURCES:
        raise NamedLayerError(f"أساس النوع «{name}» معلن بالفعل")
    TYPE_BASIS_SOURCES[name] = source
    return name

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
    type_basis: str
    created_at: int
    reason: str
    identity: tuple[IdentityField, ...]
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
        if not str(self.type_basis).strip():
            raise NamedLayerError("خلق بلا أساس نوع مرفوض: النوع مش بيتخترع")
        try:
            tick_number(self.created_at, "وقت الخلق")
        except PlaceError as error:
            raise NamedLayerError(str(error))
        if not str(self.reason).strip():
            raise NamedLayerError("خلق بلا سبب مسجل مرفوض")
        names = [one.name for one in self.identity]
        if sorted(names) != sorted(IDENTITY_FIELDS):
            raise NamedLayerError("الهوية لازم تكتب كل حقل: مقروء، أو مجهول بسبب")
        object.__setattr__(self, "visibility", undecided_for(self))


SUPPORT_STATES = ("open", "closed", "unknown")

# A role is not a property of a creature: it is an assignment with a start, an end and a source, and a
# creature can hold several at once. The selection criteria for a role have to be written before an
# assignment can be made, and a role whose criteria are still open does not pass on a general source.
ROLE_CRITERIA = {}
ROLE_CRITERIA_NOT_WRITTEN = ("messenger", "angel")
ROLE_CRITERIA_RULE = "a role's selection criteria are written before any assignment; a role with no written criteria is refused, and its name is not invented"


def declare_role_criteria(role: str, source: str) -> str:
    """Write a role's selection criteria, by name and with the source that says so."""
    if not str(role).strip() or not str(source).strip():
        raise NamedLayerError("معايير دور بلا اسم أو بلا مصدر مرفوضة")
    if role in ROLE_CRITERIA:
        raise NamedLayerError(f"معايير الدور «{role}» مكتوبة بالفعل")
    ROLE_CRITERIA[role] = source
    return role


@dataclass(frozen=True)
class RoleAssignment:
    """One role held by one creature: with a start, an end, a source, and the criteria that allowed it."""

    id: str
    creature: str
    role: str
    source: str
    criteria_source: str
    start_tick: int
    ended_tick: Optional[int] = None
    ended_status: str = "open"
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        for name, value in (("id", self.id), ("creature", self.creature), ("role", self.role),
                            ("source", self.source),
                            ("criteria_source", self.criteria_source)):
            if not str(value).strip():
                raise NamedLayerError(f"تكليف دور بلا «{name}» مرفوض")
        if self.role in TYPES:
            raise NamedLayerError(f"«{self.role}» نوع مش دور: النوع مش بيتعاد تسميته دور")
        try:
            tick_number(self.start_tick, "بداية التكليف")
        except PlaceError as error:
            raise NamedLayerError(str(error))
        if self.ended_status not in SUPPORT_STATES:
            raise NamedLayerError(f"حالة انتهاء التكليف «{self.ended_status}» مش من الثلاث")
        if self.ended_status == "closed":
            if self.ended_tick is None:
                raise NamedLayerError("تكليف مقفول بلا وقت انتهاء مرفوض")
            try:
                tick_number(self.ended_tick, "نهاية التكليف")
            except PlaceError as error:
                raise NamedLayerError(str(error))
            if self.ended_tick < self.start_tick:
                raise NamedLayerError("تكليف بينتهي قبل ما يبدأ مرفوض")
        elif self.ended_tick is not None:
            raise NamedLayerError("تكليف مفتوح بوقت انتهاء: التناقض مرفوض")
        object.__setattr__(self, "visibility", undecided_for(self))

    def is_active(self, tick: int) -> bool:
        if self.start_tick > tick:
            return False
        if self.ended_status == "open":
            return True
        if self.ended_status == "closed":
            return self.ended_tick >= tick
        return False

HOUSEHOLD_REF_STATUS = ("recorded", "none", "unknown")


@dataclass(frozen=True)
class HouseholdRef:
    """One side's household, written as a recorded reference, an explicit none, or an unknown.

    This is attribution, not eligibility: it never decides whether a support may exist. It is a snapshot
    of the household at the start of the support, and it is not the creature's current membership, which
    is a different question asked at the tick of the question.
    """

    reference: Optional[str] = None
    status: str = "unknown"
    reason: Optional[str] = None

    def __post_init__(self) -> None:
        if self.status not in HOUSEHOLD_REF_STATUS:
            raise NamedLayerError(f"حالة البيت «{self.status}» مش من الثلاث")
        if self.status == "recorded" and not str(self.reference or "").strip():
            raise NamedLayerError("بيت مسجل بلا مرجع مرفوض")
        if self.status == "recorded" and self.reason is not None:
            raise NamedLayerError("بيت مسجل بسبب: التناقض مرفوض")
        if self.status != "recorded" and self.reference is not None:
            raise NamedLayerError("بيت مش مسجل بمرجع: التناقض مرفوض")
        if self.status == "unknown" and not str(self.reason or "").strip():
            raise NamedLayerError("بيت مجهول بلا سبب مرفوض: ليه مش مسجل")


@dataclass(frozen=True)
class Support:
    """Who supports whom, since when and until when, with each side's household attributed and no rule of
    eligibility: a dependent may be in another household, and either side may have none or an unknown."""

    provider: str
    dependent: str
    source: str
    since_tick: int
    provider_household: HouseholdRef
    dependent_household: HouseholdRef
    ended_tick: Optional[int] = None
    ended_status: str = "open"
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if not str(self.provider).strip() or not str(self.dependent).strip():
            raise NamedLayerError("دعم بلا طرفين مرفوض")
        if self.provider == self.dependent:
            raise NamedLayerError("دعم النفس مش علاقة بين مخلوقين")
        if not str(self.source).strip():
            raise NamedLayerError("دعم بلا مصدر مرفوض")
        if not isinstance(self.provider_household, HouseholdRef) or not isinstance(
                self.dependent_household, HouseholdRef):
            raise NamedLayerError("بيت الطرف لازم يتكتب: مسجل، أو لا، أو مجهول بسبب")
        try:
            tick_number(self.since_tick, "بداية الدعم")
        except PlaceError as error:
            raise NamedLayerError(str(error))
        if self.ended_status not in SUPPORT_STATES:
            raise NamedLayerError(f"حالة انتهاء «{self.ended_status}» مش من الحالتين")
        if self.ended_status == "closed":
            if self.ended_tick is None:
                raise NamedLayerError("دعم مقفول بلا وقت انتهاء مرفوض")
            try:
                tick_number(self.ended_tick, "نهاية الدعم")
            except PlaceError as error:
                raise NamedLayerError(str(error))
            if self.ended_tick < self.since_tick:
                raise NamedLayerError("دعم بينتهي قبل ما يبدأ مرفوض")
        elif self.ended_tick is not None:
            raise NamedLayerError("دعم مفتوح بوقت انتهاء: التناقض مرفوض")
        if self.ended_status == "unknown" and self.ended_tick is not None:
            raise NamedLayerError("دعم بنهاية مجهولة ووقت انتهاء: التناقض مرفوض")
        object.__setattr__(self, "visibility", undecided_for(self))

    def is_current(self, tick: int) -> bool:
        """Current at a tick: started by it, not ended before it, and an unknown end is not confirmed."""
        if self.since_tick > tick:
            return False
        if self.ended_status == "open":
            return True
        if self.ended_status == "closed":
            return self.ended_tick >= tick
        return False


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

    def __init__(self, layer: NamedLayer, counter_path: Optional[str] = None,
                 store_path: Optional[str] = None) -> None:
        self.layer = layer
        self._creatures: dict[str, Creature] = {}
        self._support: list[Support] = []
        self._roles: list[RoleAssignment] = []
        self._entries: dict[str, dict] = {}
        self.store_path = store_path or counter_path
        self.counter_path = self.store_path
        self._counter = 0
        self._load_store()

    # ---- the store: the counter and the creature records are written as one thing ----------------

    def _read_store(self) -> dict:
        import json
        import os
        if not self.store_path or not os.path.isfile(self.store_path):
            return {}
        with open(self.store_path, encoding="utf-8") as handle:
            stored = json.load(handle)
        world = stored.get("world")
        if world not in (None, self.layer.world):
            raise NamedLayerError(
                f"مخزن العدّاد لعالم «{world}» مش عالم الطبقة «{self.layer.world}»")
        counter = stored.get("counter", 0)
        if not isinstance(counter, int) or counter < 0:
            raise NamedLayerError("عدّاد مش صحيح في المخزن مرفوض")
        return stored

    def _write_store(self, creatures: dict, counter: int,
                     entries: Optional[dict] = None) -> None:
        """One atomic write: a temporary file, then a replace. Half a write never becomes the store."""
        import json
        import os
        import tempfile
        if not self.store_path:
            return
        payload = {"world": self.layer.world, "counter": counter,
                   "creatures": [self._dump(one) for one in creatures.values()],
                   "entries": dict(self._entries if entries is None else entries)}
        directory = os.path.dirname(os.path.abspath(self.store_path)) or "."
        handle = tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=directory,
                                             prefix=".named-", delete=False)
        try:
            json.dump(payload, handle, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
            handle.close()
            os.replace(handle.name, self.store_path)
        except BaseException:
            handle.close()
            if os.path.exists(handle.name):
                os.unlink(handle.name)
            raise

    def _load_store(self) -> None:
        stored = self._read_store()
        self._counter = stored.get("counter", 0)
        for row in stored.get("creatures", ()):
            creature = self._undump(row)
            self._creatures[creature.id] = creature
        self._entries = dict(stored.get("entries", {}))

    @staticmethod
    def _dump(creature: Creature) -> dict:
        return {"id": creature.id, "type": creature.type,
                "creation_source": creature.creation_source,
                "type_basis": creature.type_basis, "created_at": creature.created_at,
                "reason": creature.reason, "household": creature.household,
                "identity": [{"name": one.name, "value": one.value, "status": one.status,
                              "reason": one.reason} for one in creature.identity]}

    @staticmethod
    def _undump(row: dict) -> Creature:
        return Creature(id=row["id"], type=row["type"],
                        creation_source=row["creation_source"],
                        type_basis=row["type_basis"], created_at=row["created_at"],
                        reason=row["reason"], household=row.get("household"),
                        identity=tuple(IdentityField(one["name"], one.get("value"),
                                                     one["status"], one.get("reason"))
                                       for one in row["identity"]))

    def next_id(self) -> str:
        """Allocate the next number. It is written with the record that uses it, in create()."""
        number = self._counter + 1
        self._counter = number
        return ID_FORM.replace("<world>", self.layer.world).replace("<counter>", str(number))

    def _number_for(self, ident: str) -> Optional[int]:
        """The number an identifier in the layer's own form carries, or nothing for an opaque one."""
        prefix = "named:%s:" % self.layer.world
        if not str(ident).startswith(prefix):
            return None
        tail = str(ident)[len(prefix):]
        if not tail.isdigit():
            raise NamedLayerError(f"معرّف «{ident}» مش في صيغة الطبقة: الجزء الأخير مش رقم")
        return int(tail)

    def create(self, ident: str, type: str, creation_source: str, created_at: int,
               reason: str, identity: tuple[IdentityField, ...],
               household: Optional[str] = None,
               type_basis: Optional[str] = None) -> Creature:
        if ident in self._creatures:
            raise NamedLayerError(f"المخلوق «{ident}» مسجل بالفعل")
        if creation_source not in CREATION_SOURCES:
            if creation_source in NEEDS_DECLARATION:
                raise NamedLayerError(
                    f"المصدر «{creation_source}» محتاج إعلان صريح قبل ما يستخدم")
            raise NamedLayerError(f"مصدر خلق «{creation_source}» مش من المجموعة المعلنة")
        allowed = TYPE_BY_SOURCE.get(creation_source)
        if allowed is not None and type not in allowed:
            raise NamedLayerError(
                f"النوع «{type}» مش من نوع «{creation_source}»: المصدر بيحدد النوع")
        basis = type_basis if type_basis is not None else PATH_BASIS.get(creation_source)
        if not str(basis or "").strip():
            raise NamedLayerError(
                f"أساس نوع «{creation_source}» مش مسجل: الخلق بيتوقف بدل ما النوع يتخترع")
        if basis not in TYPE_BASIS_SOURCES and basis not in PATH_BASIS.values():
            raise NamedLayerError(
                f"أساس النوع «{basis}» مش من المصادر المعلنة: محتاج إعلان صريح")
        creature = Creature(id=ident, type=type, creation_source=creation_source,
                            type_basis=basis, created_at=created_at, reason=reason,
                            identity=tuple(identity), household=household)
        number = self._number_for(ident)
        counter = self._counter
        if number is not None:
            if number < self._counter:
                raise NamedLayerError(
                    f"معرّف «{ident}» تحت العدّاد: العدّاد مش بيرجع لورا")
            counter = number
        else:
            counter = max(self._counter, 0)
        staged = dict(self._creatures)
        staged[ident] = creature
        # one transaction: the number, the creature record and the counter are written together, so a
        # crash leaves either none of them or all of them, and a number is never reused
        self._write_store(staged, counter)
        self._counter = counter
        self._creatures = staged
        return creature

    def enter(self, ident: str, created_at: int, reason: str,
              identity: tuple[IdentityField, ...],
              household: Optional[str] = None) -> Creature:
        """A human enters: the first of the three creation paths, and it goes through the factory."""
        return self.create(ident=ident, type="human", creation_source="entry",
                           created_at=created_at, reason=reason, identity=identity,
                           household=household)

    def displace(self, ident: str, created_at: int, reason: str,
                 identity: tuple[IdentityField, ...],
                 household: Optional[str] = None) -> Creature:
        """The AI a human entry displaces: the second path, and it goes through the same factory."""
        return self.create(ident=ident, type="ai", creation_source="displacement",
                           created_at=created_at, reason=reason, identity=identity,
                           household=household)

    def promote(self, ident: str, type: str, created_at: int, reason: str,
                identity: tuple[IdentityField, ...], type_basis: Optional[str] = None,
                household: Optional[str] = None) -> Creature:
        """A creature becomes named: the third path, and its type's basis must be named, not assumed."""
        return self.create(ident=ident, type=type, creation_source="promotion",
                           created_at=created_at, reason=reason, identity=identity,
                           type_basis=type_basis, household=household)

    def assign_role(self, ident: str, role: str, source: str, start_tick: int,
                    assignment_id: Optional[str] = None, ended_tick: Optional[int] = None,
                    ended_status: str = "open") -> RoleAssignment:
        """A role is an assignment, not a property: several at once, never the same one twice while active."""
        creature = self.creature(ident)
        if role in ROLE_CRITERIA_NOT_WRITTEN or role not in ROLE_CRITERIA:
            raise NamedLayerError(
                f"معايير اختيار الدور «{role}» مش مكتوبة: التكليف مش بيمر بمصدر عام")
        for held in self._roles:
            if held.creature == creature.id and held.role == role and held.ended_status == "open":
                raise NamedLayerError(
                    f"الدور «{role}» مكلف بيه بالفعل وشغال: التكرار مرفوض")
        if not str(assignment_id or "").strip():
            assignment_id = "role:%s:%s:%s" % (creature.id, role, start_tick)
        if any(held.id == assignment_id for held in self._roles):
            raise NamedLayerError(f"تكليف «{assignment_id}» مسجل بالفعل")
        assignment = RoleAssignment(id=assignment_id, creature=creature.id, role=role,
                                    source=source, criteria_source=ROLE_CRITERIA[role],
                                    start_tick=start_tick, ended_tick=ended_tick,
                                    ended_status=ended_status)
        self._roles.append(assignment)
        return assignment

    def end_role(self, assignment_id: str, tick: int) -> RoleAssignment:
        import dataclasses as _dataclasses
        for index, held in enumerate(self._roles):
            if held.id == assignment_id:
                if held.ended_status != "open":
                    raise NamedLayerError("تكليف منتهي بالفعل: مش بيقفل مرتين")
                closed = _dataclasses.replace(held, ended_tick=tick, ended_status="closed")
                self._roles[index] = closed
                return closed
        raise NamedLayerError(f"تكليف «{assignment_id}» مش موجود")

    def roles_of(self, ident: str, tick: int) -> tuple[str, ...]:
        """The roles a creature holds at a tick: derived from the assignments, never stored on it."""
        self.creature(ident)
        return tuple(held.role for held in self._roles
                     if held.creature == ident and held.is_active(tick))

    def assignments(self, ident: Optional[str] = None) -> tuple[RoleAssignment, ...]:
        if ident is None:
            return tuple(self._roles)
        return tuple(held for held in self._roles if held.creature == ident)

    def support(self, provider: str, dependent: str, source: str, since_tick: int,
                provider_household: HouseholdRef, dependent_household: HouseholdRef,
                ended_tick: Optional[int] = None, ended_status: str = "open") -> Support:
        """A support is a relation between provider and dependent; the households are attribution only."""
        self.creature(provider)
        self.creature(dependent)
        relation = Support(provider=provider, dependent=dependent, source=source,
                           since_tick=since_tick, provider_household=provider_household,
                           dependent_household=dependent_household,
                           ended_tick=ended_tick, ended_status=ended_status)
        self._support.append(relation)
        return relation

    def entry_progress(self, key: str) -> dict:
        """Which parts of a named entry are already recorded, so a retry resumes instead of repeating."""
        return dict(self._entries.get(key, {}))

    def record_entry_part(self, key: str, part: str, ident: str) -> dict:
        progress = dict(self._entries.get(key, {}))
        progress[part] = ident
        staged = dict(self._entries)
        staged[key] = progress
        self._write_store(self._creatures, self._counter, entries=staged)
        self._entries = staged
        return dict(progress)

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

    def household_dependents(self, household: str, tick: int) -> dict:
        """The household's members receiving valid support from any source at that tick.

        Two things are named rather than assumed: the membership read is the current membership, because
        no membership history is recorded, and the support counted is the support current at the tick.
        """
        members = [one.id for one in self._creatures.values() if one.household == household]
        receiving = []
        for relation in self._support:
            if relation.is_current(tick) and relation.dependent in members:
                receiving.append(relation.dependent)
        return {"household": household, "tick": tick, "members": tuple(members),
                "dependents": tuple(sorted(set(receiving))),
                "membership_basis": "current_membership_only",
                "membership_history": "unknown"}

    def household_supports(self, household: str, tick: int) -> dict:
        """Those receiving valid support from this household's members, inside the household or outside."""
        members = [one.id for one in self._creatures.values() if one.household == household]
        supported = []
        for relation in self._support:
            if relation.is_current(tick) and relation.provider in members:
                supported.append(relation.dependent)
        return {"household": household, "tick": tick, "members": tuple(members),
                "supported": tuple(sorted(set(supported))),
                "membership_basis": "current_membership_only",
                "membership_history": "unknown",
                "inside_or_outside": "both: the query is by the provider's household, not by the dependent's"}

    def every_event_actor_is_named(self, events) -> bool:
        """No individual event names an actor the named layer does not hold."""
        for event in events.all():
            if not self.named(event.actor):
                return False
        return True


STATIC_MEASUREMENT = ("static", "an ast reading of the engine source")

def static_factory_measurement(engine_dir: Optional[str] = None) -> dict:
    """A STATIC measurement of the three creation paths and direct construction.

    This is an ast reading of the engine source. It is not proof of runtime for each path: it proves that
    each path's code reaches the factory and that no other code constructs a creature, and it says nothing
    about which path ran in a given tick.

    Three denominators, each counted on its own:
    - the declared creation paths, and how many of them reach the factory;
    - the `Creature(...)` constructions in the engine, and how many of them are outside the factory;
    - the constructions outside the factory, which is the number that must be zero.
    """
    import ast
    import os

    here = os.path.dirname(os.path.abspath(__file__))
    engine_dir = engine_dir or here
    constructions, inside_factory, outside, in_store_read = 0, 0, 0, 0
    for name in sorted(os.listdir(engine_dir)):
        if not name.endswith(".py"):
            continue
        path = os.path.join(engine_dir, name)
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        tree = ast.parse(text, filename=path)
        owners = {}
        for owner in ast.walk(tree):
            if isinstance(owner, ast.FunctionDef):
                for node in ast.walk(owner):
                    owners[id(node)] = owner.name
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            called = node.func
            if isinstance(called, ast.Name) and called.id == "Creature":
                constructions += 1
                owner = owners.get(id(node))
                if path == os.path.abspath(__file__) and owner == "create":
                    inside_factory += 1
                elif path == os.path.abspath(__file__) and owner == "_undump":
                    in_store_read += 1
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
    return {"measurement": "static", "measurement_kind": STATIC_MEASUREMENT[1],
            "paths_declared": len(CREATION_PATHS),
            "paths_calling_factory": len(paths_calling_factory),
            "paths_named": tuple(sorted(paths_calling_factory)),
            "creature_constructions": constructions,
            "constructions_inside_factory": inside_factory,
            "constructions_outside_factory": outside,
            "constructions_in_store_read": in_store_read}
