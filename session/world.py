"""Building and advancing a world, in one place.

The play server, the capture and the replay all have to build the same world from the
same record with the same seed, and apply the same policy patch the same way. That is one
function here, not three copies: a replay that builds its world differently proves nothing
about the session it is replaying.

Nothing in this module decides a rule. The policy limits below are the play server's own
limits, moved here unchanged so that the server and the replay read them from one place
instead of each remembering the numbers.
"""
from __future__ import annotations

from engine import formulas as formula_mod, tick

# The play server's policy limits, moved here unchanged.
POLICY_LIMITS = {"tax": (0.0, 60.0), "mil_share": (0.0, 30.0), "service_pct": (0.0, 0.60)}


def build(record, resolved, seed):
    """The world the play server plays: the record's countries, the full-seat split, the seed."""
    f = formula_mod.coefficients(resolved["values"])
    codes = [c["code"] for c in record["countries"]]
    full = set(codes[: resolved["values"]["world"]["full_seats"]])
    return tick.build_world(record, full, f, seed=seed), f


def clamp_policy(patch):
    """The patch as the server applies it: only the three keys, each inside its own limits."""
    out = {}
    for key, (lo, hi) in POLICY_LIMITS.items():
        if key in patch and patch[key] is not None:
            out[key] = max(lo, min(hi, float(patch[key])))
    return out


def apply_policy(world, code, patch):
    """Set one country's policy. The country, or None when the code is not in the world."""
    values = clamp_policy(patch)
    for c in world["countries"]:
        if c.code != code:
            continue
        for key, value in values.items():
            setattr(c, key, value)
        return c
    return None
