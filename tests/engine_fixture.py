"""An engine on a temporary database, for tests that read what the play server serves.

A test that reads the player's save passes or fails on whether somebody played recently, which
is not a property of the code. This starts the server's engine on a database of its own, and
hands every read to its owner — the only thing that may touch the engine or the store.
"""
import os
import tempfile

import play_game


def fresh():
    """Start the play server's engine on a database nobody else is using."""
    directory = tempfile.mkdtemp(prefix="pe-test-engine-")
    play_game.reset_engine(db_path=os.path.join(directory, "test.db"),
                           side_path=os.path.join(directory, "test.meta.json"))
    return directory


def served(fn):
    """One engine read, run on the owner: the engine is nobody else's to call."""
    return play_game.owner().submit(fn)
