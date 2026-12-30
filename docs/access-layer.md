---
id: access-layer
type: spec
status: spec only, not code and not an implemented interface
source: the owner's block of 30 December 2026 in the app chat (message ingressevent-01MB474YWJCAJSPGQ2HWCKBQ2H), the access and recording layer above every creature
model: config/access-layer.json
checks: tests/test_access_layer.py
cites: docs/perspective-system.md
---

# طبقة الوصول والتسجيل: the access and recording layer

**This document is a spec. It is not code, and it is not an implemented interface.** It says what sits
above every creature, who records what, and where the chain ends. The perspective system itself is a
different document, `docs/perspective-system.md`, and nothing here restates it.

## ١. What this layer is

It is a layer of access and recording, not a camera. It is made of roles that carry and record, and it
is part of the record rather than a window onto it. The rule it is written under is the perspective
system's: what is not recorded is not drawn, and what is not permitted is not understood.

## ٢. Messengers and angels are roles (A1)

A messenger and an angel arise from creatures, through their biography, their decisions and their
layer. A messenger carries an invitation or a complaint between layers; an angel watches and records.
Neither is a separate creature without a record of its own, and a messenger who appears in no record is
not a messenger.

## ٣. The pair one cube larger (A2)

Every creature has a pair one cube larger than it, meaning one layer higher: **Raqib and Atid**. One
holds the creature's scene and its movement; the other fixes its actions, its decisions and its choices
in the record. **Each is a witness to the other's recording**, so neither is the only account of the
creature and a recording that names no witness is incomplete.

## ٤. The access chain (A3): the first of the two directions

**This is one direction, named on its own.** Read upward from the creature, access runs: the player,
then Raqib and Atid, then the larger layer, then the throne, and it ends at the throne. It is a chain of access, not of sight: being reachable does
not hand a reader the layer above it, and the perspective system's downward rule still holds. Its
consequence is his: any player can be reached at any time, even while unable to see what is above them.

## ٥. A grievance is rebuilt, not read (A4)

A grievance is not judged from its text alone. It is rebuilt in three dimensions from the records: the
creatures, their places, their layers, their movement and their choices, and the timeline before the
incident and after it. Its evidence is the record, not the wording.

## ٦. The limits (A5), and the second direction

**The second direction is named here and is not the first.** If Raqib himself is a party to the
grievance, the one a cube larger than him holds it. That is a move of a file upward, not a change in
where access stops. The two are kept apart on purpose: the chain answers who can be reached and where
access ends, and the escalation answers who holds a grievance the assigned recorder cannot hold.
Merging them would put the throne in the seat of every grievance Raqib is party to, which is not what
he said.

The limits themselves:

Raqib and Atid see the creature assigned to them, not the whole world. The lower creature does not see
them automatically, because visibility runs downward. **If Raqib himself is a party to the grievance,
the one a cube larger than him holds it.** The throne stays fixed above the whole chain.

## ٧. The selection rule is not written (A6)

The criteria for who becomes a messenger or an angel are not written, and they must not be invented
here. His words give candidate **sources**, not a selection rule: biography, layer and decisions are
what the rule will be written from. Until it is written, the model carries the rule as undecided with no
value, and a criterion that arrives with a value or with a source it does not have is refused.

## ٨. What this layer does not decide

It does not decide the per-layer visibility rules, the content of the law that limits downward sight,
or the rule that turns state into a choice list. Those belong to the perspective system and to him, and
this document leaves them where they are.

## ٩. The records this layer needs

Three records, and each one carries four things that are never optional: **a start, an end, a reason and
a source.** A record missing any of them is not this layer's record.

**٩-١. The role record.** Who carries and who records: the role, the creature it arose from, and the
biography entry, decision and layer it arose through. Its end is the tick the role stopped, or the word
`open` while it still holds; `open` is this branch's reading of a required field that has no end yet,
and it is named here so it can be reversed rather than read as a blank.

**٩-٢. The pair-assignment record.** Which creature, which Raqib, which Atid, with the four required
things. A creature with no pair-assignment is recorded **absent**, and absent is never written as
covered: the record says there is no pair, not that the pair is fine.

**٩-٣. The mutual-witness record.** One row per direction: which recorder, which witness, with the four
required things. A pair is mutual only when both directions exist, so a pair with one direction is an
incomplete assignment and counts as absent.

**٩-٤. The denominator of this layer.** It is **named creatures recorded in a built world**: the number
of them with a valid pair, over the number of them recorded. It is never population figures and never
the weighted generations, because the creature record exists for the named layer only and the rest of
humanity exists inside weighted generations with no individual records. A valid pair is an active pair-assignment plus both witness directions. This is
this layer's own denominator: it does not touch the twenty-one rows, and it does not touch the field
counts of the seven record types.

**The number at this head is 0 of 0, and that is an undefined fraction, until the named layer itself is
built and inhabited by actual creatures.** It is not zero-percent
coverage and it is not full coverage. Measured, not inferred: a built world carries a world block and
countries, the engine instantiates no creature and no household anywhere, and the stored world file
holds no creature. The denominator is named creatures recorded in a built world, and there are none yet, for three
reasons that are each checked: there is no creature record in a built world to mark, so there is nothing to pair and
nothing to leave unpaired; the only Biography and Household instances in the tree are test fixtures, and
a test fixture is not a recorded world; and the country population figures are not the creature
denominator, so reading them as one would invent a creature record.

**So the denominator waits.** The creature record is this layer's first dependency, and it is being
inventoried on the records branch. Until recorded creatures exist, this layer's coverage is undefined
rather than zero, and no pair is assigned in bulk to fill it. This document does not build the creature
record: two definitions of one thing in one tree is worse than a denominator that waits.

## ١٠. Promotion: how a creature enters this layer (A7)

A creature enters this layer only by **promotion**, and promotion happens **before** the event, not
after it. The triggers he named: an individual word, a decision, a grievance, a building or influence
act, a named support relation, a player entry, an AI displacement and its family, a council seat, or a
messenger or angel role.

The order is fixed: a light creature record is created in the named layer with its source, its tick and
the promotion reason; then the pair is assigned; then the word or the act is recorded. Two things
follow, and both are refusals: **no individual event without a creature**, and **no creature invented
retroactively to cover an old event**. A promotion recorded after the event it covers is not a
promotion.

## ١١. Role is not type (A8)

Messenger and angel are **roles on an existing creature**. They create neither a second creature nor a
new type by inference. Role is separate from type, and the declared types are **human and AI**, from
the entry path only. A record that carries a role without a creature, or that treats a role as a type,
is not this layer's record.

## ١٢. The unnamed do not enter this denominator (A9)

An unnamed human does not enter this denominator at all. It has a computational existence inside its
generation, with no individual identifier and no individual word or decision attributed to it. Counting
the generations here would report a denominator this layer can never cover, and pairing them would
assign witnesses to creatures that have no record.

## ١٣. Coverage is measured in one tree (A10)

This layer's coverage is measured on this branch's own tree, and nowhere else. When the records branch
lands its first real entry, the named-creature denominator there becomes non-zero; **that number is not
adopted here**, and this layer's fraction stays undefined until named creatures exist in the tree this
branch measures. A coverage number that spans two branches is never stated as if it were measured in one
tree, because it was not: a fraction assembled from one tree's numerator and another's denominator is a
claim nobody measured. When the two branches meet in one tree, the fraction is measured again there, at
that head, and reported as a new measurement rather than as a correction of this one.
