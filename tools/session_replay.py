"""Replay a saved session and print the fingerprint comparison.

  python3 tools/session_replay.py sessions/<session_id>

Writes replay.json into the session directory and returns a non-zero exit code when the
fingerprints do not match, so a session that cannot be reproduced cannot pass quietly.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from session import replay as replay_mod  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", help="the session directory")
    parser.add_argument("--root", default=ROOT)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    result = replay_mod.replay(args.session, root=args.root)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    else:
        environment = result["environment"]
        print("session   %s" % result["directory"])
        print("seed      %s" % result["seed"])
        print("code      %s (recorded %s, now %s)"
              % (environment["code_same"], (environment["code_tree_sha256_recorded"] or "")[:12],
                 (environment["code_tree_sha256_now"] or "")[:12]))
        print("scenario  %s" % environment["scenario_same"])
        print("fed       %d inputs, skipped %d" % (result["inputs_fed"], len(result["inputs_skipped"])))
        for checkpoint in result["checkpoints"]:
            print("  %-12s seq %-4s tick %-4s exact %-5s canonical %-5s"
                  % (checkpoint["at"], checkpoint["input_seq"], (checkpoint["replay"] or {}).get("tick"),
                     checkpoint["exact_match"], checkpoint["canonical_match"]))
        print("verdict   %s - %s" % (result["verdict"], result["why"]))
    return 0 if result["verdict"] in ("same", "same_on_a_moved_code") else 1


if __name__ == "__main__":
    sys.exit(main())
