"""The five states of a word, each with its own record.

His rule of 30 December 2026: the pair's presence proves **issuance only**. Issuance, hearing,
understanding, acceptance and effect are separate states, each with its own record, and the pair does not
witness that the addressee heard, understood or accepted anything.

Another creature's word has its speaker's pair; the hearer's pair records its own creature's hearing and
the word's effect on it. So every state record names the creature whose state it is, and the rule does not
become a general read of all the world's words.

The pair present at the time of the word is the original witness. A later reading goes through a valid
access chain at reading time and does not transfer the original testimony to a later pair as if it had been
present. That reading is a build reading and is reversible, which the constants below say in the tree.

A state is recorded against a speech event and nothing else: an event that issued no word has no issuance,
no hearing and no understanding to record.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional

from engine.events import SPEECH, EventError, EventLog
from engine.places import PlaceError, tick_number
from engine.visibility import undecided_for

STATES = ("issuance", "hearing", "understanding", "acceptance", "effect")
PROVED_BY_THE_PAIR = ("issuance",)
NOT_PROVED_BY_THE_PAIR = ("hearing", "understanding", "acceptance", "effect")

PAIR = "the pair one layer higher"

ORIGINAL_WITNESS = "the pair assigned to the speaker at the tick of the word"
LATER_READING = ("a valid access chain at reading time, which does not inherit the original testimony")
ORIGINAL_WITNESS_IS_A_BUILD_READING = True

RECORDED = "recorded"
UNKNOWN = "unknown"
NOT_RECORDED = "not_recorded"


class SpeechError(ValueError):
    """A speech state that breaks its own contract."""


@dataclass(frozen=True)
class SpeechState:
    """One state of one word, for one creature, with who recorded it and on what word."""

    id: str
    event: str
    state: str
    creature: str
    tick: int
    witness: str
    status: str = RECORDED
    source: Optional[str] = None
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        if self.state not in STATES:
            raise SpeechError(f"حالة الكلام «{self.state}» مش من الخمسة المعلنة")
        if self.status not in (RECORDED, UNKNOWN):
            raise SpeechError(f"حالة التسجيل «{self.status}» مش من الحالتين")
        if self.witness == PAIR and self.state in NOT_PROVED_BY_THE_PAIR:
            raise SpeechError(
                f"الزوج بيشهد الإصدار بس: «{self.state}» مش بيتشهد عليها من الزوج")
        if not str(self.source or "").strip():
            raise SpeechError("حالة كلام بلا مصدر مرفوضة")
        object.__setattr__(self, "visibility", undecided_for(self))


class SpeechStates:
    """Every recorded state of every word, and the reads the pair's rule needs."""

    def __init__(self, events: EventLog) -> None:
        self.events = events
        self._states: dict[str, SpeechState] = {}

    def note(self, ident: str, event: str, state: str, creature: str, tick: int,
             witness: str, source: str, status: str = RECORDED) -> SpeechState:
        if not str(ident).strip():
            raise SpeechError("حالة كلام بلا معرّف مرفوضة")
        if ident in self._states:
            raise SpeechError(f"حالة الكلام «{ident}» مسجلة بالفعل")
        try:
            recorded = self.events.get(event)
        except EventError as error:
            raise SpeechError(str(error))
        if recorded.word_status != SPEECH:
            raise SpeechError("الحدث ده مش كلام: مفيش كلمة تتسجل حالاتها")
        if not str(creature).strip():
            raise SpeechError("حالة كلام بلا صاحب مرفوضة: حالة مين")
        if not str(witness).strip():
            raise SpeechError("حالة كلام بلا شاهد مرفوضة: مين اللي سجلها")
        try:
            tick_number(tick, "وقت الحالة")
        except PlaceError as error:
            raise SpeechError(str(error))
        for existing in self._states.values():
            if (existing.event, existing.state, existing.creature) == (event, state, creature):
                raise SpeechError(
                    f"الحالة «{state}» للفرد «{creature}» على الكلمة دي مسجلة بالفعل")
        one = SpeechState(id=ident, event=event, state=state, creature=creature, tick=tick,
                          witness=witness, status=status, source=source)
        self._states[ident] = one
        return one

    def get(self, ident: str) -> SpeechState:
        if ident not in self._states:
            raise SpeechError(f"حالة الكلام «{ident}» مش مسجلة")
        return self._states[ident]

    def all(self) -> tuple[SpeechState, ...]:
        return tuple(self._states.values())

    def states_of(self, event: str) -> dict:
        """The five states of one word: recorded ones by name, and not_recorded for the rest."""
        out = {state: NOT_RECORDED for state in STATES}
        for one in self._states.values():
            if one.event == event:
                out[one.state] = one.status
        return out

    def proved_by_the_pair(self, event: str) -> tuple[str, ...]:
        """Only what the pair's presence proves: issuance, and nothing the addressee did."""
        return tuple(sorted({one.state for one in self._states.values()
                             if one.event == event and one.witness == PAIR}))

    def of_creature(self, creature: str) -> tuple[SpeechState, ...]:
        """The states recorded for one creature, which is how a hearer's pair keeps its own record."""
        return tuple(one for one in self._states.values() if one.creature == creature)
