"""Prove the two-fingerprint rule by doing the four mutations on the draft payload, not by describing them.

Each case prints the payload fingerprint and the identity fingerprint before and after, so the reader sees
which one moved. The cases:
  1. canonical encoding: the same payload re-serialised with shuffled key order gives the same both shas.
  2. a new key added under `performance` moves nothing in the identity fingerprint.
  3. a life value moved under `performance` moves the identity fingerprint, because it carries no declaration.
  4. a performance change after signature keeps the identity fingerprint and records the parent payload.
"""
import copy, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from engine.values_fingerprint import both, payload_fingerprint, identity_fingerprint  # noqa: E402

DRAFT = os.path.join(ROOT, "config", "values", "v0.6.draft.json")


def shuffle_keys(node):
    if isinstance(node, dict):
        return {k: shuffle_keys(node[k]) for k in reversed(list(node.keys()))}
    if isinstance(node, list):
        return [shuffle_keys(x) for x in node]
    return node


def find_life_entry(node, path=""):
    if isinstance(node, dict):
        if "doc_name" in node and "value" in node and node.get("world_identity", True) and "life" in path:
            return path
        for k, v in node.items():
            hit = find_life_entry(v, path + "." + k if path else k)
            if hit:
                return hit
    return None


def move_path(payload, path):
    parts = path.split(".")
    node = payload
    for p in parts[:-1]:
        node = node[p]
    return parts, node


def main():
    base = json.load(open(DRAFT, encoding="utf-8"))
    b = both(base)
    cases = []

    # 1 canonical encoding
    reordered = shuffle_keys(copy.deepcopy(base))
    r = both(reordered)
    cases.append({"case": "canonical encoding: same payload, keys in reverse order",
                  "before": b["payload_sha256"], "after": r["payload_sha256"],
                  "payload_moved": b["payload_sha256"] != r["payload_sha256"],
                  "identity_before": b["identity_sha256"], "identity_after": r["identity_sha256"],
                  "identity_moved": b["identity_sha256"] != r["identity_sha256"]})

    # 2 a new performance key
    p2 = copy.deepcopy(base)
    p2.setdefault("performance", {})["wall_clock_probe_seconds"] = {
        "value": 12, "doc_name": "مسبار زمني جديد", "world_identity": False}
    r2 = both(p2)
    cases.append({"case": "a new key under performance",
                  "before": b["payload_sha256"], "after": r2["payload_sha256"],
                  "payload_moved": b["payload_sha256"] != r2["payload_sha256"],
                  "identity_before": b["identity_sha256"], "identity_after": r2["identity_sha256"],
                  "identity_moved": b["identity_sha256"] != r2["identity_sha256"]})

    # 2b the same key WITHOUT the declaration: the declaration is what protects it, not its location
    p2b = copy.deepcopy(base)
    p2b.setdefault("performance", {})["wall_clock_probe_seconds"] = {"value": 12, "doc_name": "مسبار زمني جديد"}
    r2b = both(p2b)
    cases.append({"case": "the same new performance key WITHOUT world_identity: false",
                  "before": b["payload_sha256"], "after": r2b["payload_sha256"],
                  "payload_moved": b["payload_sha256"] != r2b["payload_sha256"],
                  "identity_before": b["identity_sha256"], "identity_after": r2b["identity_sha256"],
                  "identity_moved": b["identity_sha256"] != r2b["identity_sha256"]})

    # 3 a life value moved under performance
    life_path = find_life_entry(base)
    p3 = copy.deepcopy(base)
    parts, node = move_path(p3, life_path)
    entry = node.pop(parts[-1])
    p3.setdefault("performance", {})[parts[-1]] = entry
    r3 = both(p3)
    cases.append({"case": "a life value moved under performance (%s)" % life_path,
                  "before": b["payload_sha256"], "after": r3["payload_sha256"],
                  "payload_moved": b["payload_sha256"] != r3["payload_sha256"],
                  "identity_before": b["identity_sha256"], "identity_after": r3["identity_sha256"],
                  "identity_moved": b["identity_sha256"] != r3["identity_sha256"]})

    # 4 a performance change after signature
    p4 = copy.deepcopy(base)
    perf = p4.setdefault("performance", {})
    key = "tick_ms_per_country" if "tick_ms_per_country" in perf else next(iter(perf))
    old = perf[key]
    perf[key] = dict(old) if isinstance(old, dict) else {"value": old}
    perf[key]["value"] = 260 if isinstance(perf[key].get("value"), (int, float)) else perf[key].get("value")
    r4 = both(p4, parent_payload_sha256=b["payload_sha256"])
    cases.append({"case": "a performance change after signature, signed by the same signer",
                  "before": b["payload_sha256"], "after": r4["payload_sha256"],
                  "payload_moved": b["payload_sha256"] != r4["payload_sha256"],
                  "identity_before": b["identity_sha256"], "identity_after": r4["identity_sha256"],
                  "identity_moved": b["identity_sha256"] != r4["identity_sha256"],
                  "parent_payload_sha256": r4["parent_payload_sha256"]})

    print(json.dumps({"document": "config/values/v0.6.draft.json",
                      "identity_sha256": b["identity_sha256"], "payload_sha256": b["payload_sha256"],
                      "excluded_from_identity": b["excluded_from_identity"], "cases": cases}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
