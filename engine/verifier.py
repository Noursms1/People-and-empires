"""The verifier: the only thing that turns an accepted message into an act.

A message is not an act. The verifier reads a message through eight checks in a fixed
order, records it in the append-only ledger, and, when the message accepts an offer, queues
one command per clause for the next tick's boundary. The layer never writes a number into
the world state: everything the verifier owns lives in ledger rows, and the only numbers it
touches are the ones a seat asks to change through the policy route, where the engine
already has a lever.

The order the checks run in, and why it is not exactly the paper's order:

  1 schema   (gate 1)  the envelope's shape, from engine/speech.py
  2 identity (gate 2)  the seat exists, the credential is its own, the signature holds
  3 replay   (pre)     same speech_id means the same answer, not a second message
  4 reference(gate 3)  a reply closes on a message that exists, is addressed to the sender,
                       and is still open
  5 legality (gate 4)  the act is allowed in this state, and an accept restates the terms
                       it accepts
  6 capability(gate 5) the quantity is at or below available minus committed, in the right
                       unit, inside the window ceiling, and from a line that has a reading
  7 mechanism(gate 6)  the engine has a way to do this at all
  8 third party(gate7) the affected parties the verifier computes are the ones the message
                       declared

Identity runs before the pre-gates on purpose: an unauthenticated request must not be able
to spend a seat's message quota, or fill the record with replay and duplicate rows that
carry someone else's code. docs/speech-layer.md records that as the one place the paper's
order was changed.

Every refusal is one of the paper's closed codes, and every refusal is written to the
ledger: a seat is held to what it tried, not only to what it did.
"""
from __future__ import annotations

from . import capability, speech

MECHANISMS = {
    ("non_aggression", "none"): {
        "executor": "commit_non_aggression",
        "evidence": "engine_field",
        "field": "war",
        "rule": "a pact is checked against the engine's war field. That field is a stub in "
                "this slice (engine/tick.py:87): the check records what the field says and "
                "labels the stub, and it does not claim a pact is unbreakable",
    },
    ("information", "intel"): {
        "executor": "commit_information",
        "evidence": "ledger_event",
        "rule": "the clause points at records already in the ledger and moves no number",
    },
}

# Why a clause is refused at gate 6. The owner's second correction (30 Dec 2026) is the
# rule these strings follow: war is a real mechanism and `war = 0.0` at engine/tick.py:87 is
# a stub, not a law of the world. So nothing here argues from impossibility. A clause is
# refused because this slice does not build the mechanism that would carry it, and a
# harmful offer is refused because it is not backed by the seat's own resources (gate 5),
# not because the world forbids it.
# Tolerance is a property of the dimension, not of the sender (the owner's ruling, 30 Dec
# 2026: «التسامح في البعد الثالث فقط»). The third dimension allows any image and the record
# carries what was really there; the fourth allows only its own image. A closed list, keyed
# by dimension, and the decision reads the dimension from the record.
MANIFESTATIONS_BY_DIMENSION = {
    "third": ("direct", "ghost", "embodied"),
    "fourth": ("ghost", "embodied"),
}

UNSUPPORTED_RULES = {
    "transfer": "no transfer mechanism is built in this slice: no code moves money, food, energy, people or equipment",
    "loan": "no transfer mechanism is built in this slice, so nothing can be lent or repaid",
    "price": "no price mechanism is built in this slice",
    "quota": "no quota mechanism is built in this slice",
    "access": "no transit mechanism is built in this slice: play/borders.json is display geometry, not ownership",
    "defense_pact": "no military mechanism is built in this slice: war is a stub at engine/tick.py:87, and the stub is not a rule of the world",
    "vote_pledge": "no council voting code is built in this slice: council_seats is a number in the values file that nothing reads",
    "sanction": "no sanction mechanism is built in this slice, and a sanction that is not backed by the seat's own resources is refused at gate 5",
    "withdrawal": "a withdrawal is an act on the ledger, not a clause",
}

# The acts that must answer an existing message, and the ones that must not.
ANSWERING_ACTS = ("accept", "reject", "counter", "withdraw", "close")

POLICY_FIELDS = ("tax", "mil_share", "service_pct")

OPEN_STATUS = "open"
CLOSED_BY_ANSWER = {"accept": "accepted", "reject": "rejected", "withdraw": "withdrawn",
                    "close": "closed"}


def derive_state(rows):
    """The layer's whole state, from the ledger and nothing else.

    Every fact the verifier needs is a fold over the rows: messages and their status,
    commitments and their last check, queued orders and the ones already applied, refusals,
    the per-pair message count per tick, the duplicate keys, and the policy values written
    after the last snapshot. Nothing here is stored twice, so a replay of the ledger and a
    live run cannot disagree.
    """
    st = {"messages": {}, "commitments": {}, "orders": [], "applied": set(),
          "refusals": [], "pairs": {}, "duplicates": {}, "policy": {}, "claims": [],
          "first_answer": {}, "last_seq": 0}
    for row in rows:
        st["last_seq"] = max(st["last_seq"], int(row["seq"]))
        rec = row["record"]
        kind = row["kind"]
        if kind == "speech":
            env = rec["envelope"]
            sid = env["speech_id"]
            st["messages"][sid] = {"envelope": env, "status": OPEN_STATUS,
                                   "tick": int(env["tick"]), "claims": rec.get("claims", [])}
            key = (env["from"], env["to"], env["act"], env["topic"],
                   speech.terms_fingerprint(env["terms"]))
            st["duplicates"].setdefault(key, []).append(sid)
            pair = (env["from"], env["to"], int(env["tick"]))
            st["pairs"][pair] = st["pairs"].get(pair, 0) + 1
            st["claims"].extend(rec.get("claims", []))
            st["first_answer"].setdefault(sid, "accepted")
            if env["act"] in CLOSED_BY_ANSWER and env["reply_to"]:
                target = st["messages"].get(env["reply_to"])
                if target is not None and target["status"] == OPEN_STATUS:
                    target["status"] = CLOSED_BY_ANSWER[env["act"]]
        elif kind == "refusal":
            st["refusals"].append(rec)
            sid = rec.get("speech_id")
            if sid:
                st["first_answer"].setdefault(sid, rec.get("code"))
        elif kind == "order":
            st["orders"].append(rec)
        elif kind == "order_applied":
            st["applied"].add(rec["order_id"])
        elif kind == "commitment_active":
            st["commitments"][rec["commitment_id"]] = dict(rec, status="active", checks=[])
        elif kind == "commitment_checked":
            c = st["commitments"].get(rec["commitment_id"])
            if c is not None:
                c["checks"].append(rec)
                if rec.get("result") == "breached":
                    c["status"] = "breached"
        elif kind == "offer_expired":
            target = st["messages"].get(rec["speech_id"])
            if target is not None and target["status"] == OPEN_STATUS:
                target["status"] = "expired"
        elif kind == "policy":
            st["policy"].setdefault(rec["code"], {})[rec["field"]] = rec["value"]
    return st


class Diplomacy:
    """The verifier, wired to one world and one store."""

    def __init__(self, store, world, worlds, limits, values, formulas):
        self.store = store
        self.world = world
        self.worlds = worlds
        self.world_id = store.world_id
        self.seats = (worlds.seats if hasattr(worlds, "seats") else worlds).get(self.world_id, {})
        self.limits = limits
        self.values = values
        self.formulas = formulas
        # The other end of the boundary, when the server has one: a message the surface
        # received from its buried world lives in that world's ledger, and a reply has to
        # resolve on it. Reading is shared across a channel; writing never is.
        self.peer_stores = {}

    # --- reading -------------------------------------------------------
    def tick(self):
        return int(self.world["world"].get("tick") or 0)

    def rows(self):
        """This world's rows, plus the boundary peer's, so a reply can find its message."""
        rows = list(self.store.ledger_rows())
        for world_id in sorted(self.peer_stores):
            if world_id == self.world_id:
                continue
            if not self.worlds.boundary(self.world_id, world_id):
                continue
            rows.extend(self.peer_stores[world_id].ledger_rows())
        return rows

    def state(self):
        return derive_state(self.rows())

    def transcript(self):
        """The record, as it is: visible, append-only, refusals included."""
        return self.rows()

    def capabilities(self, code):
        st = self.state()
        lines = capability.engine_lines(self.world, code, self.tick(), self.values,
                                        self.formulas)
        for commitment in st["commitments"].values():
            if commitment["from"] != code or commitment["status"] != "active":
                continue
            line = lines.get(commitment["resource"])
            if line is not None and isinstance(line["available"], (int, float)):
                line["committed"] = line["committed"] + commitment["quantity"]
        own = [sid for sid, m in st["messages"].items()
               if code in (m["envelope"]["from"], m["envelope"]["to"])]
        taken = sum(len(c.get("references") or []) for c in st["commitments"].values()
                    if c["from"] == code and c["status"] == "active")
        available = max(0, min(len(own) - taken, int(self.limits["intel_cap"])))
        lines["intel"] = {"resource": "intel", "unit": "references", "available": available,
                          "committed": 0.0,
                          "expires_tick": capability.expires_tick(self.tick(), self.values),
                          "basis": ["speech_ledger"], "coverage": "known",
                          "no_reading": False,
                          "rule": "records the seat holds, less the ones already promised"}
        return lines

    # --- writing -------------------------------------------------------
    def _refuse(self, verdict, raw=None):
        """Write a refusal to the ledger and return it."""
        record = {"verdict": verdict}
        if isinstance(raw, dict):
            record["attempt"] = {k: raw.get(k) for k in
                                 ("speech_id", "tick", "from", "to", "act", "topic",
                                  "reply_to", "body")}
        self.store.append_ledger("refusal", record,
                                 speech_id=verdict.get("speech_id"),
                                 tick=verdict.get("tick"))
        return verdict

    def send(self, raw, key):
        """Check one message through the eight steps, then record it."""
        limits = self.limits
        tick = self.tick()

        # 1 schema
        envelope, bad = speech.validate(raw, limits)
        if bad:
            if isinstance(raw, dict) and isinstance(raw.get("tick"), int):
                bad["tick"] = raw["tick"]
            return self._refuse(bad, raw if isinstance(raw, dict) else None)

        sid = envelope["speech_id"]

        # 2 identity: which world this is, which world each party is in, and the channel
        bad = self._worlds_and_channel(envelope)
        if not bad:
            bad = self._identity_of_the_speaker(envelope, sid, envelope["tick"])
        if bad:
            return self._refuse(bad, raw)
        rows = self.store.seat_rows()
        holder = None
        for row in rows:
            if row["code"] == envelope["from"]:
                holder = row
        if holder is None or not key or holder["key"] != key:
            return self._refuse(speech.refusal(
                "NOT_AUTHORIZED", speech.GATE_IDENTITY, "credential",
                "the key of seat " + envelope["from"], "a different key or none",
                "a message is written by the seat whose key signs it, and by no other",
                sid, envelope["tick"]), raw)
        if not speech.signature_ok(envelope, holder["key"]):
            return self._refuse(speech.refusal(
                "NOT_AUTHORIZED", speech.GATE_IDENTITY, "sig",
                "the seat's signature over the envelope", "a signature that does not verify",
                "the signature is what binds the words to the seat", sid, envelope["tick"]),
                raw)
        seat = self.seats[envelope["from"]]
        if seat.muted:
            return self._refuse(speech.refusal(
                "SEAT_MUTED", speech.GATE_IDENTITY, "from", "a seat with a voice",
                "muted", "a watched seat holds no offer", sid, envelope["tick"]), raw)

        st = self.state()

        # 3 replay
        if sid in st["first_answer"]:
            return self._refuse(speech.refusal(
                "REPLAY", speech.GATE_PRE, "speech_id", "a new reference",
                "a reference already answered with " + str(st["first_answer"][sid]),
                "the same reference is the same message, not a second one",
                sid, envelope["tick"]), raw)

        # 3b duplicate
        dup_key = (envelope["from"], envelope["to"], envelope["act"], envelope["topic"],
                   speech.terms_fingerprint(envelope["terms"]))
        window = int(limits["duplicate_window_ticks"])
        for other in st["duplicates"].get(dup_key, []):
            other_tick = st["messages"][other]["tick"]
            if abs(int(envelope["tick"]) - other_tick) <= window:
                return self._refuse(speech.refusal(
                    "DUPLICATE", speech.GATE_PRE, "terms",
                    "a message that says something new", other,
                    "the same from, to, act, topic and clauses inside %d ticks" % window,
                    sid, envelope["tick"]), raw)

        # 3c rate
        pair = (envelope["from"], envelope["to"], int(envelope["tick"]))
        cap = int(limits["messages_per_pair_per_tick"])
        if st["pairs"].get(pair, 0) >= cap:
            return self._refuse(speech.refusal(
                "RATE_LIMITED", speech.GATE_PRE, "from/to",
                "at most %d messages to one seat in one tick" % cap,
                st["pairs"].get(pair, 0), "a pair has a message ceiling per tick",
                sid, envelope["tick"]), raw)

        # 4 reference
        original = None
        if envelope["reply_to"]:
            original = st["messages"].get(envelope["reply_to"])
            if original is None:
                return self._refuse(speech.refusal(
                    "STALE_REFERENCE", speech.GATE_REFERENCE, "reply_to",
                    "a message in the record", envelope["reply_to"],
                    "a reply closes on a message that exists", sid, envelope["tick"]), raw)
            if original["envelope"]["to"] != envelope["from"]:
                return self._refuse(speech.refusal(
                    "NOT_ADDRESSEE", speech.GATE_REFERENCE, "reply_to",
                    "a message addressed to " + envelope["from"],
                    "a message addressed to " + original["envelope"]["to"],
                    "only the seat a message was sent to answers it", sid, envelope["tick"]),
                    raw)
            if original["status"] != OPEN_STATUS:
                return self._refuse(speech.refusal(
                    "STALE_REFERENCE", speech.GATE_REFERENCE, "reply_to",
                    "an open message", original["status"],
                    "a message that is closed cannot be answered again",
                    sid, envelope["tick"]), raw)
        elif envelope["act"] in ANSWERING_ACTS:
            return self._refuse(speech.refusal(
                "SCHEMA_INVALID", speech.GATE_REFERENCE, "reply_to",
                "the message this answers", "null",
                "an answering act closes on the message it answers", sid, envelope["tick"]),
                raw)

        # 5 legality
        bad = self._legality(envelope, original, seat, st)
        if bad:
            return self._refuse(bad, raw)

        # 6 capability
        bad = self._capability_gate(envelope, st)
        if bad:
            return self._refuse(bad, raw)

        # 7 mechanism
        for i, clause in enumerate(envelope["terms"]):
            if (clause["clause"], clause["resource"]) in MECHANISMS:
                continue
            return self._refuse(speech.refusal(
                "UNSUPPORTED_MECHANISM", speech.GATE_MECHANISM, "terms[%d]" % i,
                "a clause the engine can execute", clause["clause"] + " " + clause["resource"],
                UNSUPPORTED_RULES.get(clause["clause"], "no mechanism in the engine"),
                sid, envelope["tick"]), raw)

        # 8 third party
        affected = self._affected(envelope, st)
        declared = set(envelope["third_parties"])
        undeclared = sorted(affected - declared)
        if undeclared:
            return self._refuse(speech.refusal(
                "THIRD_PARTY_UNDECLARED", speech.GATE_THIRD_PARTY, "third_parties",
                "every affected party declared: " + ", ".join(sorted(affected)),
                ", ".join(undeclared),
                "the verifier computes who an agreement touches; the sender does not get to decide",
                sid, envelope["tick"]), raw)

        # recorded
        claims = self._check_claims(envelope)
        # The sender and the image are two fields, never one. `sender` is what the server
        # verified against a seat key; `manifestation` is what the receiving world sees.
        # The image never stands in for the sender, so every accounting built on this row
        # is accounting against the seat that spoke.
        link = self.store.player_of(envelope["from_counterpart"]) if envelope["from_counterpart"] else None
        record = {"envelope": envelope, "sender": envelope["from"],
                  "counterpart": envelope["from_counterpart"], "player": link,
                  "manifestation": envelope["manifestation"],
                  "as_seen": {"by_world": envelope["to_world"],
                              "shape": envelope["manifestation"]},
                  "claims": claims, "third_parties": sorted(affected)}
        self.store.append_ledger("speech", record, speech_id=sid, tick=envelope["tick"])
        if envelope["act"] == "allegiance":
            # A directional relation between two worlds, recorded and nothing more. What
            # allegiance changes about who speaks for whom is an open question, so it is
            # not turned into an influence number here or anywhere else.
            self.store.append_ledger("allegiance", {
                "speech_id": sid, "from": envelope["from"], "to": envelope["to"],
                "from_world": envelope["world"], "to_world": envelope["to_world"],
                "direction": "follows", "derived": "nothing: how allegiance changes speech is open",
            }, speech_id=sid, tick=envelope["tick"])
        if envelope["act"] == "accept":
            self._queue_orders(envelope)
        return {"ok": True, "speech_id": sid, "act": envelope["act"],
                "status": CLOSED_BY_ANSWER.get(envelope["act"], "recorded"),
                "claims": claims, "third_parties": sorted(affected)}

    def _worlds_and_channel(self, envelope):
        """Gate 2's world half: both parties resolved, and the channel named honestly.

        A message is filed in the sender's world and says which world it is addressed to.
        A world and its surface are two ends of one channel, so speech crosses the boundary
        and the row records which side it came from. Two worlds that are neither the same
        nor parent and child have no channel, and a message between them is refused.
        """
        sid, tick = envelope["speech_id"], envelope["tick"]
        if envelope["world"] != self.world_id:
            return speech.refusal(
                "WRONG_WORLD", speech.GATE_IDENTITY, "world", self.world_id, envelope["world"],
                "a message is filed in the world it is written in", sid, tick)
        from_world = self.worlds.world_of(envelope["from"])
        to_world = self.worlds.world_of(envelope["to"])
        if from_world is None:
            return speech.refusal(
                "UNKNOWN_SEAT", speech.GATE_IDENTITY, "from", "a seat in some world",
                envelope["from"], "a code that is a seat in no world cannot speak", sid, tick)
        if to_world is None:
            return speech.refusal(
                "UNKNOWN_SEAT", speech.GATE_IDENTITY, "to", "a seat in some world",
                envelope["to"], "a message goes to a seat, and every seat is in a world",
                sid, tick)
        if from_world != self.world_id:
            return speech.refusal(
                "WRONG_WORLD", speech.GATE_IDENTITY, "from", "a seat of " + self.world_id,
                envelope["from"] + " is a seat of " + str(from_world),
                "the sender belongs to the world the message is filed in", sid, tick)
        if envelope["to_world"] != to_world:
            return speech.refusal(
                "WRONG_WORLD", speech.GATE_IDENTITY, "to_world", to_world, envelope["to_world"],
                "the addressee's world is the world it is a seat in", sid, tick)
        if from_world == to_world:
            if envelope["scope"] != "world":
                return speech.refusal(
                    "WRONG_WORLD", speech.GATE_IDENTITY, "scope", "world", envelope["scope"],
                    "both parties are in one world, so the message travels inside it",
                    sid, tick)
            return None
        if not self.worlds.boundary(from_world, to_world):
            return speech.refusal(
                "WRONG_WORLD", speech.GATE_IDENTITY, "to_world", "a world with a channel to "
                + self.world_id, to_world,
                "there is no channel between these two worlds: a world and its surface are "
                "two ends of one, and nothing else is", sid, tick)
        if envelope["scope"] != "boundary":
            return speech.refusal(
                "WRONG_WORLD", speech.GATE_IDENTITY, "scope", "boundary", envelope["scope"],
                "the two parties are in different worlds, so the message crosses a boundary",
                sid, tick)
        allowed = self._manifestations(from_world, to_world)
        if envelope["manifestation"] not in allowed:
            return speech.refusal(
                "NOT_AUTHORIZED", speech.GATE_IDENTITY, "manifestation",
                " or ".join(allowed), envelope["manifestation"],
                "what the receiving world sees is not the sender's to choose beyond its own "
                "dimension: the fourth sees the third, and the third sees the fourth only "
                "as a ghost or embodied", sid, tick)
        return None

    def _identity_of_the_speaker(self, envelope, sid, tick):
        """Two layers, checked as two: the counterpart exists here, and its player is real.

        A human seat speaks through a counterpart, and that counterpart is a row linking a
        player to a world to a code. The row is the link; nothing here reads a name or a
        position to work it out. An AI seat speaks as itself: it has no player, and the
        record says so by leaving the two fields empty rather than inventing one.
        """
        seat = self.seats.get(envelope["from"])
        links = {row["counterpart_id"]: row for row in self.store.counterpart_rows()}
        given = envelope["from_counterpart"]
        if seat is not None and seat.human:
            if not given:
                return speech.refusal(
                    "NOT_AUTHORIZED", speech.GATE_IDENTITY, "from_counterpart",
                    "the counterpart of a human seat", None,
                    "a human seat speaks through its counterpart in this world", sid, tick)
        if not given:
            return None
        link = links.get(given)
        if link is None or link["world_id"] != self.world_id or link["code"] != envelope["from"]:
            return speech.refusal(
                "NOT_AUTHORIZED", speech.GATE_IDENTITY, "from_counterpart",
                "a counterpart of " + envelope["from"] + " in " + self.world_id, given,
                "the counterpart is a row in this world, and it points at this seat", sid, tick)
        if self.store.player_of(given) is None:
            return speech.refusal(
                "NOT_AUTHORIZED", speech.GATE_IDENTITY, "from_counterpart",
                "a counterpart linked to a registered player", given,
                "a counterpart with no player behind it has nobody to account to", sid, tick)
        return None

    def _manifestations(self, from_world, to_world):
        """What a sender may appear as, keyed by the dimension it speaks from.

        The owner's ruling, 30 Dec 2026: «التسامح في البعد الثالث فقط.» The key is not who
        the sender is and not what it claims; it is the dimension the sender speaks from, and
        the dimension is read from the record (which world the seat is in), never from the
        claim.

        The third dimension tolerates: a surface seat may appear as anything, because a
        reptile wearing a human on the surface is the rule of the world and the record is
        what exposes it later. The fourth dimension does not: a buried seat may appear only
        as itself, ghost or embodied, and never as a surface being. Inside one world a seat
        appears as itself: direct.
        """
        if from_world == to_world:
            return ("direct",)
        sender = self.worlds.worlds.get(from_world)
        dimension = "fourth" if sender is not None and sender.kind == "subsurface" else "third"
        return MANIFESTATIONS_BY_DIMENSION[dimension]

    def _legality(self, envelope, original, seat, st):
        act = envelope["act"]
        if int(envelope["tick"]) != self.tick():
            return speech.refusal(
                "ILLEGAL_ACT", speech.GATE_LEGALITY, "tick",
                "the world's current tick, %d" % self.tick(), envelope["tick"],
                "a message belongs to the tick it is written in: a back-dated message "
                "would escape the duplicate window and the offer's lapse",
                envelope["speech_id"], envelope["tick"])
        if act == "accept":
            if original["envelope"]["act"] not in ("offer", "counter"):
                return speech.refusal(
                    "ILLEGAL_ACT", speech.GATE_LEGALITY, "reply_to",
                    "an offer or a counter", original["envelope"]["act"],
                    "an acceptance accepts an offer, not a statement",
                    envelope["speech_id"], envelope["tick"])
            if original["envelope"]["terms"] != envelope["terms"]:
                return speech.refusal(
                    "ILLEGAL_ACT", speech.GATE_LEGALITY, "terms",
                    "the clauses of the message being accepted", "different clauses",
                    "an acceptance cannot accept terms it does not restate",
                    envelope["speech_id"], envelope["tick"])
            if original["envelope"]["topic"] != envelope["topic"]:
                return speech.refusal(
                    "ILLEGAL_ACT", speech.GATE_LEGALITY, "topic",
                    original["envelope"]["topic"], envelope["topic"],
                    "an acceptance keeps the subject it accepts",
                    envelope["speech_id"], envelope["tick"])
        elif act == "withdraw":
            if original["envelope"]["from"] != envelope["from"]:
                return speech.refusal(
                    "ILLEGAL_ACT", speech.GATE_LEGALITY, "reply_to",
                    "a message of your own", "a message of " + original["envelope"]["from"],
                    "a seat withdraws what it said, not what it heard",
                    envelope["speech_id"], envelope["tick"])
        elif act in ("reject", "counter"):
            if original["envelope"]["act"] not in ("offer", "counter"):
                return speech.refusal(
                    "ILLEGAL_ACT", speech.GATE_LEGALITY, "reply_to",
                    "an offer or a counter", original["envelope"]["act"],
                    "a reply answers an offer, not a statement",
                    envelope["speech_id"], envelope["tick"])
        elif act == "offer":
            if envelope["reply_to"] is not None:
                return speech.refusal(
                    "ILLEGAL_ACT", speech.GATE_LEGALITY, "reply_to", "null",
                    envelope["reply_to"],
                    "a new offer starts a conversation; a counter answers one",
                    envelope["speech_id"], envelope["tick"])
        # an observer holds no vote, whatever the clause says
        if seat.layer == "light":
            for i, clause in enumerate(envelope["terms"]):
                if clause["clause"] == "vote_pledge":
                    return speech.refusal(
                        "NOT_AUTHORIZED", speech.GATE_LEGALITY, "terms[%d].clause" % i,
                        "a clause this seat may sign", "vote_pledge",
                        "the values file makes a light seat an observer: no vote and no proposal",
                        envelope["speech_id"], envelope["tick"])
        return None

    def _capability_gate(self, envelope, st):
        lines = self.capabilities(envelope["from"])
        ceiling = int(self.limits["window_max_ticks"])
        for i, clause in enumerate(envelope["terms"]):
            resource = clause["resource"]
            where = "terms[%d]" % i
            if resource == "none":
                if clause["quantity"] != 0:
                    return speech.refusal(
                        "SCHEMA_INVALID", speech.GATE_CAPABILITY, where + ".quantity",
                        "zero for a clause that carries no resource", clause["quantity"],
                        "a clause without a resource has no amount",
                        envelope["speech_id"], envelope["tick"])
                continue
            if clause["unit"] not in speech.UNITS.get(resource, ()):
                return speech.refusal(
                    "UNIT_MISMATCH", speech.GATE_CAPABILITY, where + ".unit",
                    " or ".join(speech.UNITS.get(resource, ("",))), clause["unit"],
                    "the unit is bound to the resource", envelope["speech_id"], envelope["tick"])
            span = int(clause["window"]["end_tick"]) - int(clause["window"]["start_tick"])
            if span > ceiling:
                return speech.refusal(
                    "OVER_CAP", speech.GATE_CAPABILITY, where + ".window",
                    "a window of at most %d ticks" % ceiling, span,
                    "a clause runs for at most one game year",
                    envelope["speech_id"], envelope["tick"])
            line = lines.get(resource)
            if resource in capability.NO_ENGINE_LINE:
                # No engine line at all: the amount is not the question, the mechanism is,
                # and gate 6 refuses it there. A resource the engine does read, with an
                # input missing, is a different case and is refused here.
                continue
            if line is None or line["no_reading"] or line["available"] is None:
                return speech.refusal(
                    "OVER_CAP", speech.GATE_CAPABILITY, where + ".quantity",
                    "a line with a reading behind it", "no_reading",
                    (line or {}).get("rule") or "the engine has no reading for this resource",
                    envelope["speech_id"], envelope["tick"])
            free = line["available"] - line["committed"]
            if clause["quantity"] > free:
                return speech.refusal(
                    "OVER_CAP", speech.GATE_CAPABILITY, where + ".quantity",
                    "at most %s %s free on this line" % (free, line["unit"]),
                    clause["quantity"], line["rule"],
                    envelope["speech_id"], envelope["tick"])
            if resource == "intel":
                refs = clause.get("references") or []
                if len(refs) != int(clause["quantity"]):
                    return speech.refusal(
                        "SCHEMA_INVALID", speech.GATE_CAPABILITY, where + ".references",
                        "%d references, the clause's quantity" % int(clause["quantity"]),
                        len(refs), "an information clause names the records it shares",
                        envelope["speech_id"], envelope["tick"])
                for ref in refs:
                    target = st["messages"].get(ref)
                    if target is None or envelope["from"] not in (
                            target["envelope"]["from"], target["envelope"]["to"]):
                        return speech.refusal(
                            "STALE_REFERENCE", speech.GATE_CAPABILITY, where + ".references",
                            "records the seat holds", ref,
                            "a seat shares what it holds, and only what the record holds",
                            envelope["speech_id"], envelope["tick"])
        return None

    def _affected(self, envelope, st):
        """Who an agreement touches, computed from the clauses and the record."""
        affected = set()
        for clause in envelope["terms"]:
            if clause["clause"] == "information":
                for ref in clause.get("references") or []:
                    target = st["messages"].get(ref)
                    if target is None:
                        continue
                    env = target["envelope"]
                    affected.add(env["from"])
                    affected.add(env["to"])
            if clause["clause"] == "withdrawal" and envelope["reply_to"]:
                target = st["messages"].get(envelope["reply_to"])
                if target is not None:
                    affected.add(target["envelope"]["from"])
                    affected.add(target["envelope"]["to"])
        affected.discard(envelope["from"])
        affected.discard(envelope["to"])
        return affected

    def _check_claims(self, envelope):
        """A claim about the world is checked and recorded; free text is never a claim."""
        out = []
        country = capability.country(self.world, envelope["from"])
        for claim in envelope["claims"]:
            actual = getattr(country, claim["field"], None) if country is not None else None
            if actual is None:
                result = "UNVERIFIABLE"
            elif actual == claim["value"]:
                result = "TRUE"
            else:
                result = "FALSE"
            out.append({"field": claim["field"], "value": claim["value"],
                        "actual": actual, "result": result,
                        "tick": claim.get("tick", envelope["tick"])})
        return out

    def _queue_orders(self, envelope):
        """One command per clause, for the next tick's boundary, in a fixed order."""
        for i, clause in enumerate(envelope["terms"]):
            mechanism = MECHANISMS.get((clause["clause"], clause["resource"]))
            if mechanism is None:
                continue
            self.store.append_ledger("order", {
                "order_id": "%s#%d" % (envelope["speech_id"], i),
                "executor": mechanism["executor"],
                "speech_id": envelope["speech_id"],
                "from": envelope["from"], "to": envelope["to"],
                "clause_index": i, "clause": clause,
                "due_tick": int(envelope["tick"]) + 1,
            }, speech_id=envelope["speech_id"], tick=envelope["tick"])

    def apply_policy(self, code, patch):
        """A seat's own levers, through the verifier, into the record."""
        seat = self.seats.get(code)
        if seat is None:
            elsewhere = self.worlds.world_of(code) if hasattr(self.worlds, "world_of") else None
            return speech.refusal("WRONG_WORLD" if elsewhere else "UNKNOWN_SEAT",
                                  speech.GATE_IDENTITY, "from", "a seat in this world", code,
                                  "only a seat in this world has a lever here",
                                  None, self.tick())
        if seat.muted:
            return speech.refusal("SEAT_MUTED", speech.GATE_IDENTITY, "from",
                                  "a seat with a voice", "muted",
                                  "a watched seat changes nothing", None, self.tick())
        bounds = self.limits["policy_bounds"]
        country = capability.country(self.world, code)
        applied = {}
        for field, value in (patch or {}).items():
            if field not in POLICY_FIELDS:
                return speech.refusal("SCHEMA_INVALID", speech.GATE_SCHEMA, field,
                                      "one of " + ", ".join(POLICY_FIELDS), field,
                                      "a policy key is one of the three the engine runs",
                                      None, self.tick())
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                return speech.refusal("SCHEMA_INVALID", speech.GATE_SCHEMA, field,
                                      "a number", value, "a lever takes a number",
                                      None, self.tick())
            low, high = bounds[field]
            value = max(low, min(high, float(value)))
            setattr(country, field, value)
            applied[field] = value
            self.store.append_ledger("policy", {"code": code, "field": field,
                                               "value": value, "bounds": [low, high]},
                                     speech_id=None, tick=self.tick())
        return {"ok": True, "code": code, "applied": applied}

    # --- the tick boundary ---------------------------------------------
    def boundary(self, tick_no):
        """Expire, apply, and check: the only place an accepted message becomes an act.

        Called at the start of the next tick, before the engine advances, so an order due
        for this tick is in force for it. Writes ledger rows only: no world number moves.
        """
        tick_no = int(tick_no)
        st = self.state()
        lapse = int(self.limits["offer_lapse_ticks"])

        for sid in sorted(st["messages"]):
            message = st["messages"][sid]
            if message["status"] != OPEN_STATUS:
                continue
            if message["envelope"]["act"] not in ("offer", "counter"):
                continue
            if tick_no - message["tick"] >= lapse:
                self.store.append_ledger("offer_expired",
                                         {"speech_id": sid, "offered_tick": message["tick"],
                                          "expired_tick": tick_no},
                                         speech_id=sid, tick=tick_no)

        for order in sorted(st["orders"], key=lambda o: (int(o["due_tick"]), o["order_id"])):
            if order["order_id"] in st["applied"]:
                continue
            if int(order["due_tick"]) > tick_no:
                continue
            clause = order["clause"]
            commitment_id = "c:%s:%d" % (order["speech_id"], int(order["clause_index"]))
            self.store.append_ledger("order_applied",
                                     {"order_id": order["order_id"],
                                      "commitment_id": commitment_id,
                                      "applied_tick": tick_no},
                                     speech_id=order["speech_id"], tick=tick_no)
            self.store.append_ledger("commitment_active", {
                "commitment_id": commitment_id,
                "speech_id": order["speech_id"],
                "from": order["from"], "to": order["to"],
                "clause": clause["clause"], "resource": clause["resource"],
                "quantity": clause["quantity"], "unit": clause["unit"],
                "start_tick": int(clause["window"]["start_tick"]),
                "end_tick": int(clause["window"]["end_tick"]),
                "evidence": clause["evidence"],
                "references": clause.get("references") or [],
                "active_tick": tick_no,
            }, speech_id=order["speech_id"], tick=tick_no)

        st = self.state()
        for commitment_id in sorted(st["commitments"]):
            commitment = st["commitments"][commitment_id]
            if commitment["status"] not in ("active", "held"):
                continue
            if tick_no < commitment["start_tick"] or tick_no > commitment["end_tick"]:
                continue
            if any(c["tick"] == tick_no for c in commitment["checks"]):
                continue
            result, value, limit = self._check_commitment(commitment, st)
            self.store.append_ledger("commitment_checked", {
                "commitment_id": commitment_id, "tick": tick_no,
                "result": result, "value": value, "limit": limit,
                "evidence": commitment["evidence"],
                "stub": "war is a stub in this slice" if commitment.get("clause") == "non_aggression" else None,
            }, speech_id=commitment["speech_id"], tick=tick_no)
        return self.state()

    def _check_commitment(self, commitment, st):
        """A clause is checked against the evidence it named, every tick of its window."""
        if commitment["evidence"] == "engine_field":
            country = capability.country(self.world, commitment["from"])
            value = getattr(country, MECHANISMS[(commitment["clause"], commitment["resource"])]
                            ["field"], None) if country is not None else None
            if value is None:
                return "unverifiable", None, 0
            return ("held" if value == 0 else "breached"), value, 0
        if commitment["evidence"] == "ledger_event":
            missing = [r for r in commitment["references"] if r not in st["messages"]]
            return ("held" if not missing else "breached"), len(missing), 0
        return "unverifiable", None, 0
