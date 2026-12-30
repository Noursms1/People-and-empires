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

An actor or a party that cannot be found in the world is refused rather than recorded by name alone.

Speech, and the explicit absence. His rule of 30 December 2026: no word a creature utters is without a
watcher over it, so every word a creature issues enters, effective or not, grievance or not. The word as it
was issued, its language and its addressee are fields of the event, and where there is no addressee, no
language reading, no change or no recorded reason, the absence or the unknown is written explicitly: an
ambiguous blank is refused, and an unknown is never read as zero or as a negation. A word that is not
issued is not a speech event, and says so with not_a_speech rather than with an empty word.

The pair's presence proves issuance only. Issuance, hearing, understanding, acceptance and effect are
separate states with their own records in engine/speech.py, and nothing here records that an addressee
heard, understood or accepted anything.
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


SPEECH = "issued"
NOT_A_SPEECH = "not_a_speech"

WORD_STATUSES = (SPEECH, NOT_A_SPEECH)
LANGUAGE_STATUSES = ("recorded", "unknown", NOT_A_SPEECH)
ADDRESSEE_STATUSES = ("recorded", "none", "unknown", NOT_A_SPEECH)
REASON_STATUSES = ("recorded", "none", "unknown")
CHANGES_STATUSES = ("recorded", "no_change_recorded", "unknown")


@dataclass(frozen=True)
class Speech:
    """A word as it was issued: the text, its language, and who it was addressed to, or why not."""

    word: str
    language: Optional[str] = None
    language_status: str = "recorded"
    addressee: Optional[str] = None
    addressee_status: str = "none"

    def __post_init__(self) -> None:
        if not str(self.word).strip():
            raise EventError("كلمة فاضية مش كلمة: الكلام المسجل لازم يكون الكلمة زي ما اتقالت")
        if self.language_status not in ("recorded", "unknown"):
            raise EventError(f"حالة اللغة «{self.language_status}» مش من الحالتين")
        if self.language_status == "recorded" and not str(self.language or "").strip():
            raise EventError("لغة مكتوبة مقروءة من غير لغة مرفوضة")
        if self.language_status == "unknown" and self.language is not None:
            raise EventError("لغة موجودة مكتوبة مجهولة: التناقض مرفوض")
        if self.addressee_status not in ("recorded", "none", "unknown"):
            raise EventError(f"حالة المخاطَب «{self.addressee_status}» مش من التلاتة")
        if self.addressee_status == "recorded" and not str(self.addressee or "").strip():
            raise EventError("مخاطَب مكتوب مقروء من غير مخاطَب مرفوض")
        if self.addressee_status in ("none", "unknown") and self.addressee is not None:
            raise EventError("مخاطَب موجود مكتوب غايب أو مجهول: التناقض مرفوض")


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
    word: Optional[str] = None
    word_status: str = NOT_A_SPEECH
    language: Optional[str] = None
    language_status: str = NOT_A_SPEECH
    addressee: Optional[str] = None
    addressee_status: str = NOT_A_SPEECH
    reason_status: str = "recorded"
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if self.word_status not in WORD_STATUSES:
            raise EventError(f"حالة الكلمة «{self.word_status}» مش من الحالتين")
        if self.word_status == SPEECH and not str(self.word or "").strip():
            raise EventError("حدث كلام من غير كلمة مرفوض")
        if self.word_status == NOT_A_SPEECH and self.word is not None:
            raise EventError("حدث مش كلام وفيه كلمة: التناقض مرفوض")
        if self.language_status not in LANGUAGE_STATUSES:
            raise EventError(f"حالة اللغة «{self.language_status}» مش معلنة")
        if self.language_status == "recorded" and not str(self.language or "").strip():
            raise EventError("لغة مقروءة من غير لغة مرفوضة")
        if self.addressee_status not in ADDRESSEE_STATUSES:
            raise EventError(f"حالة المخاطَب «{self.addressee_status}» مش معلنة")
        if self.addressee_status == "recorded" and not str(self.addressee or "").strip():
            raise EventError("مخاطَب مقروء من غير مخاطَب مرفوض")
        if self.reason_status not in REASON_STATUSES:
            raise EventError(f"حالة السبب «{self.reason_status}» مش من التلاتة")
        if self.reason_status == "recorded" and not str(self.reason or "").strip():
            raise EventError("سبب مكتوب مقروء من غير سبب مرفوض")
        if self.reason_status != "recorded" and str(self.reason or "").strip():
            raise EventError("سبب موجود مكتوب غايب أو مجهول: التناقض مرفوض")
        if self.changes_status not in CHANGES_STATUSES:
            raise EventError(f"حالة التغيير «{self.changes_status}» مش من التلاتة")
        if self.changes_status == "recorded" and not tuple(self.changes):
            raise EventError("تغيير مقروء من غير تغييرات مرفوض")
        object.__setattr__(self, "visibility", undecided_for(self))


class EventLog:
    """Every recorded event, in the order it was recorded, and the reads the timeline needs."""

    def __init__(self, places: Places, positions: Positions) -> None:
        self.places = places
        self.positions = positions
        self._events: dict[str, Event] = {}

    def record(self, ident: str, tick: int, actor: str, action: str,
               parties: tuple[str, ...], place: str, layer_definition: LayerDefinition,
               reason: Optional[str] = None, changes: tuple[Change, ...] = (),
               layer: Optional[str] = None, speech: Optional[Speech] = None,
               reason_status: Optional[str] = None,
               changes_status: Optional[str] = None) -> Event:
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
        if speech is not None and not isinstance(speech, Speech):
            raise EventError("الكلام لازم يكون كلمة مسجلة بلغتها ومخاطَبها")
        if reason_status is None:
            reason_status = "recorded" if str(reason or "").strip() else "unknown"
        if reason_status == "recorded" and not str(reason or "").strip():
            raise EventError("حدث بلا سبب مسجل مرفوض، ولو السبب مش موجود يتكتب مجهول مش فاضي")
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
        if changes_status is None:
            changes_status = "recorded" if changes else "no_change_recorded"
        event = Event(id=ident, tick=tick, actor=actor, action=action,
                      parties=tuple(parties), place=place, layer=layer_value,
                      layer_status=status, layer_reason=why, reason=reason,
                      changes=tuple(changes), changes_status=changes_status,
                      word=speech.word if speech else None,
                      word_status=SPEECH if speech else NOT_A_SPEECH,
                      language=speech.language if speech else None,
                      language_status=speech.language_status if speech else NOT_A_SPEECH,
                      addressee=speech.addressee if speech else None,
                      addressee_status=speech.addressee_status if speech else NOT_A_SPEECH,
                      reason_status=reason_status)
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
