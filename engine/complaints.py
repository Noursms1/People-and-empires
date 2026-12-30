"""The complaint and invocation file, and the inbox it arrives in.

His build order of 30 December 2026 puts this third, and his dependency is written into it: the
complaint file is not built before it can find a creature, a place and an event to point at. So
filing refuses unless the owner has a recorded position, every party has one, the place resolves as a
city or a building, and the event exists and involves the owner or a party.

The file is part of the item. An item that arrives without its file is not in the inbox, so every
field is required and a missing one is refused by name: who raised it, the parties, the place, the
layer, the time, the reason and the evidence attached.

The file carries TWO layers, and neither stands for the other:

- the file's layer (file_layer), which is the owner's CURRENT layer at the moment of filing, read from
  the recorded position, so it carries the same status and the same reason a position does: unknown
  while "تعريف طبقات العالم" is undecided;
- the incident's layer (incident_layer), read from the event the file points at. If the owner moved to
  another layer after the incident, the file's layer is the new one and the incident's layer stays the
  incident's.

No class is recorded here, because the engine records none.

Findability is provisional and comes from engine/places.py: a creature is findable while it has a
recorded position, which stands in for a creature registry and is not a world rule. Its only meaning
here is that a creature without a position cannot own a file.

Observation changes nothing, which is his rule and the reason nothing in this module records that the
throne looked: there is no seen field and no look record. press() is the read the location press will
use, it returns where the complainant is now and where the incident was, and it writes nothing.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional

from engine.events import EventError, EventLog
from engine.places import PlaceError, Places, Positions, tick_number
from engine.visibility import undecided_for

KINDS = ("grievance", "invocation")


class ComplaintError(ValueError):
    """A complaint, an invocation or an inbox entry that breaks its own contract."""


@dataclass(frozen=True)
class Complaint:
    """One item in the inbox, with its file."""

    id: str
    kind: str
    owner: str
    parties: tuple[str, ...]
    place: str
    file_layer: Optional[str]
    file_layer_status: str
    file_layer_reason: Optional[str]
    incident_layer: Optional[str]
    incident_layer_status: str
    incident_layer_reason: Optional[str]
    tick: int
    reason: str
    evidence: tuple[str, ...]
    event: str
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "visibility", undecided_for(self))


class ThroneInbox:
    """The items that arrived with their file, and nothing else."""

    def __init__(self, places: Places, positions: Positions, events: EventLog) -> None:
        self.places = places
        self.positions = positions
        self.events = events
        self._items: dict[str, Complaint] = {}

    def file(self, ident: str, kind: str, owner: str, parties: tuple[str, ...], place: str,
             tick: int, reason: str, evidence: tuple[str, ...], event: str) -> Complaint:
        if not str(ident).strip():
            raise ComplaintError("شكوى بلا معرّف مرفوضة")
        if ident in self._items:
            raise ComplaintError(f"الشكوى «{ident}» مسجلة بالفعل")
        if kind not in KINDS:
            raise ComplaintError(f"النوع «{kind}» مش من النوعين المعلنين: شكوى أو استدعاء")
        if not str(owner).strip():
            raise ComplaintError("شكوى من غير صاحب مرفوضة: مين اللي رفعها")
        if not self.positions.placed(owner):
            raise ComplaintError(f"المشتكي «{owner}» مش موجود في اللعبة: مفيش موضع مسجل له")
        if not tuple(parties):
            raise ComplaintError("شكوى من غير أطراف مرفوضة")
        for party in parties:
            if not str(party).strip():
                raise ComplaintError("شكوى بطرف بلا معرّف مرفوضة")
            if not self.positions.placed(party):
                raise ComplaintError(f"الطرف «{party}» مش موجود في اللعبة: مفيش موضع مسجل له")
        try:
            self.places.resolve(place)
        except PlaceError as error:
            raise ComplaintError(str(error))
        try:
            tick_number(tick, "وقت الشكوى")
        except PlaceError as error:
            raise ComplaintError(str(error))
        if not str(reason).strip():
            raise ComplaintError("شكوى بلا سبب مسجل مرفوضة")
        if not tuple(evidence):
            raise ComplaintError("شكوى بلا دليل مرفوضة")
        for item in evidence:
            if not str(item).strip():
                raise ComplaintError("بند دليل فاضي مرفوض: الدليل لازم يقول حاجة")
        try:
            incident = self.events.get(event)
        except EventError as error:
            raise ComplaintError(str(error))
        involved = (owner,) + tuple(parties)
        if incident.actor not in involved and not set(incident.parties) & set(involved):
            raise ComplaintError("الحدث مش بيخص المشتكي ولا أي طرف، فالشكوى مش بتشاور عليه")
        current = self.positions.current(owner)
        complaint = Complaint(id=ident, kind=kind, owner=owner, parties=tuple(parties),
                              place=place, file_layer=current.layer,
                              file_layer_status=current.layer_status,
                              file_layer_reason=current.layer_reason,
                              incident_layer=incident.layer,
                              incident_layer_status=incident.layer_status,
                              incident_layer_reason=incident.layer_reason,
                              tick=tick, reason=reason,
                              evidence=tuple(evidence), event=event)
        self._items[ident] = complaint
        return complaint

    def get(self, ident: str) -> Complaint:
        if ident not in self._items:
            raise ComplaintError(f"الشكوى «{ident}» مش في الصندوق")
        return self._items[ident]

    def all(self) -> tuple[Complaint, ...]:
        return tuple(self._items.values())

    def of_owner(self, creature: str) -> tuple[Complaint, ...]:
        return tuple(c for c in self._items.values() if c.owner == creature)


def press(inbox: ThroneInbox, complaint_id: str, positions: Positions,
          events: EventLog) -> dict:
    """The read the location press stands on: where the complainant is now, and where it happened.

    It reads only. Nothing is recorded, so observation changes nothing and the complainant learns
    nothing from it. The marker is the incident's place, and it stays only while the creature has
    moved since: the position recorded after the incident's tick is what says so.
    """
    complaint = inbox.get(complaint_id)
    current = positions.current(complaint.owner)
    incident = events.get(complaint.event)
    moved = positions.moved_since(complaint.owner, incident.tick)
    return {
        "creature": complaint.owner,
        "current": {"place": current.place, "city": current.city,
                    "building": current.building, "tick": current.updated_at},
        "incident": {"place": incident.place, "tick": incident.tick, "event": incident.id},
        "marker": incident.place if moved else None,
        "moved_since": moved,
        "wrote": False,
    }
