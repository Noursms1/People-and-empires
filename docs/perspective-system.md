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

The throne (العرش) is fixed. A player and an AI are variable. A solo perspective is a creature
looking at itself from inside. A mutual perspective is one creature looking at another from its own
position.

## ٢. One record underneath

Under every perspective there is one record of events and state. A decision is recorded once, and
each perspective reads from it only the part it is allowed, at its own angle.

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
