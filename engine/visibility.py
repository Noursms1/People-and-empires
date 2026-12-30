"""Visibility: who may see each field, from which layer, and when.

His expansion of 30 December 2026 gives every field three questions instead of two. A field existing in
the engine does not mean every player or AI may see it, and an AI has to decide from its own
perspective rather than the throne's, or it knows what it should not know.

So every record built for the throne's perspective carries a visibility place for each of its fields,
and that place is undecided. There is no default here, no "everyone" and no "owner only": a visibility
answers nothing until the rule that answers it arrives with its source, and one that carries an answer
without a source is refused. The model itself is being specified separately and will fill this place;
no engine module reads it yet.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping, Optional

UNDECIDED = "undecided"
DECIDED = "decided"
RULE_OWNER_UNASSIGNED = "UNASSIGNED"
QUESTIONS = ("who", "layer", "when")


class VisibilityError(ValueError):
    """A visibility that answers a question without the rule and the source that answer came from."""


@dataclass(frozen=True)
class Visibility:
    """Who may see a field, from which layer, and when. Empty until a rule with a source fills it."""

    who: Optional[str] = None
    layer: Optional[str] = None
    when: Optional[str] = None
    status: str = UNDECIDED
    rule_source: Optional[str] = None
    rule_owner: str = RULE_OWNER_UNASSIGNED

    def __post_init__(self) -> None:
        if self.status not in (UNDECIDED, DECIDED):
            raise VisibilityError(f"حالة الرؤية «{self.status}» مش من الحالتين المعلنتين")
        answered = [name for name in QUESTIONS if getattr(self, name) is not None]
        if answered and not str(self.rule_source or "").strip():
            raise VisibilityError(
                "رؤية بتحط إجابة من غير مصدر للقاعدة مرفوضة: مين قال إن الحقل ده يتشاف")
        if self.status == DECIDED and not str(self.rule_source or "").strip():
            raise VisibilityError("رؤية مقررة من غير مصدر للقاعدة مرفوضة")

    @property
    def undecided(self) -> bool:
        return self.status == UNDECIDED and not any(
            getattr(self, name) is not None for name in QUESTIONS)


def undecided() -> Visibility:
    """The only visibility this branch can give: one that answers nothing."""
    return Visibility()


def undecided_for(record) -> Mapping[str, Visibility]:
    """One undecided visibility per field of a record, the visibility field itself excepted.

    The mapping is read-only, so a policy cannot be attached to a record after it is built: the record
    carries the place from the start, and filling it is a change of the record rather than an edit.
    """
    names = [f.name for f in dataclasses.fields(record) if f.name != "visibility"]
    return MappingProxyType({name: undecided() for name in names})
