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
resources. The interface is an access surface, not necessarily a screen: a permitted read, receiving a
complaint or an invitation, and choosing an act from the available list. The bound is the whole of
those five, so two readers with the same place can still differ,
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

The system applies to all the upper layers, to the underground and to the earth layers, with the same
system and different visibility rules per layer.

**The rule itself is one direction.** The higher can see the lower, within the limits of the law. The
lower does not see the higher automatically. To see upward, a reader needs one of four things, and he
named them: an invitation, a complaint, an evidence file, or a crossing permission.

The rule is not invertible. There is no state of the record in which being lower is itself a reason to
see higher, and no reading of "the higher sees the lower" produces its converse. A model that lets a
lower layer read a higher one without one of the four named routes has inverted the rule, and that is
the failure this section exists to prevent.

Two things are deliberately left out, because he did not say them: which law limits which downward
sight, and what each layer's own visibility rule is. He said the rules differ per layer and did not
write them. They are undecided in the model, with no value.

## ٤. The underground

The underground (الجوف) is not a blind zone, and it is not a gap in the record. The underground army,
the displaced families and its creatures each have their perspectives, the solo one and the mutual one
like any other creature, and the throne sees them.

What the surface does not have is automatic sight of them. A surface dweller sees the underground only
through one of three things he named: a recorded event, a discovery, or an invitation. Being on the
surface is not one of them.

So the underground differs from the surface in who may see it, not in whether it is recorded. A model
that marks the underground unrecorded, or marks it invisible to the throne, has got it wrong in one of
the two directions this section forbids.

## ٥. The crossing event

Any transition between the surface and the underground, or between one layer and another, changes its
owner's perspective, and is recorded as a crossing event with its permission and its reason.

Two fields are his and are required without exception: **the permission** and **the reason**. A
crossing recorded without either is not a crossing event. The event also has to say whose perspective
it changed and which two sides it crossed between, because a transition with no owner and no sides is
not a transition.

**The clock.** A crossing event is recorded against a tick, like every other record. No wall clock is
invented for it.

What the crossing event does not do is grant sight by itself. It records that a reader crossed; the
routes that let a lower reader see a higher one are the four named in section ٣, and a crossing is
recorded with its permission, which is one of those routes and not a substitute for all of them.

## ٦. The choice sets

There is no single action list for everyone. Each player's available choices are generated from their
recorded state, and he named the state the list is generated from: layer, place, household and those
it supports, resources, capabilities, knowledge, relations, the permissions held, the biography, and
the past decisions. A choice list that does not name which of these it came from is not generated from
state; it is a shared list with a label on it.

From that, four rules:

1. **A choice available to one player may be absent entirely for their counterpart.** Absence is a
   real outcome, not a hidden row.
2. **The same choice, where it appears for both, may differ in cost, in condition and in effect.** Two
   lists can both carry a choice and still not offer the same thing.
3. **What the player does not know exists does not appear.** What the player knows but lacks a
   condition for appears unavailable, with its reason written. So an unavailable row is not silence:
   it carries the condition that is missing.
4. **The counterpart sees the decision and its result within their own perspective.** Not necessarily
   the choice list, and not why the player chose. The throne, being fixed and seeing the record, sees
   both lists: what was available to each, what each chose, and what each left.

And the rule that makes the rest checkable: **the list is derived from state by a rule, and the
snapshot of the moment of decision is stored with the decision.** Derivation is for the current
display; storage is for the proof afterwards. The two are not alternatives, they are two roles, and
the earlier reading of them as either-or was wrong. If a player complains that a choice was not available, the moment of the
decision is returned to and the list is seen as it actually was, rather than guessed afterwards. A list
reconstructed from memory after the fact answers nothing, which is why the list or its rule has to be
part of the record.

## ٧. What this spec still leaves open

Three items from the first draft are closed and have moved into the sections above: stored versus
derived for the choice list (section ٦, two roles rather than a choice), the crossing event's clock
(section ٥, a tick like every other record), and what an interface is (section ١-٢, an access surface).
Three stay open. Each names its writer, and none of them is filled here:

1. **The per-layer visibility rules.** The writer is him. He said the rules differ per layer; the
   content is his to write.
2. **The content of the law that limits downward visibility.** The writer is the throne, as the game's
   designer, and it applies inside the mechanics. Its content is not written, so section ٣'s bound has
   no text to read yet.
3. **The rule that converts state into a choice list.** The writer is not named and the rule is not
   written, so a list derived today has no rule to name.

## ٨. The twenty-one fields, asked who may see them

The throne's coverage table asks of twenty-one fields whether the engine records them. This spec asks
the same twenty-one a different question, and the model answers it field by field in
`field_visibility`, on the same twenty-one rows so the two counts can be read side by side.

**Eight are settled.** The creature, its household, those it supports, its resources, its decisions
and its state are the six his solo rule names from inside, and the creature and the decision carry a
second reader from the mutual rule. The event and the current position join them once the pair one
cube larger is written: R28 fixes the creature's actions, decisions and choices in the record and
holds its scene and its movement. For each of the eight the model names the reader, the layer the
reader reads from, and the moment of the read. The earlier count was six, and the two that moved are
named in the model rather than silently recounted.

**Thirteen stay undecided, with no value.** Four are units of the record he names no reader for (the
world, a state, a city, a building). Five are fields that hang on an event or on the file (who the
parties are, who acted, the time, the reason, what changed afterwards) and one is the evidence, which
he names as a route upward rather than as a field with a reader. One is a place field, where the bound
by place limits a reader's sight without granting it. One is a relation. One is the class or layer
field, which cannot be settled before the per-layer rules are.

**And the throne alone never settles a field.** He said the throne sees everything recorded, and that
is a rule and it is recorded as one. He did not say it is the only reader, so a field whose only named
reader is the throne is undecided, not settled. Turning "no rule grants it" into "no one else may see
it" would be inventing a policy in the one place this model exists to keep empty.

## ٩. The creature uses its perspective within its limits

A perspective is not a capability. The creature uses it inside its limits, and the limits are the
record, the permission and the language.

**٩-١. Graphics.** What it is shown is its place, its layer, and what it is permitted to see from the
records. The picture changes with its decisions and with its movement, because those changed the state
it is drawn from.

**٩-٢. Understanding.** It reads its state, its choice list, and the complaints, invitations and
evidence that reached it, and it decides from its own perspective, never from the throne's.

**٩-٣. Speech.** It addresses, negotiates, complains and invites, and **every effective speech is
recorded as an event or as a decision.** Speech that changes nothing is not speech in this sense.
Text comes first; voice enters when its conditions close.

**٩-٤. Languages.** It speaks and understands the languages recorded for it. Translation is an act,
with a source and with limits, and it is not automatic understanding of every language in every layer
and in the underground.

**٩-٥. The rule over all of it.** What is not recorded is not drawn. What is not permitted is not
understood. Whose language it does not know is not translated from nothing. These additions make the
perspective easier to use; they do not cancel the perspective, the visibility, or the differing choice
lists, and a build that uses them to widen a reader's sight has broken the system rather than served
it.

## ١٠. The access and recording layer

Above every creature there is a layer of access and recording. It is not a camera: it is made of roles
that carry and record, and it is part of the record rather than a window onto it.

**١٠-١. Messengers and angels are roles, not a second species.** A messenger and an angel arise from
creatures through their biography, their decisions and their layer. A messenger carries an invitation
or a complaint between layers; an angel watches and records. Neither is a creature without a record of
its own.

**١٠-٢. The pair one cube larger.** Every creature has a pair one cube larger than it, meaning one
layer higher: **Raqib and Atid**. One holds the creature's scene and its movement; the other fixes its
actions, its decisions and its choices in the record. **Each is a witness to the other's recording**, so
neither is the only account of the creature.

**١٠-٣. The access chain.** The chain is permanent: the throne, then the larger layer, then Raqib and
Atid, then the player. It means any player can be reached at any time, even while unable to see what is
above them. The chain is access, not sight: being reachable does not hand a reader the higher layer.

**١٠-٤. A grievance is rebuilt, not read.** A grievance is not judged from its text alone. It is rebuilt
in three dimensions from the records: the creatures, their places, their layers, their movement and
their choices, and the timeline before the incident and after it. Its evidence is the record, not the
wording.

**١٠-٥. The limits.** Raqib and Atid see the creature assigned to them, not the whole world. The lower
creature does not see them automatically, because the visibility rule runs downward. **If Raqib himself
is a party to the grievance, the one a cube larger than him holds it.** The throne stays fixed above the
whole chain.

**١٠-٦. The selection rule is not written.** The criteria for who becomes a messenger or an angel are
not written, and they must not be invented here. They are recorded as a selection rule to be written
from biography, layer and decisions.
