---
id: perspective-system
type: spec
status: spec only, not code and not an implemented interface
source: the owner's spec of 30 December 2026 in the app chat (message ingressevent-01MB474YWJCAJSPGQ2HWCKBQ2H), restated in four parts
model: config/perspective-model.json
checks: tests/test_perspective_system.py
---

# نظام المنظورات: the perspective system

**This document is a spec. It is not code, and it is not an implemented interface.** It says what a
perspective is, what it may read, and how a choice set is generated. It adds no screen, no route and
no payload.

## ١. The four perspective kinds

A perspective is one reader's view of the one record: an access point, an interface, and the part of
the record that reader is allowed to see at that angle. There are four kinds, and they are four, not
one kind with settings. Only the throne is fixed.

**١-١. The throne (العرش): fixed.** The throne is a top access point. Its view does not change with
place and does not change with a decision. It sees everything recorded, within the engine's coverage
limits. Those limits are not this document's to set: the throne has its own spec and its own coverage
table, kept on its own change, and this document does not restate them.

**١-٢. The player and the AI: variable.** Each has an access point and an interface, and a
perspective bounded by five things: its place, its layer, its knowledge, its relations and its
resources. The bound is the whole of those five, so two readers with the same place can still differ,
and one reader's perspective can widen or narrow without moving. An AI decides from its own
perspective, not from the throne's; otherwise it would know what it is not supposed to know.

**١-٣. The solo perspective (منفرد): from inside.** Every creature sees itself, its household and
those it supports, its decisions and its state, from the inside. This is the only kind whose subject
is the reader.

**١-٤. The mutual perspective (متبادل): from the other's position.** Creatures see one another from
their positions, so A's image at B need not equal B's image at A, and neither of them is the throne's
image. A mutual perspective changes with its reader's place, its decisions and its relations.

**١-٥. A decision changes the perspective.** Movement, layer ascent, building, alliance, complaint and
invitation are the decisions he named, and each one changes state. Because state changed, what its
owner sees changes, and what others see about the owner changes. A perspective is therefore not a
setting a player keeps: it is a reading of a state that the last decision already moved.

**١-٦. What the four kinds share and what separates them.** All four read the same record. What
separates them is the access point, the bound and the subject: the throne's bound does not move, a
variable perspective's bound is the five, the solo kind looks inward, and the mutual kind looks at a
counterpart from its own position. A view that cannot say which of the four it is does not belong in
this model.

## ٢. One record underneath

Underneath every perspective there is one record of events and state. A decision is recorded once,
and each perspective reads from it the part it is allowed, at its own angle. Two consequences follow,
and both are rules rather than descriptions:

1. **A perspective is a read, not a copy.** Nothing is written a second time for a reader, and no
   reader holds a record of its own. If two readers disagree about what happened, the disagreement
   is in the read, not in the record.
2. **What a reader is allowed is a rule with a source.** A read that is not the whole record is a
   filter, and a filter is a named rule. This document does not invent those rules; section ٣, ٤ and
   ٥ are the ones he gave, and anything else is marked undecided in the model.

The record itself, its units and its fields are the other spec's business. This one says only that
there is one of it, and that every perspective is a reading of it.

## ٣. Downward visibility

The higher sees the lower within the limits of the law. The lower does not see the higher
automatically, and needs an invitation, a complaint, an evidence file or a crossing permission.

## ٤. The underground

The underground (الجوف) is not a blind zone. Its army, its displaced families and its creatures have
their perspectives, and the throne sees them, while surface dwellers do not see them except by a
recorded event, a discovery or an invitation.

## ٥. The crossing event

Any transition between the surface and the underground, or between one layer and another, changes
its owner's perspective and is recorded as a crossing event with its permission and its reason.

## ٦. The choice sets

There is no single action list for everyone. Each player's available choices are generated from
their recorded state, and the choice list itself must be recorded or derived by a written rule from
that state.
