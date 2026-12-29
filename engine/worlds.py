"""Worlds: one surface, one entity at its root, and every world closed for now.

The owner's correction of 30 December 2026, in his words: the subsurface entity has its own
world, and every world likewise. So nothing here is a flat list of 195 codes with one
exception at the end. A world is the unit: it has an id, its own seats, its own ledger (the
store keys every row by world), and one entity at its root. The surface world's entity is
the subsurface entity, and that entity is the root of a world of its own, which is how the
structure repeats instead of being special-cased.

The channel between a world and its surface carries speech (the owner's second correction,
30 December 2026): a world and its parent are two ends of one channel, and a message names
both worlds so the verifier can say which channel it travelled on. Two worlds that are
neither the same nor parent and child have no channel, and a message between them is
refused with a closed code (WRONG_WORLD).
"""
from __future__ import annotations

from . import seat as seat_mod


class World:
    """One world: an id, what kind it is, its parent, and the code at its root."""

    def __init__(self, world_id, kind, parent_id=None, root_code=None):
        self.world_id = world_id
        self.kind = kind
        self.parent_id = parent_id
        self.root_code = root_code

    def as_row(self):
        return {"world_id": self.world_id, "kind": self.kind,
                "parent_id": self.parent_id, "root_code": self.root_code}


class Worlds:
    """Every world the record declares, and the seats inside each one.

    A seat resolves inside its world: the same code is a seat in one world only, so a
    message carries the world it belongs to and cannot borrow another world's seat.
    """

    def __init__(self, record, values, human_codes=(), surface_id="dummy"):
        self.surface_id = surface_id
        self.worlds = {}
        self.seats = {}
        surface = World(surface_id, "surface")
        self.worlds[surface_id] = surface
        surface_codes = [c["code"] for c in record["countries"]
                         if c.get("entity", "state") != "subsurface"]
        buried = [c["code"] for c in record["countries"]
                  if c.get("entity", "state") == "subsurface"]
        self.seats[surface_id] = seat_mod.surface_seats(surface_codes, values, human_codes,
                                                        surface_id)
        # One entity per world, and each entity is the root of its own world.
        for code in buried:
            child_id = "%s.%s" % (surface_id, code)
            self.worlds[child_id] = World(child_id, "subsurface", surface_id, code)
            self.seats[child_id] = {code: seat_mod.Seat(code, "light", "subsurface",
                                                        human=False, world_id=child_id,
                                                        root=True)}

    def world(self, world_id):
        return self.worlds.get(world_id)

    def seat(self, world_id, code):
        return (self.seats.get(world_id) or {}).get(code)

    def world_of(self, code):
        """The one world a code is a seat in, or None."""
        for world_id, seats in self.seats.items():
            if code in seats:
                return world_id
        return None

    def boundary(self, one, other):
        """Is there a channel between these two worlds? A world and its surface, either way.

        The owner's second correction: the boundary carries speech. A world and its parent
        are two ends of one channel, and two worlds that are neither the same nor parent and
        child have no channel at all.
        """
        if one == other:
            return False
        a, b = self.worlds.get(one), self.worlds.get(other)
        if a is None or b is None:
            return False
        return a.parent_id == other or b.parent_id == one
