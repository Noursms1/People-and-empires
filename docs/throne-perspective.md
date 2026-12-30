---
id: throne-perspective
type: spec
status: spec only, not code and not an implemented interface
measured_against: the engine tree at 041117ffedaf2b46f19dcb231e84b597923804ba
coverage: config/throne-coverage.json
visibility_table: config/throne-visibility.json (measured at 117eaf09137b63306499f4f02b69c3790493f6b6)
decision_record: engine/decisions.py
checks: tests/test_throne_coverage.py, tests/test_visibility.py, tests/test_visibility_table.py
visibility: undecided
---

# منظور العرش: the throne's perspective

**This document is a spec. It is not code, and it is not an implemented interface.** It says what the
throne's perspective must show and do. It adds no screen, no route and no payload, and nothing in the
engine reads this document or `config/throne-coverage.json`. Section 8 says, row by row, which parts
of it the engine tree can supply today and which it cannot, so the spec cannot read as built when it
is not. Section 9 records what the build decided where the spec was silent.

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

Measured on the engine tree at **160e15d602d3774ad7cc4c44a2b0240d72740204**, not on this document, and
re-measured there rather than carried forward: of the fourteen files this table cites, thirteen are
byte-identical to the commit it was first measured at and the fourteenth is `engine/named_layer.py`, whose
cited symbol still resolves, and `tests/test_throne_coverage.py` re-resolves every source at this head. No
row changed status.
That commit carries every record this document describes: the four the build order named first, the
decision record, the speech state, and the named layer's creature record. The commit after it adds these
tables, this document and the coverage checks only, so the engine tree it measured is the engine tree the
branch carries. The machine-readable table is `config/throne-coverage.json`, and
`tests/test_throne_coverage.py` resolves every source it names.

**What this table measures, and what it is not.** It measures whether a value **exists**, one row per
unit or field the spec names. The visibility table in section 10 is **not its comparator**, and this
table is not that one's: these rows are the spec's units and fields, that denominator is the record
types' fields times three, and the two numbers count different things. Neither restates the other, and a
row that reads recorded says the value exists and nothing about who may see it.

**21 unique rows, one denominator.** One row is one unit or one field, and no two rows share an
underlying record, so the covered and the not-covered numbers sit on the same 21.

| | count |
|---|---|
| recorded | 18 |
| derived | 0 |
| absent | 3 |
| of the absent: partial (a part exists, the record does not) | 3 |
| of the absent: absent as a file (the complaint does not exist as a record) | 0 |
| of the absent: nothing at all | 0 |

### ٨-١. The table

| row | what the spec asks for | status | source in the engine tree, or why it is absent |
|---|---|---|---|
| `world` | the world, first zoom level | recorded | `engine/tick.py` `def state(world):` and `world/dummy-world.json` `"reference_year"` |
| `state` | a state, second zoom level | recorded | `engine/tick.py` `class Country:` and `data/fields.csv` `pop_total` |
| `city` | a city, third zoom level | recorded | `engine/places.py` `class City:` and `def in_city(self, city_id: str) -> tuple[str, ...]:` |
| `building` | a building, fourth zoom level | recorded | `engine/places.py` `class Building:` |
| `creature` | the creature itself, fifth zoom level and first arrival field | recorded | `engine/creature.py` `class Biography:` and `engine/works.py` `class CapabilitySnapshot:`, and the named layer's own creature record, `engine/named_layer.py` `class Creature:` |
| `event` | the event, sixth zoom level | recorded | `engine/events.py` `class Event:` and `class EventLog:` |
| `household` | its household | recorded | `engine/household.py` `class Household:` |
| `dependents` | those it supports | absent · partial | the relation is recorded and the two queries exist, `engine/named_layer.py` `class Support:` and `def household_dependents(self, household: str, tick: int) -> dict:`, but the household-membership source and its time are not, so membership history is unknown and the row is not covered |
| `resources` | its resources, and a resource as an atom | recorded | `engine/resources.py` `class Holding:` and `class Holdings:` |
| `decisions` | its decisions, and a decision as an atom | recorded | `engine/decisions.py` `class Decision:`, with the list it was taken on stored beside it |
| `current_state` | its current state | absent · partial | the ascent state and the place only, `engine/creature.py` `STATES = ("not_eligible", "eligible", "requested", "granted", "refused")` and `engine/places.py` `class Position:`, and the named layer records no current state at all |
| `parties` | who the parties to the complaint are | recorded | `engine/complaints.py` `parties: tuple[str, ...]` |
| `relation` | a relation, as an atom | recorded | `engine/household.py` `class Household:` (membership) and `engine/works.py` `class CrossingPermission:` (a recorded crossing) |
| `actor` | who raised it, and who did what | recorded | `engine/events.py` `actor: str` and `engine/complaints.py` `owner: str` |
| `time` | the time, and when | recorded | `engine/events.py` `tick: int` and `engine/complaints.py` `tick: int` |
| `reason` | the reason, and for what reason | recorded | `engine/events.py` `reason: str` and `engine/complaints.py` `reason: str` |
| `evidence` | the evidence attached | recorded | `engine/complaints.py` `evidence: tuple[str, ...]` |
| `class_or_layer` | their class or layer | absent · partial | the layer half is recorded and unknown while its row is undecided, `engine/places.py` `layer_status: str`; the class half is recorded nowhere |
| `place` | their place, and the marker on the original location | recorded | `engine/places.py` `def place(self) -> str:`, the event's `place: str` and the file's `place: str` |
| `what_changed` | what changed afterwards | recorded | `engine/events.py` `class Change:` |
| `position_current` | the complainant at their current location, at building granularity | recorded | `engine/places.py` `def current(self, creature: str) -> Position:` and `def moved_since(self, creature: str, tick: int) -> bool:` |

### ٨-٢. What changed at this head, and one correction

Thirteen rows moved from absent to recorded, and each moved because a record now exists with its source
in the tree: `city`, `building`, `event`, `resources`, `parties`, `actor`, `time`, `reason`,
`evidence`, `place`, `what_changed`, `position_current`, and `decisions` last, when the decision became a record of its own.

**A correction, recorded rather than dropped.** The first measurement, at
`15dcaacdeafd0e769c23a6ddf440bdfb2b8eae81`, said there was no position at any granularity. That was
wider than the measurement itself: a place is written once at entry and never updated, so there is an
old entry location, and what was missing was a current position a location press could move to. The
wording is corrected here and the earlier measurement stays in the table's `previous_measurement`
with its own counts.

### ٨-٣. The absences that matter most

1. **Those a household supports are still not recorded.** Membership is, the dependent flag is not,
   and the displaced-family path is the only place the idea appears at all.
2. **A creature's state is still not a record.** The ascent state and the place are, and health,
   wealth, mood, employment and household standing are not.
3. **Class is recorded nowhere**, so the row the spec words as class or layer is only half covered,
   and the layer half is unknown while "تعريف طبقات العالم" is undecided.
4. **Derived is zero.** Nothing the spec names is computed by a written rule rather than stored. The
   two near misses are world totals in `engine/tick.py` `def summary(world, formulas):` and a
   household's level in `engine/household.py` `def shared_level(household: Household, provider_snapshot: CapabilitySnapshot) -> dict:`, and the spec names neither. If it names one later, that row enters as derived with its rule, never as recorded.

### ٨-٤. What this means for the spec

The records the perspective stands on now exist with their sources: the place units and the
current position, the event, the complaint file, the holding, and the decision. The location press can read a
current place and an incident place today, and the timeline can walk a creature's events in tick
order. There is still no screen, and section ٧ keeps the four absent rows out of any interface rather
than drawing them empty.

## ٩. What the build decided where the spec was silent

Each of these is a decision the records forced and the spec did not settle. They are recorded here so
they can be reversed by name. **Two were flagged as riskier than the rest and carry their limit in the
code; the other seven stand as named.**

### ٩-١. Provisional: a creature is findable while it has a recorded position

This is **not a world rule**, and it must not become one. Its only meaning is that a creature without a
recorded position cannot own a file, and it stands in for a creature registry the tree does not have. Its
only replacement is that registry. `engine/places.py` carries the limit in code rather than in prose
alone: `FINDABILITY = "provisional_position_stand_in"`,
`FINDABILITY_IS_NOT_A_WORLD_RULE = True`, `FINDABILITY_REPLACED_ONLY_BY = "creature_registry"`, and
`FINDABILITY_MEANS = "a creature with no recorded position cannot own a file"`. A later change therefore
has to name the registry it replaces this with, instead of quietly promoting the stand-in into a rule.

### ٩-٢. Two layers on the file, and neither stands for the other

The file carries **two** layers, because the owner's layer now and the incident's layer then are
different facts and one must not answer for the other:

- **the file's layer**, `file_layer`, `file_layer_status`, `file_layer_reason`: the owner's **current**
  layer at the moment of filing, read from the recorded position;
- **the incident's layer**, `incident_layer`, `incident_layer_status`, `incident_layer_reason`: read from
  the event the file points at.

If the owner moved to another layer after the incident, the file's layer is the new one and the incident's
layer stays the incident's. A check records exactly that case, so the two cannot collapse back into one.

### ٩-٣. The other seven

1. **The time on a record is a tick number.** The engine's clock is the tick, so an event, a complaint and
   a decision carry a tick. No wall-clock stamp is invented for any of them.
2. **A move that does not change the place is refused**, so "moved since" means the place changed.
3. **A holding carries an amount or a flow, and a flow carries its unit.** A negative amount is refused
   and a negative flow is a depletion.
4. **A change from a value to the same value is refused** as not a change, and an event that changed
   nothing says `no_change_recorded` instead of carrying an empty list that could read as a change nobody
   found.
5. **The event a complaint points at must involve the owner or a party**, so a file cannot point at an
   unrelated event.
6. **Observation and presence are not built.** They were not among the records he ordered, and the half
   the records can hold today is the half the press keeps: it writes nothing, and the file has no field
   that would record a look.
7. **No geometry.** A place is an identifier and the unit that contains it: no coordinate, no polygon and
   no distance, because none is decided.

## ١٠. Visibility: who may see each field, from which layer and when

Every field answers three questions, not two: whether it is recorded, **who may see it**, and **from
which layer and when**. A field existing in the engine does not mean every player or AI may see it, and
an AI has to decide from its own perspective rather than the throne's, or it knows what it should not
know.

So every record the build order names carries a place for each of its fields, and that place is
**undecided**: there is no default, no guessed policy, and neither "everyone" nor "owner only" is
invented here. A place that answers who, layer or when without the source of the rule that answered it
is refused, so an answer cannot arrive before the rule that owns it. The model itself is being
specified separately and will fill the place; until then every entry is undecided with its rule owner
`UNASSIGNED`.

The place is part of the record from the start, not attached later: `engine/visibility.py` builds one
entry per field when the record is built, the mapping is read-only, and `tests/test_visibility.py`
checks that every field of every record has its entry and that none of them answers anything. A row of
the coverage table that reads recorded therefore says the value exists, and says nothing about who may
see it.

### ١٠-١. The visibility table, on its own denominator

A second table, `config/throne-visibility.json`, kept separate from the 21 rows so that table stays the
measure of whether a value **exists** across heads. The visibility denominator is every field of every
record type the build order names times the three dimensions, so one cell is one dimension of one field.

Measured on the engine tree at **117eaf09137b63306499f4f02b69c3790493f6b6**: **122 fields, 366 cells**.
Per record type: City 3, Building 4, Position 8, Change 4, Event 19, Holding 9, Complaint 15, StateInput
5, Choice 4, Decision 11, SpeechState 8, IdentityField 4, Creature 8, Support 8, RoleAssignment 8,
NamedLayer 4. On those 366 cells: **decided 63, undecided 303, missing and invalid 0**, so **21 of 122
fields** are decided, each
of them for the pair within the previous scope only (section 13).

A field counts as decided only when all three of its cells are: a field whose who is decided while its
when is open is not decided. A cell that answers a question without the rule source that answered it is
not decided either, it is missing and invalid, and it is counted there rather than smoothed into
undecided. Every field added after this enters the denominator, and `tools/make_visibility_table.py`
rebuilds the table from the dataclasses, so a record type that grows a field without a cell fails a check
rather than passing.

**What this table measures, and what it is not.** It measures **who may see each field**, from which
layer and when, one cell per dimension. The 21-row table is **not its comparator**, and this table is not
that one's: the two denominators count different things and neither restates the other. And a field whose
visibility is settled does not mean its value is recorded: dependents, decisions and current_state have
settled visibility in the perspective model while their value coverage in the 21-row table is still
partial, and a row can read recorded while its own visibility is undecided.

For the record, the same denominator at every head it has been measured on. At
`a3a85f084f125a35a16279ee26e78cdfdba46563` it was 52 fields and 156 cells, all undecided; the three
`incident_layer` fields entered by existing, not by being asked for. The decision record added twenty, the
eleven fields of `Decision` plus the five of `StateInput` and the four of `Choice`, taking it from 55
fields and 165 cells to 75 and 225. The speech state added fifteen, seven on the event and the eight of
`SpeechState`, and at `dca5dba2a9ca5c56fdc599b71a222229bf83d948` it was 90 fields and 270 cells with 63
decided. The named layer adds twenty-one more, `IdentityField` 4, `Creature` 9, `Support` 4 and
`NamedLayer` 4, taking the denominator to 111 fields and 333 cells; `Support` then adds `household`,
`ended_tick` and `ended_status`, taking it to 114 fields and 342 cells, and the widening replaces that one
household with `provider_household` and `dependent_household`, which is **one field and three cells**, so
114 to 115 fields and 342 to 345 cells; `type_basis` on the creature takes it to 116 and 348;
and the role-assignment record moves it to 122 fields and 366 cells, because two fields left `Creature` and
eight arrived on `RoleAssignment`. Every one of those entered undecided, so the decided count is still 63.

**Before and after the named layer.** Every one of those twenty-one fields entered **undecided**: they
have their place from their first line and nothing answers it, because no rule with a source has said who
may see a creature's creation source or the identity field that is still unknown. So the denominator grew
by 21 fields and 63 cells and the decided count did not move: **63 decided of 270 undecided before, 63
decided of 270 undecided after**, which reads as 23% of the fields before and 19% of them after. That drop
is the measurement working: a record that arrives enters the denominator by existing, and a share that
looks worse because the tree grew is the honest number.

**What his speech rule settles, and how far.** He reversed the narrowing and gave the rule that answers it
(section 13). The cells it settles are named in `config/pair-scope.json` and generated into the table: the
eight fields of an event it names, `actor`, `parties`, `tick`, `reason`, `changes`, `word`, `language` and
`addressee`, times the three dimensions, so 24 cells decided. The scope is written into every one of them:
**for the pair, within the previous scope only, not for all events and not for all readers**. The five
markers that write an absence, `word_status`, `language_status`, `addressee_status`, `reason_status` and
`changes_status`, **follow their field** by his measurement condition of 30 December 2026: a field read
without its marker cannot tell an absence from an unknown, so the pair that reads the field reads its
marker, and a check holds each of the five to the same rule and scope as the field it belongs to.

**The condition is written, not granted.** A SpeechState field is not settled by appearing in a list of
fields. His limit of 30 December 2026: **a SpeechState cell is decided only if the config carries the
condition explicitly**, so `config/pair-scope.json` holds one written condition per field, the condition
travels into every cell it decides, and `tools/make_visibility_table.py` refuses a flat field list for a
per-state record instead of reading it as a grant. The event's fields stay a list, because his rule names
those fields for the pair outright; the speech state's eight do not.

**Witness is not reader.** Each of the five states of a word has its own read scope rather than one scope
for the pair in general. The eight fields of a speech state are `id`, `event`, `state`, `creature`, `tick`,
`witness`, `status` and `source`. For an **issuance** the speaker's pair is a witness and a reader, and the
addressee is not a reader of it, because the addressee gets a hearing rather than the issuance. For
**hearing**, **understanding**, **acceptance** and **effect** the pair is not a witness at all: it is a
reader and recorder of its own creature's state once the state is established by its source. In all five
the readers are the creature whose state it is, that creature's pair and the throne, and the difference
between the states is written per state in `config/pair-scope.json` rather than assumed from one of them.

## ١١. Open dependencies

Recorded here so they cannot be lost. None of them has a field in the engine yet, and none is built until
its own turn.

1. **The decision record is built** (section 12), as a record of its own, by his ruling of 30 December
   2026. The question it waited on is answered, and the answer is what lets a decision exist with no
   event.
2. **Every effective speech is recorded as an event or a decision.** His rule. No speech record and no
   field for one exists anywhere in the tree; when the decision record lands, an effective speech has to
   land in one of those two records rather than in neither.
3. **Raqib and Atid (رقيب وعتيد) are witnesses to each other's recording.** The speech state now names its
   witness, because his speech rule needs it to say that the pair's presence proves issuance only. An
   **event** and a **decision** still carry no witness field, and adding one to them stays open until he
   says it is that work's turn.
4. **The visibility model**, being specified separately, which fills the undecided place every record
   carries (section 10).

## ١٢. The decision record

His ruling: **a decision is a record of its own**, not a field inside the event. `engine/decisions.py`
carries it, and every field of it has its three undecided visibility cells from its first line.

| field | what it holds |
|---|---|
| id | the decision's identifier |
| actor | the creature that decided, and it must be findable |
| tick | when, on the engine's clock |
| state_inputs | the inputs it was taken on, each naming the record it was read from, the value, and the source that says so, with an unknown input written unknown rather than zero |
| choice_snapshot | the choice list **as it stood**, stored with the decision |
| snapshot_rule, snapshot_rule_status | the written rule that would derive the current list, and `rule_not_written` until one arrives with its source |
| chosen | what was chosen, or nothing when nothing was |
| left | what was left, computed from the snapshot rather than passed in, so it cannot disagree with the list the decision faced |
| reason | why, and a decision without one is refused |
| effect_event | a reference to the event the decision produced, or nothing, because a hesitation, an internal refusal and a choice not carried out produce no event |

The state inputs are the ones his choice-set rule names and no others: layer, place, household,
dependents, resources, capabilities, knowledge, relations, permissions, biography and past decisions. A
choice that was unavailable carries the condition it lacked and the reason it was unavailable, so the list
answers what was available, what was chosen and what was left without guessing afterwards.

The snapshot is stored and the current list is not: the rule that derives it is a named gap until it is
written, so nothing today reads a list as if a rule produced it. When that rule arrives it will read the
same records the snapshot names.

## ١٣. Speech, and the pair that reads it

**PAIR-R1.** His governing rule of 30 December 2026: no word a creature utters is without a watcher over
it. So **every word a creature issues enters the record**, effective or not, grievance or not. The textual
word issued in a recorded speech channel enters now; the internal thought that was never issued does not.

The word as it was issued, its language and its addressee are fields of the event, and where there is no
addressee, no language reading, no change or no recorded reason, **the absence or the unknown is written
explicitly**: `addressee_status` says `none` or `unknown`, `language_status` says `recorded` or `unknown`,
`reason_status` says `recorded`, `none` or `unknown`, and `changes_status` says `recorded`,
`no_change_recorded` or `unknown`. An ambiguous blank is refused, and an unknown is never read as zero or as
a negation.

**The pair's presence proves issuance only.** Issuance, hearing, understanding, acceptance and effect are
five separate states, each with its own record in `engine/speech.py`, and the pair does not witness that
the addressee heard, understood or accepted anything. A state record names the creature whose state it is:
another creature's word has its speaker's pair, and the hearer's pair records its own creature's hearing
and the word's effect on it. The rule therefore does not become a general read of all the world's words,
and an event that does not concern a creature does not enter that creature's pair merely because it
happened in the world.

**Outside speech**, the pair reads the action or decision event concerning its creature whole, with the
five fields: parties, actor, tick, reason and changes. Those five are settled for the pair within that
scope only, not for all events and not for all readers.

**These statements are not general prohibitions.** Two questions stay open in the general visibility table
and are not closed by anything written here: **the addressee reading what reached it**, since the
addressee not being a reader of the issuance says nothing about its reading of the hearing, and
**the speaker reading acceptance**, since the speaker's pair not being a witness to acceptance says
nothing about the speaker reading it. Both are recorded as open, with their own status, in `config/pair-scope.json` under
`not_closed_by_implication`, and a check holds them open: nothing in this file may be read as forbidding
either.

**The original witness.** The pair present at the time of the word is the original witness. A later
reading of a grievance goes through a valid access chain at reading time and **does not transfer the
original testimony to a later pair as if it had been present**. That is a build reading, recorded in
`engine/speech.py` as reversible: `ORIGINAL_WITNESS_IS_A_BUILD_READING` is true, and the constants name
both the original witness and the later reading, so reversing it means changing a named thing.

## ١٤. The named layer's creature record

His answer to the question the inventory ended on: **the creature record is for the named layer only**.
The reconciliation with the design's line that there is no object per human is not a compromise between
the two readings. Being in the world is not a record; an unnamed human has a computational existence
inside its generation and no individual identifier, no word or decision attributed to it, and it does not
enter the pair coverage denominator. So **no record per human, a record per named creature**, and
`engine/named_layer.py` holds it.

**The layer is not a creature.** `NamedLayer` is a container record and an index, with its own id, world,
source and tick, and `NamedCreatures` builds creatures inside it. States and the inner entity are
political entities and stay outside this denominator, which is why it is **named creatures recorded in a
built world** and still reads **0 of 0**: no world has been built, so no creature has been recorded.

**What a creature record holds.**

| field | what it holds |
|---|---|
| id | `named:<world>:<counter>`, the identifier's form fixed at the record's own edge because every record in the tree keys on an identifier and nothing said what it looks like |
| type | `human` or `ai`, from the entry path only, refused outside it |
| creation_source | one of a declared set: `entry`, `displacement`, `promotion`, refused as free text |
| type_basis | where the type came from, recorded with the creation: the entry path, the displacement path, a weighted human generation, an AI sample, or another basis declared by name with its own source |
| created_at | the tick of the creation, required |
| reason | why it was created, and a creation without one is refused |
| identity | five `IdentityField`s: name, sex, birth tick, world of birth, layer of birth |
| household | the household it belongs to, or nothing |

**Identity is written as unknown, not left blank.** Each of the five identity fields carries its own
status and, where nothing says the value, its reason. The four that nothing decides yet are `sex`,
`birth_tick`, `world_of_birth` and `layer_of_birth`, each written `unknown` with the reason it is unknown,
so an unfilled field is never read as zero and never read as a negation. Only `name` arrives with the
entry.

**Support is its own record.** `Support` holds a provider, a dependent, the source that says so and the
tick it started, so a household's dependents are a relation between creatures rather than a flag on a
member. It is a part of the `dependents` row of section 8 and does not cover it: the row asks what a
household supports, and a household still records members with no dependent.

**The order is held by a check.** Promotion happens before the event: the light creature record is created,
then its pair is assigned, then the word or the act is recorded. `PROMOTION_ORDER` names the three steps
and a check refuses any record that claims an earlier one, and `every_event_actor_is_named` refuses an
event whose actor has no creature record to attribute it to.

**In both tables.** The 21-row table does not move: `creature` stays recorded and gains the named layer as
a second source, `dependents` stays absent with the support record named as a part, and `current_state`
stays absent because the named layer records who a creature is, how it was created and what role it holds,
and no current state. The visibility table grows by the twenty-one fields above, all undecided, as
section 10-1 measures before and after.

Twenty-one checks in `tests/test_named_layer_record.py`, and the check in
`tests/test_creature_inventory.py` that was written to fail the day a creature record appeared is inverted
by name rather than deleted.

### ١٤-١. The twenty-one fields, each with the record it belongs to

The named layer's twenty-one fields, named with their record, because a field without its record is a name
with no home and a denominator that cannot be checked:

<!-- named-layer-fields -->
| record | field |
|---|---|
| `IdentityField` | `name` |
| `IdentityField` | `value` |
| `IdentityField` | `status` |
| `IdentityField` | `reason` |
| `Creature` | `id` |
| `Creature` | `type` |
| `Creature` | `creation_source` |
| `Creature` | `type_basis` |
| `Creature` | `created_at` |
| `Creature` | `reason` |
| `Creature` | `identity` |
| `Creature` | `household` |
| `RoleAssignment` | `id` |
| `RoleAssignment` | `creature` |
| `RoleAssignment` | `role` |
| `RoleAssignment` | `source` |
| `RoleAssignment` | `criteria_source` |
| `RoleAssignment` | `start_tick` |
| `RoleAssignment` | `ended_tick` |
| `RoleAssignment` | `ended_status` |
| `Support` | `provider` |
| `Support` | `dependent` |
| `Support` | `source` |
| `Support` | `since_tick` |
| `Support` | `provider_household` |
| `Support` | `dependent_household` |
| `Support` | `ended_tick` |
| `Support` | `ended_status` |
| `NamedLayer` | `id` |
| `NamedLayer` | `world` |
| `NamedLayer` | `source` |
| `NamedLayer` | `created_at` |
<!-- /named-layer-fields -->

That is 4 + 8 + 8 + 8 + 4 = 32, and a check compares this list against the generated table in both directions,
so a field added to a record without a line here fails, and a line here without a field fails.

### ١٤-٢. The one factory, and the three creation paths measured

A creature comes to be in exactly one way: through `NamedCreatures.create`, with a tick and a reason.
His order was to connect that factory to the three creation paths and measure the connection, so the
three paths are named methods and nothing else constructs a creature.

| what is measured | denominator | count |
|---|---|---|
| declared creation paths (`enter`, `displace`, `promote`) that reach the factory | 3 | 3 of 3 |
| creature constructions in the engine, `Creature(...)` | 2 | 1 inside the factory, 1 in the store read, 0 of 2 outside both |

The measurement is taken from the source with `ast`, by `static_factory_measurement()` in
`engine/named_layer.py`, and a check compares this document's two lines against what it returns, so a
path that stops calling the factory, or a construction that appears beside it, fails rather than passes.
**It is a STATIC measurement**: an ast reading of the engine source, which proves that each path's code
reaches the factory, that the factory is the only place a creature is created, and that the only other
construction is the store read that rebuilds a record it already holds, and proves nothing about which
path ran in a given tick. Runtime per path is not measured here and is not claimed.
Each path fixes its own source: `enter` writes `entry` and `human`, `displace` writes `displacement` and
`ai`, and `promote` writes `promotion` for a creature that was already in the world and is now named. A
source outside the declared set is still refused, so no path can be skipped by writing the source by hand.

### ١٤-٣. The four closures

Four things the record left open, closed one at a time, each with its own check.

**The type's basis is recorded with the creation.** A promotion carries the type the creature already
had, and before promotion there is no creature record, so the basis has to be named: a weighted human
generation, an AI sample, or another basis declared by name with its own source. Where the basis is
unknown **the promotion stops** instead of producing a human or an ai by default, and a stopped promotion
leaves no creature behind. The entry and displacement paths record their own basis, the path itself.

**The type source is closed per creation source.** `TYPE_BY_SOURCE` says what each source can produce:
`entry` produces a `human` and nothing else, `displacement` produces an `ai` and nothing else, and
`promotion` carries the type the creature already had, either one. The factory refuses a type the source
cannot produce, with the reason named, so the pairing is a rule in the tree rather than a habit of the
three paths. It is a build reading and it says so: `TYPE_BY_SOURCE_IS_A_BUILD_READING` is true.

**A role is an assignment record, not a field on the creature.** One role per creature was narrower than
the design: a creature can hold council and building, army and another, so `RoleAssignment` is a record of
its own, with the creature, the role, its source, the criteria that allowed it, a start and an end.
**Several roles are held at once**, a repeat of the same role while the first is still open is refused, and
a role that has ended can be held again as a new assignment; the ended one is closed, not deleted. The
creature's `role` and `role_source` fields are **removed**, and a creature's roles at a tick are derived by
`roles_of(creature, tick)` from the assignments rather than stored on it.

**A role's criteria are written before any assignment.** `ROLE_CRITERIA` starts empty, so a role with no
written criteria is refused and its name is not invented; a messenger or an angel does not pass on a
general source while the selection criteria are still open, and `ROLE_CRITERIA_NOT_WRITTEN` names those two
so the refusal says which kind of gap it is. `declare_role_criteria` writes a role's criteria by name with
the source that says so, once.

**Support is a relation, and its households are attribution.** His ruling of 30 December 2026 cancelled
the same-household condition this build had put in: a dependent may be in another household, and either
side may have no recorded household or an unknown one. `Support` now carries `provider_household` and
`dependent_household` instead of a single household, each written as a recorded reference, an explicit
none, or an unknown with its reason, and **neither decides whether the support may exist**. A
cross-household support does not move the dependent into the provider's household and creates no
membership by inference. The two are a **snapshot of attribution at the start**; current membership at the
tick of the question is a different thing, and where membership history is not recorded it is stated
unknown rather than filled from the snapshot.

It also carries when it ended: `ended_status` is `open`, `closed` or `unknown`, a closed support needs its
`ended_tick`, an end before the start is refused, and an open or unknown support carrying an end is
refused as a contradiction.

**Two queries, and they are not the same question.** `household_dependents(household, tick)` is the
household's members receiving valid support from any source; `household_supports(household, tick)` is those
receiving valid support from the household's members, inside the household or outside it. Both count only
support **current at the tick**: a start not exceeding it and no end before it, and an unknown end state
does not count as confirmed current support. Both name their membership basis as current membership only
and their membership history as unknown. **The `dependents` row of section 8 stays absent** until those two
queries, the household-membership source and its time are written and measured; a relation that answers
who supports whom does not answer who a household's dependents are.

**The counter persists and never goes back.** The identifier counter is stored in a file the layer is
built with, so a restart continues instead of starting again, and an identifier in the layer's own form
must be beyond the stored counter: at or below it is refused, above it raises the counter and the raise is
saved. A counter store belonging to another world is refused rather than reused.

### ١٤-٤. The first real entry

His rule of 30 December 2026: **the first inhabiting of the named layer comes from a real entry that
creates the player, the AI it displaces and that AI's family**, not from generating a population to fill a
denominator. `engine/first_entry.py` does exactly that and stops.

- The player is created through `enter`, with `entry` as its source and the entry path as its type basis.
- The displaced AI and each member of its family are created through `displace`, with `displacement` as
  their source and the displacement path as their basis.
- The support inside that family is recorded as `Support` records, each side's household written as a
  recorded reference, an explicit none, or an unknown with its reason.
- **No pair is assigned here.** Promotion order is record, then pair, then the word or the act, and the
  pair belongs to the access layer's own branch, so this module records the creatures and leaves that step
  alone.
- Every name, tick, reason and household is passed in. A missing name, a missing household or a missing
  family is refused rather than filled in, and no place, coordinate or geometry is invented.

**The denominator, and where its four came from.** The four named creatures this build has recorded so far
were created by a **test scenario**: `tests/test_first_entry.py` calls the entry with values written in the
test and a store in a temporary directory the test makes. **So the number 4 belongs to that entry scenario
and not to the current game world**, and a fixture is not a recorded world: no saved world store exists, no
real player's name, family or household has been entered, and nothing in this tree can be counted as a
populated world. The named-creature denominator on this branch is therefore **4 recorded in a scenario and
0 in a world**, and both halves are said, because one without the other is a claim.

The **pair coverage stays on the access layer's branch and is measured on its own tree**; it is not quoted
here and it is not added to this number. A number that spans two branches is not a number measured in one
tree.

**The entry is one operation, and it resumes.** The player, the displaced AI, each family member and the
support inside that family are one entry, so a failure part-way must not let a retry create a second player
or a second family under new numbers. Each entry carries an **entry key**, and the store holds an entry
journal naming the parts already recorded. A retry with the same key resumes at the missing part and says
which parts were missing; an entry that completed creates nothing when it is asked again. A check injects a
failure part-way through and proves both: the parts already recorded survive, the retry names the missing
ones, and the identifiers are still `named:world-1:1` to `named:world-1:4` with no duplicate.

**What a restart keeps, and what it does not.** The store holds the counter, the creature records and the
entry journal. **`Support` and `RoleAssignment` are process memory only**: they are not written to the
store, so a restart loses them, and a world rebuilt from the store has creatures and no relations. That is
stated rather than implied, and it is a gap this branch has not closed.

**Two declarations are global, not per world.** `ROLE_CRITERIA` and the type-basis sources
(`TYPE_BASIS_SOURCES`) live in the module, so a declaration made for one world applies to every world in the
process and is lost on restart. They are a **global design record** of what the rules say, with their
source, and their limits are exactly that: not bound to a world, not saved, not reloadable, and a second
declaration of the same name is refused rather than replacing the first.

The identifiers come from the persistent counter and are written in the same atomic transaction as the
creature records: the four are `named:world-1:1` to `named:world-1:4`, the store's counter is 4 after the
entry, a reopened store continues at 5, and a second entry reuses nothing.
