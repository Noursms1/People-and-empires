"""Seats: who may speak, inside one world, and the credential that proves it.

A seat is the engine's, not the layer's: it is created once with the world, and it carries
the country code, the tier (full or light), the entity it belongs to, the world it speaks
in, whether a person holds it, and whether it sits at its world's root.

There is no exception for the subsurface entity. Every world has one entity at its root
(the owner's correction, 30 December 2026), so the entity is a seat in its own world rather
than a code with no seat in the surface world's list.

The credential is a per-seat key, issued once when the world is created and stored beside
the world in the same database. A write route proves a seat by presenting it, and the code
it may write is the code its key belongs to, never a code taken from the request body.

What this proves and what it does not: it proves the caller holds the credential of one
seat, so a request cannot name a seat it has no key for. It does not prove the caller is a
particular person; binding a credential to a person is a login, and this slice does not
build one. docs/speech-layer.md says so in the same words.
"""
from __future__ import annotations

import hmac
import secrets


class Seat:
    """One seat: the engine's identity, and the world it speaks in."""

    def __init__(self, code, layer, entity, human=False, muted=False, world_id=None,
                 root=False):
        self.code = code
        self.layer = layer
        self.entity = entity
        self.human = human
        self.muted = muted
        self.world_id = world_id
        self.root = root

    @property
    def speaks(self):
        """The 95 light seats speak: observer status takes the vote, not the voice."""
        return not self.muted

    def as_row(self):
        return {"code": self.code, "layer": self.layer, "entity": self.entity,
                "human": bool(self.human), "muted": bool(self.muted),
                "root": bool(self.root)}


def surface_seats(surface_codes, values, human_codes=(), world_id=None):
    """The surface world's seats, drawn from the surface states only.

    The paper's gap stays in view: the code that built the world took the first 100 codes
    in the record as full seats, whatever they were. Here the split is over the surface
    codes the values file counts, so the full tier is 100 of the surface states.
    """
    full = set(surface_codes[:int(values["world"]["full_seats"])])
    humans = set(human_codes)
    seats = {}
    for code in surface_codes:
        seats[code] = Seat(code, "full" if code in full else "light", "state",
                           human=code in humans, world_id=world_id)
    return seats


def issue_counterpart():
    """A counterpart's own id: generated, never derived from a name or a list position."""
    return "cp-" + secrets.token_hex(8)


def issue_key(limits):
    """A fresh seat key. The length is a parameter, not a constant in this file."""
    return secrets.token_hex(int(limits["seat_key_bytes"]))


def authenticate(rows, presented):
    """The seat code whose key this is, or None.

    Every row is compared, with a constant-time comparison, so the answer does not say
    which seat was closest.
    """
    if not presented or not isinstance(presented, str):
        return None
    found = None
    for row in rows:
        key = row.get("key") or ""
        if key and hmac.compare_digest(key, presented):
            found = row["code"]
    return found
