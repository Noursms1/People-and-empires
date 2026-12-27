"""Design values: resolved once, at world creation, and archived with the world."""
import hashlib
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
VALUES_DIR = ROOT / "config" / "values"


class ValuesError(Exception):
    pass


def resolve(values_dir=VALUES_DIR):
    """Read CURRENT once and return the version, its sha256 and its contents.

    A world must call this once and keep the result. Nothing in a running world
    may call it again: moving the pointer must not change a world in play.
    """
    values_dir = pathlib.Path(values_dir)
    current_path = values_dir / "CURRENT"
    if not current_path.exists():
        raise ValuesError("config/values/CURRENT is missing")
    version = current_path.read_text(encoding="utf-8").strip()
    if not version:
        raise ValuesError("config/values/CURRENT is empty")
    path = values_dir / f"{version}.json"
    if not path.exists():
        raise ValuesError(f"CURRENT names {version} but {path.name} does not exist")
    raw = path.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    locks_path = values_dir / "locks.json"
    if locks_path.exists():
        locks = json.loads(locks_path.read_text(encoding="utf-8"))
        if version in locks and locks[version] != sha:
            raise ValuesError(
                f"{version} does not match its locked sha256: locked {locks[version]}, found {sha}"
            )
    return {"version": version, "sha256": sha, "values": json.loads(raw)}


def world_stamp(resolved, commit_sha=None, tick=0, datasets=None):
    """What a world archives about the inputs it was created on.

    `datasets` carries every external dataset the world was built from, each with
    its version, its sha256 and the date it was retrieved, in the same record as the
    values version. A world is replayed against the exact inputs it was built on, so
    a source that restates its history cannot silently change a world in play.
    """
    stamp = {
        "version": resolved["version"],
        "sha256": resolved["sha256"],
        "commit_sha_or_tag": commit_sha,
        "resolved_at_tick": tick,
    }
    if datasets:
        stamp["datasets"] = [
            {"name": d["name"], "version": d["version"],
             "sha256": d["sha256"], "retrieved_on": d["retrieved_on"]}
            for d in datasets
        ]
    return stamp
