"""The capture, server side: what the engine actually served, in session order.

The session is played on the page, and the engine answers on the server. So the inputs are
recorded here, at the request that changed the engine, and not in the page, where a script
could describe an action that never happened. The page contributes only what only the page
knows: the viewport it was given, the tick it says it drew, and the countries its map
actually drew. That difference is what makes the record evidence instead of a diary.

Nothing here computes a game number and nothing here writes to the engine's store.
"""
from __future__ import annotations

import os
import threading

from . import record as record_mod


class Recorder:
    """One running session: the served payloads, the inputs, the stages."""

    MAX_SERVED = 256

    def __init__(self, session, *, build_fresh, world_path, out_dir):
        self.session = session
        self.build_fresh = build_fresh
        self.world_path = world_path
        self.out_dir = out_dir
        self.lock = threading.Lock()
        self.served = {}
        self.started_tick = None
        self.stopped = False

    # -- what the engine served ----------------------------------------------
    def note_served(self, payload):
        """Remember a payload by the tick it carries, so a stage can be compared to it."""
        if not isinstance(payload, dict):
            return
        tick_no = payload.get("tick")
        if tick_no is None:
            return
        with self.lock:
            self.served[tick_no] = {
                "tick": tick_no,
                "payload_sha256": record_mod.sha256_bytes(record_mod.canonical_json(payload)),
                "countries": len(payload.get("countries") or []),
                "codes_sha256": record_mod.state_codes_sha256(payload),
                "codes": sorted((row or {}).get("code") for row in (payload.get("countries") or [])
                                if (row or {}).get("code")),
            }
            if len(self.served) > self.MAX_SERVED:
                for old in sorted(self.served)[:-self.MAX_SERVED]:
                    self.served.pop(old, None)

    # -- inputs ---------------------------------------------------------------
    def add_input(self, *, kind, request, tick_before, tick_after, state=None, payload=None,
                  affects_engine=True, source="page", clock_epoch_ms=None, command_id=None,
                  accept_seq=None):
        """Record one player action at the request that carried it."""
        payload = payload if isinstance(payload, dict) else None
        with self.lock:
            if self.started_tick is None:
                self.started_tick = tick_before if kind in ("tick", "policy") else tick_after
            entry = self.session.add_input(
                kind=kind, request=request, tick_before=tick_before, tick_after=tick_after,
                state=state, payload=payload, affects_engine=affects_engine, source=source,
                clock_epoch_ms=clock_epoch_ms, command_id=command_id, accept_seq=accept_seq)
            self.session.save()
            return entry

    # -- stages ---------------------------------------------------------------
    def add_stage(self, *, name, drawn, expected_codes=None, unmapped_codes=None, screenshot=None,
                  clock_epoch_ms=None, expected_tick=None):
        with self.lock:
            stage = self.session.add_stage(name=name, drawn=drawn, served_lookup=dict(self.served),
                                           expected_codes=expected_codes, unmapped_codes=unmapped_codes,
                                           screenshot=screenshot, clock_epoch_ms=clock_epoch_ms,
                                           expected_tick=expected_tick)
            self.session.save()
            return stage

    def set_visual(self, recording, frame_ranges):
        with self.lock:
            self.session.set_visual(recording, frame_ranges)
            self.session.save()

    # -- close ----------------------------------------------------------------
    def finish(self, *, store, world, end_tick=None):
        """Write the engine evidence: the log, the snapshots, both fingerprints."""
        with self.lock:
            if self.stopped:
                return self.session.data.get("engine")
            self.stopped = True
            if end_tick is None:
                end_tick = self.session.data["inputs"][-1]["tick_after"] if self.session.data["inputs"] else 0
            start_tick = self.started_tick if self.started_tick is not None else 0
            engine = self.session.close_engine(store=store, world=world, start_tick=start_tick,
                                               end_tick=end_tick, build_fresh=self.build_fresh)
            return engine

    # -- a summary the caller can print --------------------------------------
    def summary(self):
        data = self.session.data
        stages = data["visual"]["stages"]
        return {
            "session_id": data["session_id"],
            "dir": self.out_dir,
            "inputs": len(data["inputs"]),
            "stages": len(stages),
            "stages_matching": sum(1 for s in stages if s.get("match")),
            "start_tick": (data.get("engine") or {}).get("start_tick"),
            "end_tick": (data.get("engine") or {}).get("end_tick"),
            "boundary_written": bool(data.get("boundary")),
        }


def open_session(root, out_dir, *, label, player, viewport, world_path, user_agent=None,
                 build_fresh=None):
    """Create the session directory and the recorder that fills it."""
    session = record_mod.Session.create(root, out_dir, label=label, player=player,
                                        viewport=viewport, world_path=world_path,
                                        user_agent=user_agent)
    return Recorder(session, build_fresh=build_fresh, world_path=world_path,
                    out_dir=os.path.abspath(out_dir))
