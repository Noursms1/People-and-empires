---
id: throne-perspective
type: spec
status: spec only, not code and not an implemented interface
measured_against: the engine tree at 15dcaacdeafd0e769c23a6ddf440bdfb2b8eae81 (main)
coverage: config/throne-coverage.json
checks: tests/test_throne_coverage.py
---

# منظور العرش: the throne's perspective

**This document is a spec. It is not code, and it is not an implemented interface.** It says what the
throne's perspective must show and do. It adds no module, no class, no payload, no route and no
screen, and nothing in the engine reads this document or `config/throne-coverage.json`. Section 8
says, row by row, which parts of it the engine tree can supply today and which it cannot, so the
spec cannot read as built when it is not.

The throne (العرش) is one seat, and its holder is the one who runs the game. That is decided in the
governance ruling, which is held in its own change and is not restated here.

## ١. The throne inbox

Every grievance or invocation arrives with its file:

- who raised it;
- their place;
- their class or layer;
- the time;
- the reason;
- the evidence attached.

The file is part of the item, not a reference assembled after the fact. An item that arrives without
its file is not in the inbox.

## ٢. The location press

The press moves the perspective instantly to the complainant at their **current** location. If they
have moved since the incident, a marker stays on the **original location of the incident**.

The press reads a position. It does not ask the complainant where they are, and it does not move
them.

## ٣. On arrival

On arrival the perspective shows:

- the creature itself;
- its household and those it supports;
- its resources;
- its decisions;
- its current state;
- who the parties to the complaint are.

## ٤. The timeline

The timeline can be walked back to before the incident and forward again. At any point on it: who did
what, when, for what reason, and what changed afterwards.

## ٥. Zoom

Zoom goes world, then state, then city, then building, then creature, then event.

"Every atom" here means every unit **actually recorded in the simulation**: a creature, a resource, a
decision, a relation, an event. What the model does not represent must not appear as if it exists.

## ٦. Observation changes nothing

Observation alone changes nothing. The complainant does not learn that the throne looked unless
presence is announced.

Any act after observation is classified, before it is done, as exactly one of two things:

- a decision on a written trigger;
- a throne imposition, declared and recorded as an administrative act.

## ٧. The display rule

The perspective shows recorded rows and derived rows only. An absent row appears in the coverage
table as an absence and does not appear in the interface at all: not as a value, and not as a blank
that implies the thing exists.

## ٨. Coverage: what the engine records today

Measured on the engine tree at **15dcaacdeafd0e769c23a6ddf440bdfb2b8eae81** (`main`), not on this
document. The machine-readable table is `config/throne-coverage.json`, and `tests/test_throne_coverage.py`
resolves every source it names.

**21 unique rows, one denominator.** One row is one unit or one field, and no two rows share an
underlying record, so the covered and the not-covered numbers sit on the same 21.

| | count |
|---|---|
| recorded | 5 |
| derived | 0 |
| absent | 16 |
| of the absent: partial (a part exists, the record does not) | 9 |
| of the absent: absent as a file (the complaint does not exist as a record) | 3 |
| of the absent: nothing at all | 4 |

### ٨-١. The table

| row | what the spec asks for | status | source in the engine tree, or why it is absent |
|---|---|---|---|
| `world` | the world, first zoom level | recorded | `engine/tick.py` `def state(world):` and `world/dummy-world.json` `"reference_year"` |
| `state` | a state, second zoom level | recorded | `engine/tick.py` `class Country:` and `data/fields.csv` `pop_total` |
| `city` | a city, third zoom level | absent · partial | no city record: a city is a name only, in `engine/entry.py` `city: str = ""` and `engine/works.py` `cities: dict[str, dict] = field(default_factory=dict)` |
| `building` | a building, fourth zoom level | absent · none | no building unit anywhere; the nearest is a requirement list, `engine/works.py` `REQUIREMENTS = ("site", "resources", "labour", "expertise", "build_time", "operation")` |
| `creature` | the creature itself, fifth zoom level and first arrival field | recorded | `engine/creature.py` `class Biography:` and `engine/works.py` `class CapabilitySnapshot:` |
| `event` | the event, sixth zoom level | absent · partial | no event record; histories only, `engine/works.py` `self.history.append({"action": "extend", "cells": added, "cause": cause})` and `engine/store.py` `CREATE TABLE IF NOT EXISTS tick_log` |
| `household` | its household | recorded | `engine/household.py` `class Household:` |
| `dependents` | those it supports | absent · partial | no dependent flag on a household; one path only, `engine/entry.py` `dependent: bool = False` |
| `resources` | its resources, and a resource as an atom | absent · none | nothing holds a resource; a capability is not one, `engine/works.py` `class CapabilitySnapshot:` |
| `decisions` | its decisions, and a decision as an atom | absent · partial | biography text with no id, time or effect, `engine/creature.py` `class BiographyEntry:` |
| `current_state` | its current state | absent · partial | the ascent state only, `engine/creature.py` `STATES = ("not_eligible", "eligible", "requested", "granted", "refused")` |
| `parties` | who the parties to the complaint are | absent · as a file | the complaint does not exist as a record; the only relation recorded is `engine/household.py` `class Household:` |
| `relation` | a relation, as an atom | recorded | `engine/works.py` `class CrossingPermission:` and `engine/household.py` `class Household:` |
| `actor` | who raised it, and who did what | absent · partial | ownership only: `engine/creature.py` `self.creature_id = creature_id`, `engine/works.py` `"controller": controller` |
| `time` | the time, and when | absent · partial | no per-record time; tick rows only, `engine/store.py` `created_at TEXT NOT NULL` |
| `reason` | the reason, and for what reason | absent · partial | no reason on a complaint or a biography entry; `engine/creature.py` `def request_join(self, target: str, reason: str, evidence: Sequence[str] = ()) -> str:` |
| `evidence` | the evidence attached | absent · as a file | the complaint does not exist; a joining request carries evidence, `engine/creature.py` `"evidence": tuple(evidence)` |
| `class_or_layer` | their class or layer | absent · as a file | no class anywhere; a layer is on a biography part and unknown while its row is undecided, `engine/creature.py` `layer_status: str` |
| `place` | their place, and the marker on the original location | absent · partial | a place written once and never updated, `engine/entry.py` `city: str = ""` and `"joined_place": HOLLOW` |
| `what_changed` | what changed afterwards | absent · none | no before and after per event and no written rule for one; the nearest is a whole-world snapshot, `engine/tick.py` `def state(world):` |
| `position_current` | the complainant at their current location, at building granularity | absent · none | no creature position at any granularity; `engine/entry.py` `city: str = ""` is a name written at entry |

### ٨-٢. The absences that matter most

1. **The complaint file does not exist as a record.** `parties`, `evidence` and `class_or_layer` are
   absent as a file, and the fields the complaint shares with the timeline (`actor`, `time`,
   `reason`, `place`) are absent too. The creature and some places exist elsewhere in the tree, and
   that does not make any field of the complaint covered.
2. **No position at any granularity.** The location press in section ٢ has nothing to read today, at
   building granularity or any other. A creature's place is a city name written at entry and never
   updated.
3. **No building unit.** The fourth zoom level has no record behind it.
4. **No event record.** The sixth zoom level and the whole timeline rest on per-subsystem histories
   with no shared id, actor, time or effect.
5. **No resource holding.** A resource is one of the atoms the spec names, and the engine records
   capabilities instead, which are not the same thing.
6. **A decision is text in a biography.** It has no id, no time, no parties and no stored effect, so
   the perspective cannot open one.
7. **Nothing records what changed afterwards.** Snapshots hold the whole world at a tick, and no
   written rule diffs two of them for the perspective.
8. **Derived is zero.** Nothing the spec names is computed by a written rule rather than stored. The
   two near misses are world totals in `engine/tick.py` `def summary(world, formulas):` and a
   household's level in `engine/household.py` `def shared_level(household: Household, provider_snapshot: CapabilitySnapshot) -> dict:`, and the spec names neither. If it names one later, that row enters as derived with its rule, never as recorded.

### ٨-٣. What this means for the spec

The perspective is bounded by what the engine records, and today that is the world, the state, the
creature, the household and two relations. Everything the throne would act on, a complaint, a
position, an event and a change, is absent, and section ٧ keeps it out of the interface rather than
drawing it empty. Building the perspective therefore starts by building those records, not the
screen.
