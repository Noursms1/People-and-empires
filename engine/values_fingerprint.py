"""Two fingerprints, and the rule that keeps them apart.

payload_sha256   the whole payload, performance keys included: exact file identity.
identity_sha256  the payload with every entry that DECLARES `world_identity: false` removed,
                 wherever it sits: world compatibility. The declaration travels with the entry,
                 not with its parent, so a performance entry added later is excluded too, and a
                 life value moved under performance (which carries no such flag) is not.

A performance change after signature produces a new payload revision: new payload_sha256, same
identity_sha256, and its parent_payload_sha256 records the payload it was derived from. The same
signer signs it. An open world stays valid because the identity fingerprint did not move.

The canonical encoding is json with sorted keys, no whitespace and UTF-8, so key order in the
file cannot move either fingerprint.
"""
import hashlib
import json

PERFORMANCE_KEYS = ("tick_ms_per_country", "parallel_cores", "tick_budget_seconds")


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def _strip(value, keys):
    """Drop entries that declare themselves outside the world identity, plus the declared keys."""
    if isinstance(value, dict):
        if value.get("world_identity") is False:
            return None
        out = {}
        for k, v in value.items():
            if k in keys:
                continue
            stripped = _strip(v, keys)
            if stripped is not None:
                out[k] = stripped
        return out
    if isinstance(value, list):
        return [x for x in (_strip(v, keys) for v in value) if x is not None]
    return value


def payload_fingerprint(payload):
    return hashlib.sha256(_canonical(payload)).hexdigest()


def identity_fingerprint(payload, exclude=PERFORMANCE_KEYS):
    return hashlib.sha256(_canonical(_strip(payload, set(exclude)) if exclude else payload)).hexdigest()


def both(payload, parent_payload_sha256=None):
    out = {"payload_sha256": payload_fingerprint(payload),
           "identity_sha256": identity_fingerprint(payload),
           "excluded_from_identity": list(PERFORMANCE_KEYS)}
    if parent_payload_sha256:
        out["parent_payload_sha256"] = parent_payload_sha256
    return out
