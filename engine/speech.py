"""The speech layer's closed vocabulary, its envelope, and its parameter file.

Three owners, from the design paper: the engine owns the numbers, the layer owns the
talk, the verifier owns the act. This module is the talk's shape and nothing else: the
closed lists a message is checked against, the envelope's validation (gate 1), the
canonical bytes a seat signs, and the refusal envelope with its closed codes.

Every threshold is read from ``config/speech/<version>.json``, resolved once per world.
It is a separate file from ``config/values`` because v0.4.1 is signed and locked: adding
keys to a signed archive would break the lock every world created on it is pinned to. The
speech file carries its own lock in ``config/speech/locks.json``.

What is closed and what is free, from the paper: the act, the topic, the clause, the
resource, the unit, the window bounds, the condition, the evidence, the penalty kind, the
persona traits, the relation event kinds and the refusal codes are closed. ``body`` is the
only free text, and nothing inside it is a clause, binding, or checkable claim.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPEECH_DIR = ROOT / "config" / "speech"

ACTS = ("offer", "counter", "accept", "reject", "inform", "demand", "threat",
        "withdraw", "close",
        # The owner's second correction (30 Dec 2026): allegiance is a directional
        # relation between two worlds, so it is a message type of its own. It is recorded
        # and nothing is derived from it: how allegiance changes who speaks for whom is an
        # open question, and it is not built as a hidden influence number.
        "allegiance")
# The acts whose terms are empty: a message that reports, one that ends, and one that
# declares a relation rather than a clause.
ACTS_WITHOUT_TERMS = ("inform", "close", "allegiance")

# The channel a message travels on. A world is not sealed: the boundary between a world
# and its surface carries speech, and the owner said so in his second correction.
SCOPES = ("world", "boundary")

# What the receiving side sees. Perception is not symmetric (the owner's third rule, 30 Dec
# 2026): the fourth dimension sees the third, and the third sees the fourth only as a ghost
# or embodied. `direct` is what a seat in the same world sees, and what the buried entity
# sees of the surface. The image never replaces the sender: the record carries both.
MANIFESTATIONS = ("direct", "ghost", "embodied")

TOPICS = ("money", "food", "energy", "transit", "security", "territory",
          "institutions", "apology", "other")

CLAUSES = ("transfer", "loan", "price", "quota", "access", "non_aggression",
           "defense_pact", "vote_pledge", "sanction", "withdrawal", "information")

# ``none`` is not in the paper's resource enum, and the paper's clause list contains
# clauses that carry no resource (non_aggression, withdrawal). Without a null resource
# those clauses cannot be written at all, so the gap is closed here, in one place, and
# said out loud in docs/speech-layer.md.
RESOURCES = ("money", "food_kcal", "energy", "personnel", "equipment", "transit_days",
             "council_vote", "intel", "none")

UNITS = {
    "money": ("gdp_pct",),
    "food_kcal": ("kcal_person_day",),
    "energy": ("self_sufficiency_pct",),
    "personnel": ("persons",),
    "equipment": ("index_points",),
    "transit_days": ("days_per_year",),
    "council_vote": ("votes",),
    "intel": ("references",),
    "none": ("none",),
}

CONDITIONS = ("on_accept", "on_tick", "on_breach", "none")
EVIDENCE = ("engine_field", "ledger_event", "council_record")
LANGS = ("ar", "en")

# The paper's closed refusal set. A refusal is a code and a fixed envelope, never a
# sentence: a caller can act on a code, and a code cannot drift the way prose does.
REFUSAL_CODES = (
    "SCHEMA_INVALID",
    "UNKNOWN_SEAT",
    "NOT_ADDRESSEE",
    "STALE_REFERENCE",
    "ILLEGAL_ACT",
    "NOT_AUTHORIZED",
    "OVER_CAP",
    "UNIT_MISMATCH",
    "ALREADY_COMMITTED",
    "UNSUPPORTED_MECHANISM",
    "THIRD_PARTY_UNDECLARED",
    "DUPLICATE",
    "REPLAY",
    "RATE_LIMITED",
    "SEAT_MUTED",
    # Added for the owner's corrections of 30 December 2026: every world is its own world,
    # so a message must say which world it is filed in and which world it is addressed to.
    # This code refuses a message whose worlds do not line up: no explicit world, a party
    # that is not a seat in any world, or a channel that does not exist between them.
    "WRONG_WORLD",
)

# The seven gates, and the pre-gates that run before them. The numbers are structural
# (the paper numbers its gates), not design coefficients, so they are computed rather
# than typed: one literal, then a chain.
GATE_PRE = 0
GATE_SCHEMA = 1
GATE_IDENTITY = GATE_SCHEMA + 1
GATE_REFERENCE = GATE_IDENTITY + 1
GATE_LEGALITY = GATE_REFERENCE + 1
GATE_CAPABILITY = GATE_LEGALITY + 1
GATE_MECHANISM = GATE_CAPABILITY + 1
GATE_THIRD_PARTY = GATE_MECHANISM + 1

# The order the gates run in. Identity runs before the pre-gates: an unauthenticated
# request must not be able to spend a seat's message quota or fill the record with
# replay and duplicate rows attributed to someone else.
GATE_ORDER = (
    ("schema", GATE_SCHEMA),
    ("identity", GATE_IDENTITY),
    ("replay", GATE_PRE),
    ("reference", GATE_REFERENCE),
    ("legality", GATE_LEGALITY),
    ("capability", GATE_CAPABILITY),
    ("mechanism", GATE_MECHANISM),
    ("third_party", GATE_THIRD_PARTY),
)

SPEECH_ID = re.compile(r"^[A-Za-z0-9_.-]+:[0-9]+:[0-9]+$")


class SpeechConfigError(Exception):
    """The speech parameter file is missing, unlocked, or edited under its lock."""


def resolve(speech_dir=SPEECH_DIR):
    """Read CURRENT once and return the version, its sha256 and its parameters.

    A world resolves this once and keeps the result: moving the pointer must not change
    a world in play, exactly as with the values file.
    """
    speech_dir = pathlib.Path(speech_dir)
    current_path = speech_dir / "CURRENT"
    if not current_path.exists():
        raise SpeechConfigError("config/speech/CURRENT is missing")
    version = current_path.read_text(encoding="utf-8").strip()
    if not version:
        raise SpeechConfigError("config/speech/CURRENT is empty")
    path = speech_dir / f"{version}.json"
    if not path.exists():
        raise SpeechConfigError(f"CURRENT names {version} but {path.name} does not exist")
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    locks_path = speech_dir / "locks.json"
    if locks_path.exists():
        locks = json.loads(locks_path.read_text(encoding="utf-8"))
        if version in locks and locks[version] != sha:
            raise SpeechConfigError(
                f"{version} does not match its locked sha256: locked {locks[version]}, found {sha}")
    return {"version": version, "sha256": sha, "limits": json.loads(raw)}


def speech_id(world_id, tick, seq, limits):
    """``<world_id>:<tick>:<seq>``: a stable reference and the key against duplicates."""
    return "%s:%d:%0*d" % (world_id, int(tick), int(limits["speech_id_width"]), int(seq))


def canonical(envelope):
    """The bytes a seat signs: the envelope without its signature, keys sorted."""
    body = {k: v for k, v in envelope.items() if k != "sig"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def sign(envelope, key):
    """The seat's signature over the canonical envelope."""
    return hmac.new(key.encode("utf-8"), canonical(envelope), hashlib.sha256).hexdigest()


def signature_ok(envelope, key):
    got = envelope.get("sig") or ""
    if not isinstance(got, str) or not got:
        return False
    return hmac.compare_digest(got, sign(envelope, key))


def terms_fingerprint(terms):
    """What two messages with the same clauses share, for the duplicate pre-gate."""
    blob = json.dumps(terms, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def refusal(code, gate, field=None, expected=None, got=None, rule=None,
            speech_id_value=None, tick=None, note=None):
    """The closed refusal envelope. Every field is fixed; ``note`` is the only free one."""
    if code not in REFUSAL_CODES:
        raise ValueError("not a closed refusal code: %r" % (code,))
    return {"ok": False, "code": code, "gate": gate,
            "speech_id": speech_id_value, "field": field, "expected": expected,
            "got": got, "tick": tick, "rule": rule, "note": note}


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _check_clause(i, clause, limits, envelope_tick):
    """Gate 1 on one clause. Returns (clause, refusal)."""
    where = "terms[%d]" % i
    if not isinstance(clause, dict):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where, "an object", type(clause).__name__,
                             "a clause is an object with the paper's fixed fields")
    for key in ("clause", "resource", "quantity", "unit", "window", "condition",
                "evidence", "penalty"):
        if key not in clause:
            return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + "." + key,
                                 "a value", "missing", "every field of a clause is required")
    if clause["clause"] not in CLAUSES:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".clause",
                             "one of " + ", ".join(CLAUSES), clause["clause"],
                             "the clause kind is a closed list")
    if clause["resource"] not in RESOURCES:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".resource",
                             "one of " + ", ".join(RESOURCES), clause["resource"],
                             "the resource is a closed list")
    if not _is_number(clause["quantity"]) or clause["quantity"] < 0:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".quantity",
                             "a number at or above zero", clause["quantity"],
                             "a clause carries one quantity")
    if not isinstance(clause["unit"], str):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".unit", "a unit", clause["unit"],
                             "the unit is checked against the resource at gate 5")
    if clause["condition"] not in CONDITIONS:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".condition",
                             "one of " + ", ".join(CONDITIONS), clause["condition"],
                             "the condition is a closed list")
    if clause["evidence"] not in EVIDENCE:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".evidence",
                             "one of " + ", ".join(EVIDENCE), clause["evidence"],
                             "a clause without evidence cannot be checked, and an unchecked clause is not a clause")
    window = clause["window"]
    if not isinstance(window, dict) or "start_tick" not in window or "end_tick" not in window:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".window",
                             "{start_tick, end_tick}", window,
                             "a clause runs in a window of ticks")
    if not (isinstance(window["start_tick"], int) and isinstance(window["end_tick"], int)):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".window",
                             "two whole tick numbers", window, "a window is whole ticks")
    if window["start_tick"] > window["end_tick"]:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".window",
                             "start_tick at or before end_tick", window,
                             "a window that ends before it starts is not a window")
    if window["start_tick"] < envelope_tick:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".window.start_tick",
                             "at or after the message's tick", window["start_tick"],
                             "a clause cannot start before the message that carries it")
    penalty = clause["penalty"]
    if not (penalty == "none" or (isinstance(penalty, int) and not isinstance(penalty, bool))):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".penalty",
                             '"none" or an index into terms', penalty,
                             "the penalty is a reference to another clause, or none")
    # The paper's clause carries `evidence: ledger_event` and no field to name which event.
    # A reference that cannot be named cannot be checked, so an information clause carries
    # the records it shares. docs/speech-layer.md records that gap and this is how it is
    # closed: optional everywhere, required by the verifier for an information clause.
    if "references" in clause:
        refs = clause["references"]
        if not isinstance(refs, list) or any(not isinstance(r, str) for r in refs):
            return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".references",
                                 "a list of speech ids", refs,
                                 "an information clause names the records it shares")
    return clause, None


def validate(raw, limits):
    """Gate 1: the envelope's shape. Returns (envelope, refusal)."""
    if not isinstance(raw, dict):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, None, "an object",
                             type(raw).__name__, "a message is a fixed-field envelope")
    envelope = dict(raw)
    required = ("world", "to_world", "scope", "manifestation", "speech_id", "tick", "from",
                "from_counterpart", "to", "act", "topic", "reply_to", "terms", "claims",
                "third_parties", "body", "lang", "sig")
    for key in required:
        if key not in envelope:
            return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, key, "a value", "missing",
                                 "every field of the envelope is required, and an absent "
                                 "field is not an empty one")
    for key in ("world", "to_world"):
        if not isinstance(envelope[key], str) or not envelope[key]:
            return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, key, "a world id",
                                 envelope[key],
                                 "every message names the world it is filed in and the "
                                 "world it is addressed to")
    if envelope["scope"] not in SCOPES:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "scope",
                             "one of " + ", ".join(SCOPES), envelope["scope"],
                             "the channel is a closed list: inside a world, or across a boundary")
    if envelope["manifestation"] not in MANIFESTATIONS:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "manifestation",
                             "one of " + ", ".join(MANIFESTATIONS),
                             envelope["manifestation"],
                             "a crossing message says what the other side sees, and the "
                             "record keeps the sender beside the image")
    sid = envelope["speech_id"]
    if not isinstance(sid, str) or not SPEECH_ID.match(sid):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "speech_id",
                             "<world_id>:<tick>:<seq>", sid, "a reference has one shape")
    if not isinstance(envelope["tick"], int) or isinstance(envelope["tick"], bool):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "tick", "a whole tick number",
                             envelope["tick"], "a message belongs to one tick")
    if sid.split(":")[0] != envelope["world"]:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "speech_id",
                             "the message's own world in the reference", sid,
                             "a reference is scoped to the world it was written in")
    if int(sid.split(":")[1]) != envelope["tick"]:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "speech_id",
                             "the message's own tick in the reference", sid,
                             "the reference and the tick must agree")
    if envelope["from_counterpart"] is not None and not isinstance(envelope["from_counterpart"], str):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "from_counterpart",
                             "a counterpart id or null", envelope["from_counterpart"],
                             "a human seat speaks through its counterpart, and the id is written down")
    for key in ("from", "to"):
        if not isinstance(envelope[key], str) or not envelope[key]:
            return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, key, "a seat code",
                                 envelope[key], "both parties are known seats")
    if envelope["act"] not in ACTS:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "act",
                             "one of " + ", ".join(ACTS), envelope["act"],
                             "one message is one act")
    if envelope["topic"] not in TOPICS:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "topic",
                             "one of " + ", ".join(TOPICS), envelope["topic"],
                             "the topic is a closed list")
    if envelope["lang"] not in LANGS:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "lang",
                             "one of " + ", ".join(LANGS), envelope["lang"],
                             "one record, one language")
    if envelope["reply_to"] is not None and not isinstance(envelope["reply_to"], str):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "reply_to",
                             "a speech_id or null", envelope["reply_to"],
                             "a reply closes on the message it answers")
    if not isinstance(envelope["body"], str):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "body", "text", envelope["body"],
                             "the free text is one string")
    if len(envelope["body"]) > int(limits["body_max_chars"]):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "body",
                             "at most %d characters" % int(limits["body_max_chars"]),
                             "%d characters" % len(envelope["body"]),
                             "the free text has a ceiling")
    terms = envelope["terms"]
    if not isinstance(terms, list):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "terms", "a list", terms,
                             "clauses travel as a list")
    if len(terms) > int(limits["terms_max"]):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "terms",
                             "at most %d clauses" % int(limits["terms_max"]), len(terms),
                             "a message carries a bounded number of clauses")
    if envelope["act"] in ACTS_WITHOUT_TERMS and terms:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "terms", "no clauses",
                             len(terms), "this act carries no clause")
    if envelope["act"] not in ACTS_WITHOUT_TERMS and not terms:
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "terms", "at least one clause",
                             "empty", "this act binds, so it must carry what it binds")
    checked = []
    for i, clause in enumerate(terms):
        one, bad = _check_clause(i, clause, limits, envelope["tick"])
        if bad:
            return None, bad
        checked.append(one)
    envelope["terms"] = checked
    claims = envelope["claims"]
    if not isinstance(claims, list):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "claims", "a list", claims,
                             "claims travel as a list, and free text is never a claim")
    if len(claims) > int(limits["claims_max"]):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "claims",
                             "at most %d claims" % int(limits["claims_max"]), len(claims),
                             "a message carries a bounded number of claims")
    for i, claim in enumerate(claims):
        where = "claims[%d]" % i
        if not isinstance(claim, dict) or "field" not in claim or "value" not in claim:
            return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where,
                                 "{field, value, tick}", claim,
                                 "a claim names a field and a value, so it can be checked")
        if not isinstance(claim["field"], str) or not claim["field"]:
            return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".field",
                                 "a field name", claim["field"], "a claim names a field")
        if not (_is_number(claim["value"]) or isinstance(claim["value"], str)):
            return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".value",
                                 "a number or a string", claim["value"],
                                 "a claim carries the value it claims")
        if "tick" in claim and not isinstance(claim["tick"], int):
            return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, where + ".tick",
                                 "a whole tick number", claim["tick"],
                                 "a claim is about a tick")
    third = envelope["third_parties"]
    if not isinstance(third, list) or any(not isinstance(c, str) for c in third):
        return None, refusal("SCHEMA_INVALID", GATE_SCHEMA, "third_parties",
                             "a list of seat codes", third,
                             "affected parties are declared as codes, and checked at gate 7")
    return envelope, None
