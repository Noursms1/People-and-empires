"""The event record: what happened, when, to whom, where, why, and what changed.

His build order of 30 December 2026 puts this second, because the timeline stands on it: an event
carries an id, the time, the actor, the action, the parties, the place, the layer, the reason, and a
reference to what changed before it and after it.

What is not invented here:

- the action names. No closed list is declared, so an action arrives with its name and two different
  names are both recorded; a name is required and nothing else is demanded of it.
- the values that changed. A change names the record and the field it points at and carries the value
  before and after, so the timeline shows recorded values and never a guess. A change from a value to
  the same value is not a change and is refused.
- the layer, which follows the same rule as a position: unknown with the row's reason while
  "تعريف طبقات العالم" stays undecided.

An event with no reason is not recorded, and an actor or a party that cannot be found in the world is
refused rather than recorded by name alone.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional

from engine.creature import LayerDefinition
from engine.places import PlaceError, Places, Positions, resolve_layer, tick_number
from engine.visibility import undecided_for


class EventError(ValueError):
    """An event, a change or a log entry that breaks its own contract."""


@dataclass(frozen=True)
class Change:
    """One thing that changed: the record and field it points at, and the value before and after."""

    record: str
    field_name: str
    before: object
    after: object
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if not str(self.record).strip():
            raise EventError("تغيير بلا سجل مرفوض: التغيير لازم يشاور على اللي اتغير")
        if not str(self.field_name).strip():
            raise EventError("تغيير بلا حقل مرفوض")
        if self.before == self.after:
            raise EventError("تغيير من غير تغيير مرفوض: القيمة قبل وبعد واحدة")
        object.__setattr__(self, "visibility", undecided_for(self))


@dataclass(frozen=True)
class Event:
    """One recorded event, with everything the timeline reads."""

    id: str
    tick: int
    actor: str
    action: str
    parties: tuple[str, ...]
    place: str
    layer: Optional[str]
    layer_status: str
    layer_reason: Optional[str]
    reason: str
    changes: tuple[Change, ...]
    changes_status: str
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "visibility", undecided_for(self))


class EventLog:
    """Every recorded event, in the order it was recorded, and the reads the timeline needs."""

    def __init__(self, places: Places, positions: Positions) -> None:
        self.places = places
        self.positions = positions
        self._events: dict[str, Event] = {}

    def record(self, ident: str, tick: int, actor: str, action: str,
               parties: tuple[str, ...], place: str, layer_definition: LayerDefinition,
               reason: str, changes: tuple[Change, ...] = (),
               layer: Optional[str] = None) -> Event:
        if not str(ident).strip():
            raise EventError("حدث بلا معرّف مرفوض")
        if ident in self._events:
            raise EventError(f"الحدث «{ident}» مسجل بالفعل")
        try:
            tick_number(tick, "وقت الحدث")
        except PlaceError as error:
            raise EventError(str(error))
        if not str(actor).strip():
            raise EventError("حدث بلا فاعل مرفوض")
        if not self.positions.placed(actor):
            raise EventError(f"فاعل الحدث «{actor}» مش موجود في اللعبة: مفيش موضع مسجل له")
        if not str(action).strip():
            raise EventError("حدث بلا فعل مرفوض")
        if not str(reason).strip():
            raise EventError("حدث بلا سبب مسجل مرفوض")
        for party in parties:
            if not str(party).strip():
                raise EventError("حدث بطرف بلا معرّف مرفوض")
            if not self.positions.placed(party):
                raise EventError(f"طرف الحدث «{party}» مش موجود في اللعبة: مفيش موضع مسجل له")
        try:
            self.places.resolve(place)
        except PlaceError as error:
            raise EventError(str(error))
        for change in changes:
            if not isinstance(change, Change):
                raise EventError("التغيير لازم يكون تغيير مسجل بسجله وحقله وقيمته")
        layer_value, status, why = resolve_layer(layer_definition, layer)
        event = Event(id=ident, tick=tick, actor=actor, action=action,
                      parties=tuple(parties), place=place, layer=layer_value,
                      layer_status=status, layer_reason=why, reason=reason,
                      changes=tuple(changes),
                      changes_status="recorded" if changes else "no_change_recorded")
        self._events[ident] = event
        return event

    def get(self, ident: str) -> Event:
        if ident not in self._events:
            raise EventError(f"الحدث «{ident}» مش مسجل")
        return self._events[ident]

    def all(self) -> tuple[Event, ...]:
        return tuple(self._events.values())

    def events_of(self, creature: str) -> tuple[Event, ...]:
        """Every event the creature acted in or was a party to, in tick order."""
        found = [e for e in self._events.values()
                 if e.actor == creature or creature in e.parties]
        return tuple(sorted(found, key=lambda e: e.tick))

    def between(self, first: int, last: int) -> tuple[Event, ...]:
        """The events in a tick range, both ends included: the timeline walked and walked back."""
        tick_number(first, "بداية المدة")
        tick_number(last, "نهاية المدة")
        if last < first:
            raise EventError("المدة مقلوبة: النهاية قبل البداية")
        return tuple(e for e in sorted(self._events.values(), key=lambda e: e.tick)
                     if first <= e.tick <= last)
