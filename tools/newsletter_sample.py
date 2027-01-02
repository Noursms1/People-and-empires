"""Build one newsletter issue from the dummy world at a fixed tick count.

The issue is the artefact the rest of the pipeline judges: the newsletter
contract says what it must carry, Blackbox says whether its claims hold, and the
source register says whether the numbers may be published at all.

    python3 tools/newsletter_sample.py --ticks 6 --out /tmp/issue.json
"""
import argparse
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import formulas, importer, newsletter, tick, values  # noqa: E402


def head_commit():
    return subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"],
                          capture_output=True, text=True).stdout.strip()


def build(ticks=6, record_path=None, engine_commit=None):
    record_path = record_path or os.path.join(ROOT, "world", "dummy-world.json")
    with open(record_path, encoding="utf-8") as handle:
        record = json.load(handle)
    coefficients = formulas.coefficients(values.resolve()["values"])
    codes = [c["code"] for c in record["countries"]]
    world = tick.build_world(record, set(codes), coefficients)
    for step_no in range(1, ticks + 1):
        tick.step(world, step_no)
    issue = newsletter.build_issue(
        record=record,
        world=world,
        tick_no=ticks,
        contract=newsletter.load_json(os.path.join(ROOT, "data", "pipeline", "newsletter-contract.json")),
        register=newsletter.load_json(os.path.join(ROOT, "data", "pipeline", "source-register.json")),
        spec=importer.load_field_spec(os.path.join(ROOT, "data", "fields.csv")),
        engine_commit=engine_commit or head_commit(),
        snapshot_file=os.path.relpath(record_path, ROOT),
        ticks_run=ticks,
    )
    return issue


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ticks", type=int, default=6)
    parser.add_argument("--record", default=None)
    parser.add_argument("--engine-commit", default=None)
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    issue = build(args.ticks, args.record, args.engine_commit)
    body = json.dumps(issue, ensure_ascii=False, indent=2, sort_keys=True)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(body + "\n")
        print("wrote %s" % args.out)
    else:
        print(body)
    print("snapshot %s" % issue["issue"]["snapshot"]["state_digest"], file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
