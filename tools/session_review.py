"""Mark a saved session against the criteria written before it ran.

  python3 tools/session_review.py sessions/<session_id>
  python3 tools/session_review.py sessions/<session_id> --verdict 12=pass --note "…"

Every criterion is marked pass, fail, or not evaluated, with the evidence the check read.
A criterion that needs a reviewer's eye stays not_evaluated until a verdict is given for it
here, and the record keeps who decided. Exit code is non-zero unless the session is accepted.
"""
from __future__ import annotations

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from session import review as review_mod  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", help="the session directory")
    parser.add_argument("--root", default=ROOT)
    parser.add_argument("--criteria", default=None)
    parser.add_argument("--verdict", action="append", default=[],
                        help="N=pass or N=fail for a criterion that needs an eye, repeatable")
    parser.add_argument("--note", default="", help="what the reviewer saw, for the verdicts given")
    args = parser.parse_args()

    verdicts = {}
    for item in args.verdict:
        number, _, state = item.partition("=")
        if state not in ("pass", "fail"):
            parser.error("a verdict is N=pass or N=fail, not %r" % item)
        verdicts[number.strip()] = {"state": state, "note": args.note}
    report = review_mod.review(args.session, root=args.root, criteria_path=args.criteria,
                               verdicts=verdicts)
    print("session   %s" % args.session)
    print("criteria  %s (%s), written before the run: %s"
          % (report["criteria_file"], report["criteria_sha256"][:12], report["criteria_precede_session"]))
    for result in report["results"]:
        print("  %2d %-13s %s" % (result["n"], result["state"], result["text"][:70]))
        if result["state"] != "pass":
            print("      %s" % result["why"])
    print("counts    %s" % report["counts"])
    print("verdict   %s" % report["verdict"])
    return 0 if report["verdict"] == "accepted" else 1


if __name__ == "__main__":
    sys.exit(main())
