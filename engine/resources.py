"""Resource holdings: who holds what, how much or what its flow is, where, and since when.

His build order of 30 December 2026 puts this fourth, after the place units and the event record, and
it is the one record the spec names as an atom that the engine had nothing for.

What is not invented here:

- the resource kinds. No closed list is declared, so a kind arrives with its identifier and the source
  that names it, the same way a technology enters the catalogue in engine/works.py. A kind without a
  source is refused, and a holding of a kind that was never declared is refused.
- the unit of a flow. A flow without its unit is a number with no meaning, so a flow is refused
  without one.
- the amount. A holding carries an amount or a flow, because the spec asks for one or the other, and
  a holding with neither is refused rather than read as zero. A negative amount is refused; a negative
  flow is a depletion and is recorded as one.

An amount and a flow are not the same thing: a total adds amounts and keeps the flow-only holdings
apart, so a flow is never read as a stock.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Mapping, Optional

from engine.places import PlaceError, Places, Positions, tick_number
from engine.visibility import undecided_for


class ResourceError(ValueError):
    """A resource kind, a holding or a total that breaks its own contract."""


@dataclass(frozen=True)
class ResourceKind:
    """A resource, declared once with the source that names it."""

    id: str
    source: str

    def __post_init__(self) -> None:
        if not str(self.id).strip():
            raise ResourceError("نوع مورد بلا معرّف مرفوض")
        if not str(self.source).strip():
            raise ResourceError("نوع مورد بلا مصدر مرفوض")


@dataclass(frozen=True)
class Holding:
    """Who holds what, how much or what its flow is, where, since when, and the source for it."""

    id: str
    holder: str
    kind: str
    amount: Optional[float]
    flow: Optional[float]
    flow_unit: Optional[str]
    place: str
    since_tick: int
    source: str
    visibility: Mapping = field(default_factory=dict, compare=False, repr=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "visibility", undecided_for(self))


class Holdings:
    """The declared resource kinds and every recorded holding."""

    def __init__(self, places: Places, positions: Positions) -> None:
        self.places = places
        self.positions = positions
        self._kinds: dict[str, ResourceKind] = {}
        self._holdings: dict[str, Holding] = {}

    def declare(self, kind: ResourceKind) -> ResourceKind:
        if kind.id in self._kinds:
            raise ResourceError(f"نوع المورد «{kind.id}» معلن بالفعل")
        self._kinds[kind.id] = kind
        return kind

    def hold(self, ident: str, holder: str, kind: str, place: str, since_tick: int,
             source: str, amount: Optional[float] = None,
             flow: Optional[float] = None, flow_unit: Optional[str] = None) -> Holding:
        if not str(ident).strip():
            raise ResourceError("حيازة بلا معرّف مرفوضة")
        if ident in self._holdings:
            raise ResourceError(f"الحيازة «{ident}» مسجلة بالفعل")
        if kind not in self._kinds:
            raise ResourceError(f"نوع المورد «{kind}» مش معلن بمصدره")
        if not self.positions.placed(holder):
            raise ResourceError(f"الحائز «{holder}» مش موجود في اللعبة: مفيش موضع مسجل له")
        try:
            self.places.resolve(place)
        except PlaceError as error:
            raise ResourceError(str(error))
        try:
            tick_number(since_tick, "بداية الحيازة")
        except PlaceError as error:
            raise ResourceError(str(error))
        if not str(source).strip():
            raise ResourceError("حيازة بلا مصدر مرفوضة")
        if amount is None and flow is None:
            raise ResourceError("حيازة بلا كمية وبلا تدفق مرفوضة: مطلوب واحد منهم على الأقل")
        if amount is not None and amount < 0:
            raise ResourceError("كمية سالبة مرفوضة")
        if flow is not None and not str(flow_unit or "").strip():
            raise ResourceError("تدفق بلا وحدة مرفوض: رقم من غير معنى")
        holding = Holding(id=ident, holder=holder, kind=kind, amount=amount, flow=flow,
                          flow_unit=flow_unit, place=place, since_tick=since_tick, source=source)
        self._holdings[ident] = holding
        return holding

    def get(self, ident: str) -> Holding:
        if ident not in self._holdings:
            raise ResourceError(f"الحيازة «{ident}» مش مسجلة")
        return self._holdings[ident]

    def all(self) -> tuple[Holding, ...]:
        return tuple(self._holdings.values())

    def of(self, holder: str) -> tuple[Holding, ...]:
        return tuple(h for h in self._holdings.values() if h.holder == holder)

    def at(self, place: str) -> tuple[Holding, ...]:
        return tuple(h for h in self._holdings.values() if h.place == place)

    def total(self, kind: str, place: Optional[str] = None) -> dict:
        """The amount held of one kind, with the flow-only holdings counted apart, never as stock."""
        if kind not in self._kinds:
            raise ResourceError(f"نوع المورد «{kind}» مش معلن بمصدره")
        rows = [h for h in self._holdings.values()
                if h.kind == kind and (place is None or h.place == place)]
        with_amount = [h for h in rows if h.amount is not None]
        return {
            "kind": kind,
            "place": place,
            "amount": sum(h.amount for h in with_amount),
            "holdings_with_an_amount": len(with_amount),
            "flow_only": len(rows) - len(with_amount),
            "flow_units": sorted({h.flow_unit for h in rows if h.flow is not None}),
        }
