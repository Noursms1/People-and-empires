# The portability case

The third of the owner's three intentional failing cases (29 Dec 2026). The other two are in
`Noursms1/curated-arsenal`, under `tests/fixtures/impact_closure/`; this one is here because
its constants are here, and it is the case that says the shape travels to a repository whose
numbers are JSON rather than Python.

    python3 proposals/impact_closure/run_cases.py          exit 1 today, with the expectation named
    python3 proposals/impact_closure/run_cases.py --json   the same verdict as JSON

| case | change | the failure it must produce |
|---|---|---|
| 3 | `config/values/v0.4.json`: `weight_food` 0.2 → 0.21, with its row dropped from `docs/formula-constants.md` | `constant_without_inventory_row`, naming `satisfaction.weight_food` |

## Why it is in `proposals/` and not in `tests/`

This repository keeps its suite's denominator in `docs/acceptance/08-tests.md`, and a case
that waits on a check nobody has written is not yet a test of anything. `proposals/` is where
this repository already keeps tests that are not in that count. The half that can run today
is in `tests/test_impact_closure_fixture_data.py` and passes: the inventory has a row for
every constant, the rows state the values the engine reads, and the anchors this case edits
occur exactly once.

When `tools/constant_inventory.py --check` exists and this case is caught, the runner moves
into `tests/` and the denominator is regenerated.

## "Fails by the named reason"

The case does not pass by failing. It passes when the check answers
`constant_without_inventory_row` and the message names the constant. Today it answers
`check_absent`, and the runner prints that as itself, with what is needed to close it. A
check that exists and answers something else is a red run, not a caught case.

## Reading a green suite

A green suite in this repository is 83 tests, 0 failed, 0 xfailed, 0 skipped - and it does
not contain this case. The two lines belong together, every time:

```
tests/          83 passed, 0 failed, 0 xfailed, 0 skipped    (this case is not in that count)
proposals/      the case answers check_absent, exit 1         (outside the suite)
```

A report that says "83 green" and stops has hidden the thing this directory exists to keep
visible. The case is outside the count because the count is of tests of the tree, and this
is a test of a check that does not exist yet.

## The check it waits for

```
python3 tools/constant_inventory.py --check --tree <dir> --json
```

One JSON object on stdout, exit 0 when the tree passes and 1 when it does not, with
`{"ok": false, "code": "<name>", "constant": "<system.name>", "detail": "<one sentence>"}`.
It reads every coefficient out of `config/values/<CURRENT>.json` and matches each one to
exactly one row of `docs/formula-constants.md`. The row is the inventory: the constant, its
value, its unit and its meaning, printed from the values file by `tools/gen_formula_docs.py`.
Nothing today compares the two - the document is printed and never reprinted - so a constant
can move and leave a row that is missing or a row that states the old number with every check
green.

`--tree` is not decoration: a check that can only read its own working copy cannot be shown
a change without editing the repository, and a fixture that edits the repository is not a
fixture.
