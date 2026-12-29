"""Phase 1 (generations) - population identity scaffolding.

This module starts Phase 1 code without inventing undecided design values.
It encodes the accounting identity required by acceptance test 1:

    population_start + births - deaths + net_migration = population_end

The distribution decisions (A-E: initial cells, deciles, deaths, fertility,
migration distribution/balancing) remain explicit inputs. Missing/unknown
inputs are not fabricated.
"""
from __future__ import annotations

from dataclasses import dataclass


class Phase1Error(ValueError):
    pass


@dataclass(frozen=True)
class PopulationFlow:
    code: str
    start: float
    births: float
    deaths: float
    net_migration: float

    @property
    def end(self) -> float:
        return self.start + self.births - self.deaths + self.net_migration


def validate_flow(flow: PopulationFlow) -> float:
    """Return end population after validating basic accounting constraints."""
    for name, value in (
        ("start", flow.start),
        ("births", flow.births),
        ("deaths", flow.deaths),
        ("net_migration", flow.net_migration),
    ):
        if value is None:
            raise Phase1Error(f"{flow.code}: {name} is unknown")
        if not isinstance(value, (int, float)):
            raise Phase1Error(f"{flow.code}: {name} must be numeric")
    if flow.start < 0 or flow.births < 0 or flow.deaths < 0:
        raise Phase1Error(f"{flow.code}: start/births/deaths must be >= 0")
    end = flow.end
    if end < 0:
        raise Phase1Error(f"{flow.code}: population_end became negative ({end})")
    # identity is definitional; this check makes the contract explicit
    if abs((flow.start + flow.births - flow.deaths + flow.net_migration) - end) > 1e-9:
        raise Phase1Error(f"{flow.code}: identity mismatch")
    return end


def world_net_migration(flows: list[PopulationFlow]) -> float:
    return sum(f.net_migration for f in flows)


def validate_world_migration_closed(flows: list[PopulationFlow], tol: float = 1e-9) -> float:
    """Check the world migration closure rule when flows are provided.

    Design rule (life-plan-design): sum of net migration over the world is zero.
    This is an explicit check; it does not auto-balance.
    """
    total = world_net_migration(flows)
    if abs(total) > tol:
        raise Phase1Error(f"world net migration must sum to 0, got {total}")
    return total


def apply_population_flows(flows: list[PopulationFlow], require_world_migration_closed: bool = True) -> dict:
    """Apply one-month population accounting over explicit flows.

    Returns a report with per-country start/end and world totals.
    No births/deaths/migration distributions are invented here; callers pass
    explicit flows (from decided A-E rules when available).
    """
    if not flows:
        raise Phase1Error("no flows provided")
    seen = set()
    rows = []
    for flow in flows:
        if flow.code in seen:
            raise Phase1Error(f"duplicate country code: {flow.code}")
        seen.add(flow.code)
        end = validate_flow(flow)
        rows.append({
            "code": flow.code,
            "start": flow.start,
            "births": flow.births,
            "deaths": flow.deaths,
            "net_migration": flow.net_migration,
            "end": end,
        })
    world = {
        "start": sum(r["start"] for r in rows),
        "births": sum(r["births"] for r in rows),
        "deaths": sum(r["deaths"] for r in rows),
        "net_migration": sum(r["net_migration"] for r in rows),
        "end": sum(r["end"] for r in rows),
    }
    if abs((world["start"] + world["births"] - world["deaths"] + world["net_migration"]) - world["end"]) > 1e-9:
        raise Phase1Error("world identity mismatch")
    if require_world_migration_closed:
        validate_world_migration_closed(flows)
    return {"countries": rows, "world": world}
