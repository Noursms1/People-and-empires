"""Two fingerprints for a values payload, and the rule that keeps them apart.

The payload fingerprint covers the whole payload, performance numbers included, and is the
exact file identity: any change to any value produces a new payload fingerprint.

The world identity fingerprint covers the payload with the `performance` subtree excluded,
by rule rather than by convention. A performance change after signature therefore produces a
new payload revision with a new payload fingerprint and the same world identity fingerprint,
so an open world stays valid and does not need to be reopened.

If the exclusion is removed, performance numbers land inside the world identity, and
tests/test_values_fingerprint.py fails.
"""
import hashlib
import json

EXCLUDED_FROM_IDENTITY = ("performance",)


def _canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def payload_fingerprint(payload):
    """Exact file identity: the whole payload, performance included."""
    return hashlib.sha256(_canonical(payload)).hexdigest()


def identity_fingerprint(payload, exclude=EXCLUDED_FROM_IDENTITY):
    """World compatibility: the payload without the excluded subtrees."""
    if not exclude:
        return payload_fingerprint(payload)
    trimmed = {k: v for k, v in payload.items() if k not in exclude}
    return hashlib.sha256(_canonical(trimmed)).hexdigest()


def both(payload):
    return {"payload_sha256": payload_fingerprint(payload),
            "identity_sha256": identity_fingerprint(payload),
            "excluded_from_identity": list(EXCLUDED_FROM_IDENTITY)}
