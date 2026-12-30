---
id: creature-record-inventory
type: inventory
status: inventory only, nothing implemented
measured_against: the engine tree at 9dbc37057599b1c31235da1f20376da0ce766662
---

# The creature record: an inventory before anything is built

His next dependency is the creature record, not pair assignment. This is the inventory his order asks for:
what the tree says a creature is, what creates one, what identifies one, and what a creature record would do
to the three rows that are still only partly recorded. It stops at the inventory, because the definition is
not complete, and it names what is missing rather than filling it.

**Nothing here is implemented.** No creature record type exists, no creature is generated, and no pair is
assigned.

## ١. What a creature is in the tree today: an identifier and nothing else

A creature is a string that other records point at. Eight records key on it, and none of them declares what
a creature is:

| record | where | what it holds about the creature |
|---|---|---|
| biography | `engine/creature.py` `class Biography:` | its parts, across lives, with feeling, deed, decision, reaction and layer |
| capabilities | `engine/works.py` `class CapabilitySnapshot:` | the capabilities it holds, each with its source |
| household | `engine/household.py` `class Household:` | its membership, with one owner and the members in order |
| position | `engine/places.py` `class Position:` | where it is, its layer, the tick and the source |
| events | `engine/events.py` `class Event:` | the actor and the parties |
| decisions | `engine/decisions.py` `class Decision:` | the actor |
| complaints | `engine/complaints.py` `class Complaint:` | the owner and the parties |
| speech states | `engine/speech.py` `class SpeechState:` | the creature whose state it is |

There is no `Creature` type anywhere in `engine/`, and nothing in the engine ever constructs a biography or
a household: the only instances in the tree are fixtures.

## ٢. The design says there is no object per human, and that is the seam

`docs/life-plan-design.md` line 14, in his own words: **"مفيش كائن لكل إنسان"**, every human is inside a
generation and the individual decisions live in the weighted sample and in the named layer only. So the
population model deliberately has no per-person record, while every record in section ١ keys on a creature
identifier that nothing creates.

The named layer is the exception the design allows, and it does not exist yet either: the proposal that
would add it fails on main (`proposals/test_named_layer.py`, "the state carries no named layer yet"). So the
two halves of the tree disagree, and a creature record is the seam between them.

## ٣. Types

- **Human and AI** are named in `engine/entry.py`: a human enters by `invitation` or `login`
  (`ENTRY_MODES`), and every human entry displaces an AI (`AiSlot`) and its family.
- **The displaced AI family** is the only place a creature is described at all: `FamilyMember` carries
  `sex`, `is_minor`, `dependent` and `head`, and `_assignment` turns those into an assignment.
- **The seven worlds' creatures** (ant, human, jinn, sky creatures, angels) are his design decision, and no
  record type declares a type field, so nothing in the tree can hold one. The layer definition row
  "تعريف طبقات العالم" is undecided, so a world-based type could not be assigned today even if the field
  existed.

**Missing:** a declared list of creature types with a source, and the field that holds one.

## ٤. Creation sources

The tree names exactly two, and both are about displacement rather than creation:

1. `engine/entry.py` `class HumanEntry`: a human enters by invitation or sign-in and takes an AI's place.
2. `engine/entry.py` `class FamilyMember`: the displaced AI and its family, dependents included, join the
   hollow.

Nothing else creates a creature. `Biography` takes a `creature_id` from its caller and refuses an empty one;
`Positions.move` needs an identifier that already exists; `tick.build_world` builds countries and no
creatures at all.

**Missing:** a declared set of creation sources with a source each, a factory that is the only way a
creature comes into being, and the tick at which it happened.

## ٥. Identity fields

Only the identifier exists. What is scattered elsewhere is not identity: `FamilyMember` carries `sex`,
`is_minor`, `dependent` and `head`, and it exists only on the displacement path.

**Missing:** a name, a sex that holds off that path, an age or a birth tick, the type from section ٣, the
creation source from section ٤, the id's own form and namespace, and the world and layer a creature is born
into.

## ٦. References

- **biography**: recorded, and keyed by the identifier.
- **household**: recorded, as membership with one owner.
- **place**: recorded, as the current position, with its layer, tick and source.
- **layer**: only per position and per biography part, and written as unknown with the row's reason while
  "تعريف طبقات العالم" is undecided. A creature's own layer is not recorded anywhere.

## ٧. What a creature record would do to the three partly recorded rows, each on its own

**dependents.** The row reads absent and partial because a household records members and no dependent flag,
and the only dependent flag in the tree is `engine/entry.py` `dependent: bool = False` on the displacement
path. A creature record carrying a household role would settle it for every creature; nothing else does,
because support is a relation between creatures and there is nowhere to put it today.

**current_state.** The row reads absent and partial because the ascent state (`engine/creature.py` `STATES`)
and the place are recorded and health, wealth, mood, employment and household standing are not. Those are
per-creature values, so a creature record is the only place they can hang; a creature record that carried
only identity would not move this row at all, and the row must not be reported as moving because a creature
exists.

**class_or_layer.** The row reads absent and partial for two different reasons. The **layer** half could be
carried by a creature record, but the row it depends on is undecided, so it would be written as unknown with
its reason and the row would still not be covered. The **class** half has no source anywhere in the tree, so
a creature record with a class field would be an invented value, not a recorded one. This row cannot be
closed by building the creature record, and saying otherwise would be the smoothing he rejected.

## ٨. Verdict: the definition is incomplete, so this stops here

Missing, named:

1. **The types**, with a source, and the field that holds one.
2. **The creation sources**, as a declared set, with a factory that is the only way a creature comes to be,
   and the tick it happened.
3. **The identity fields**: name, sex, age or birth tick, and the world and layer of birth.
4. **The identifier's own form**, since every record keys on it and nothing says what it looks like.
5. **A source for class**, without which the class half of the class_or_layer row stays absent whatever is
   built.
6. **The reconciliation with the design's own line** that there is no object per human: either the named
   layer is the only place creatures exist, or every human gets a record, and the two readings give very
   different trees.

Until those are answered, building a creature record would mean inventing the definition it is supposed to
record. So the inventory is the deliverable, no creature is generated to fill a denominator, and no pair is
assigned in bulk.

## ٩. The answer, and what was built on it

He answered the question this inventory ended on. **The creature record is for the named layer only.** The
rest of humanity exists inside weighted generations with no individual records: being in the world is not a
record, an unnamed human has a computational existence inside its generation, and it has no individual
identifier, no individual word or decision attributed to it, and it does not enter the pair coverage
denominator.

So the reconciliation is: **no record per human, a record per named creature**, and `engine/named_layer.py`
holds it. The named layer is a container record and an index, not a creature. The types are `human` and
`ai` from the entry path only, a role is separate from the type, the creation sources are a declared set
with one factory and a tick and a reason for every creation, and identity is written as unknown with its
reason rather than filled. Promotion happens before the event: the record, then the pair, then the word or
act.

The check in `tests/test_creature_inventory.py` that was written to fail the day a creature record appeared
is **inverted by name** rather than deleted, and says so where it sits.
