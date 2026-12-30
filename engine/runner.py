"""The runner: the tick loop and the store, wired together.

One tick is one step in memory and one log row plus one snapshot in the store,
written in the same transaction. A restart rebuilds the world from the imported
record and puts the last snapshot back on top, so the next tick continues from
the stored state rather than from a world recomputed from tick zero.
"""
from . import tick


class Runner:
    def __init__(self, store, world, boundary=None):
        self.store = store
        self.world = world
        self.boundary = boundary
        tick_no, state = store.load_state()
        if state is not None:
            tick.restore(world, state)
            self.tick_no = tick_no
        else:
            self.tick_no = 0

    def run(self, count):
        done = 0
        for _ in range(count):
            number = self.tick_no + 1
            tick.step(self.world, number, self.boundary)
            if not self.store.record_tick(number, tick.state(self.world)):
                break                     # that number is already recorded: stop, never overwrite
            self.tick_no = number
            done += 1
        return done
