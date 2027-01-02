"""The newsletter contract: one issue, and every number in it says where it came from.

A newsletter is the first place the game speaks in sentences, and a sentence is
where a number loses its provenance. So the contract is mechanical rather than a
style guide:

* every number carries its unit, its source, the source's id, its measured year
  and its definition, taken from the field map and the imported record - not
  retyped here;
* a reading that is absent is written as unknown and never as zero, because zero
  is a measurement and absence is not;
* a computed number names its inputs and takes the weakest coverage among them;
* every claim cites the numbers it rests on, and every numeral printed in a
  claim's text is carried by one of those numbers, its measured year or its tick;
* a source whose Arsenal verdict is not `allowed`, or an issue built on a dummy
  world, produces claims that are marked not publishable rather than dropped: a
  reader can see what the pipeline refused and why.

What this module does not do is decide whether a claim is true. That judgement
belongs to Blackbox, and the issue deliberately carries no verdict of its own: a
newsletter that certified itself would be a second source of truth, which is the
thing the pipeline exists to prevent.
"""
import json
import re

from . import tick as tick_module

CONTRACT_VERSION = "nashra/1"
UNKNOWN_DISPLAY = "غير معروف"
ROUNDING_NOTE = "الحساب على القيم غير المقرّبة"
COVERAGES = ("known", "assumed", "missing")
WEAKNESS = {"known": 0, "assumed": 1, "missing": 2}
KINDS = ("raw", "derived", "design", "computed")
BASES = ("reading", "tick", "computed")
NUMERAL = re.compile(r"[0-9]+(?:,[0-9]{3})*(?:\.[0-9]+)?")


class NewsletterRefused(Exception):
    """The issue broke the contract, so it is not an issue yet."""

    def __init__(self, problems):
        self.problems = list(problems)
        super().__init__("; ".join(self.problems))


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def format_number(value, digits):
    """The one way this module writes a number into text."""
    return "{:,.{d}f}".format(float(value), d=digits)


def numerals(text):
    """Every number written in a sentence, as written."""
    return NUMERAL.findall(text or "")


def weakest(coverages):
    return max(coverages, key=lambda c: WEAKNESS[c]) if coverages else "missing"


def _provenance(record_country, spec, field):
    """The provenance the record and the field map already carry, or nothing."""
    spec_row = (spec or {}).get(field) or {}
    reading = ((record_country or {}).get("fields") or {}).get(field) or {}
    value = reading.get("raw")
    if value is None:
        return {"value": None, "coverage": "missing", "unit": spec_row.get("unit"),
                "source": spec_row.get("source"), "measured_year": None,
                "definition": spec_row.get("definition"), "kind": spec_row.get("kind")}
    return {"value": value, "coverage": "known", "unit": reading.get("unit") or spec_row.get("unit"),
            "source": reading.get("source") or spec_row.get("source"),
            "measured_year": reading.get("year"),
            "definition": spec_row.get("definition"),
            "kind": reading.get("kind") or spec_row.get("kind")}


def reading_number(number_id, record_country, spec, field, *, source_id, digits, tick):
    """A number as the record carries it: raw reading, its own source and year."""
    prov = _provenance(record_country, spec, field)
    missing = prov["value"] is None
    return {
        "id": number_id,
        "field": field,
        "value": None if missing else float(prov["value"]),
        "display": UNKNOWN_DISPLAY if missing else format_number(prov["value"], digits),
        "digits": digits,
        "unit": prov["unit"],
        "source": prov["source"],
        "source_id": source_id,
        "measured_year": prov["measured_year"],
        "definition": prov["definition"],
        "kind": prov["kind"] or "raw",
        "coverage": prov["coverage"],
        "basis": "reading",
        "tick": tick,
        "inputs": [],
        "zero_is_measured": prov["value"] == 0,
    }


def computed_number(number_id, inputs, *, field, unit, digits, tick, operation, operation_name):
    """A number this issue computed: it names its inputs, keeps them unrounded, and takes the weakest coverage.

    The exact inputs are recorded beside the value, because a reader who subtracts
    the two displayed numbers can get a different digit from the one printed: 29.1
    minus 14.9 is 14.2, and the number computed from 29.14 and 14.87 is 14.27,
    which prints as 14.3. Both facts are true, and an issue that shows only the
    rounded pair looks like bad arithmetic. So the gap is measured, recorded, and
    said out loud in the sentence that carries the number.
    """
    order = [n["id"] for n in inputs]
    by_id = {n["id"]: n for n in inputs}
    exact = {i: by_id[i]["value"] for i in order}
    coverage = weakest([by_id[i]["coverage"] for i in order])
    missing = any(v is None for v in exact.values())
    value = None if missing else operation([exact[i] for i in order])
    shown = [float(by_id[i]["display"].replace(",", "")) if not missing else None for i in order]
    gap = 0.0 if missing else abs(round(operation(shown), digits) - round(value, digits))
    return {
        "id": number_id,
        "field": field,
        "value": None if missing else float(value),
        "display": UNKNOWN_DISPLAY if missing else format_number(value, digits),
        "digits": digits,
        "unit": unit,
        "source": "محسوب في النشرة من " + " و".join(order),
        "source_id": "computed",
        "measured_year": None,
        "definition": "حساب على قراءات النشرة نفسها، مش قراءة مستقلة",
        "kind": "computed",
        "coverage": "missing" if missing else coverage,
        "basis": "computed",
        "tick": tick,
        "inputs": order,
        "operation": operation_name,
        "exact_inputs": exact,
        "rounding": {"digits": digits, "display_gap": gap,
                     "note_ar": ROUNDING_NOTE if gap > 1e-9 else ""},
        "zero_is_measured": all(v is not None for v in exact.values()),
    }


def claim(claim_id, text_ar, numbers, assertion):
    return {
        "id": claim_id,
        "text_ar": text_ar,
        "numbers": [n["id"] for n in numbers],
        "assertion": assertion,
        "publishable": True,
        "not_publishable_because": [],
    }


def _sources_for(issue, register):
    wanted = {n["source_id"] for n in issue["numbers"]}
    entries = []
    for entry in register.get("sources") or []:
        if entry.get("id") in wanted:
            entries.append({key: entry.get(key) for key in
                            ("id", "label", "license", "license_url", "attribution_ar",
                             "arsenal_record", "arsenal_verdict", "checked_on")})
    return entries


def validate(issue, contract, register):
    """Every way this issue can be wrong, as sentences. Empty means it holds."""
    problems = []
    if issue.get("contract") != contract.get("contract"):
        problems.append("contract: %r is not %r" % (issue.get("contract"), contract.get("contract")))
    for key in contract.get("issue_required") or []:
        if key not in issue:
            problems.append("issue: missing %r" % key)

    registered = {e.get("id"): e for e in register.get("sources") or []}
    numbers = {n.get("id"): n for n in issue.get("numbers") or []}
    for number in issue.get("numbers") or []:
        name = number.get("id")
        for key in contract.get("number_required") or []:
            if key not in number:
                problems.append("number %s: missing %r" % (name, key))
        if number.get("kind") not in KINDS:
            problems.append("number %s: kind %r" % (name, number.get("kind")))
        if number.get("basis") not in BASES:
            problems.append("number %s: basis %r" % (name, number.get("basis")))
        if number.get("coverage") not in COVERAGES:
            problems.append("number %s: coverage %r" % (name, number.get("coverage")))
        if number.get("coverage") == "missing":
            if number.get("value") is not None:
                problems.append("number %s: missing coverage with a value" % name)
            if number.get("display") != UNKNOWN_DISPLAY:
                problems.append("number %s: a missing reading must print as %r, not %r"
                                % (name, UNKNOWN_DISPLAY, number.get("display")))
        else:
            if number.get("value") is None:
                problems.append("number %s: value is null but coverage is %r"
                                % (name, number.get("coverage")))
            elif number.get("display") != format_number(number["value"], number.get("digits") or 0):
                problems.append("number %s: display %r is not its value at %s digits"
                                % (name, number.get("display"), number.get("digits")))
            if number.get("value") == 0 and not number.get("zero_is_measured"):
                problems.append("number %s: a zero reading must say it was measured" % name)
        for key in ("unit", "source", "definition"):
            if not (number.get(key) or "").strip():
                problems.append("number %s: empty %r - a number without %s is not a number"
                                % (name, key, key))
        # A missing reading has no year either: the year is a fact about the reading,
        # and a number that admits it has no reading is not hiding a year with it.
        if (number.get("measured_year") in (None, "")
                and number.get("kind") not in ("design", "computed")
                and number.get("coverage") != "missing"):
            problems.append("number %s: no measured year" % name)
        source = registered.get(number.get("source_id"))
        if source is None and number.get("source_id") != "computed":
            problems.append("number %s: source %r is not in the register"
                            % (name, number.get("source_id")))
        elif source is not None and not (source.get("license") or "").strip():
            problems.append("number %s: source %r carries no licence"
                            % (name, number.get("source_id")))
        if number.get("kind") == "computed" and number.get("operation") and number.get("value") is not None:
            exact = number.get("exact_inputs") or {}
            order = number.get("inputs") or []
            if number["operation"] != "subtract" or len(order) != 2 or any(i not in exact for i in order):
                problems.append("number %s: the operation %r cannot be checked from what it records"
                                % (name, number["operation"]))
            else:
                expected = exact[order[0]] - exact[order[1]]
                if abs(expected - number["value"]) > 1e-9:
                    problems.append("number %s: %r is not %r - %r" % (name, number["value"],
                                                                      exact[order[0]], exact[order[1]]))
                shown = [float(numbers[i]["display"].replace(",", "")) for i in order]
                gap = abs(round(shown[0] - shown[1], number.get("digits") or 0)
                          - round(number["value"], number.get("digits") or 0))
                if gap > 1e-9 and not (number.get("rounding") or {}).get("note_ar"):
                    problems.append("number %s: the displayed inputs give %r and the number prints %r, "
                                    "with no note saying the arithmetic uses unrounded values"
                                    % (name, round(shown[0] - shown[1], number.get("digits") or 0),
                                       number["display"]))
        if number.get("kind") == "computed":
            inputs = [numbers.get(i) for i in (number.get("inputs") or [])]
            if not inputs or any(i is None for i in inputs):
                problems.append("number %s: computed without its inputs" % name)
            else:
                expected = weakest([i["coverage"] for i in inputs])
                if number["coverage"] != ("missing" if any(i["value"] is None for i in inputs)
                                          else expected):
                    problems.append("number %s: computed coverage %r is not the weakest of its inputs (%r)"
                                    % (name, number["coverage"], expected))

    for entry in issue.get("claims") or []:
        name = entry.get("id")
        for key in contract.get("claim_required") or []:
            if key not in entry:
                problems.append("claim %s: missing %r" % (name, key))
        cited = [numbers.get(i) for i in entry.get("numbers") or []]
        if not cited or any(c is None for c in cited):
            problems.append("claim %s: cites a number that is not in this issue" % name)
            continue
        carried = set()
        for number in cited:
            carried.add(number.get("display"))
            carried.add(str(number.get("measured_year")))
            carried.add(str(number.get("tick")))
        for cited_number in cited:
            rounding = cited_number.get("rounding") or {}
            if rounding.get("note_ar") and cited_number.get("display") in (entry.get("text_ar") or ""):
                if rounding["note_ar"] not in entry["text_ar"]:
                    problems.append("claim %s: prints %r without saying the arithmetic uses unrounded values"
                                    % (name, cited_number["display"]))
        for numeral in numerals(entry.get("text_ar")):
            if numeral not in carried:
                problems.append("claim %s: the text prints %r and no cited number carries it"
                                % (name, numeral))
        verdicts = {registered.get(n.get("source_id"), {}).get("arsenal_verdict")
                    for n in cited if n.get("source_id") != "computed"}
        if issue.get("data_status") == "dummy":
            if entry.get("publishable"):
                problems.append("claim %s: a dummy world cannot publish a claim" % name)
        elif any(v != "allowed" for v in verdicts) and entry.get("publishable"):
            problems.append("claim %s: publishable on a source Arsenal has not allowed (%r)"
                            % (name, sorted(v for v in verdicts if v)))

    listed = {s.get("id") for s in issue.get("sources") or []}
    for number in issue.get("numbers") or []:
        if number.get("source_id") not in listed and number.get("source_id") != "computed":
            problems.append("number %s: source %r is missing from the issue's source list"
                            % (number.get("id"), number.get("source_id")))
    return problems


def build_issue(*, record, world, tick_no, contract, register, spec, engine_commit,
                snapshot_file, ticks_run):
    """One issue, built from a snapshot, refused rather than published if it breaks the contract."""
    full = [c for c in world["countries"] if getattr(c, "tier", "") == "full"]
    if not full:
        raise NewsletterRefused(["world: no full-tier seat to report on"])
    ranked = sorted(full, key=lambda c: (-(c.pop or -1), c.code))
    chosen = ranked[0]
    row = next((r for r in record["countries"] if r["code"] == chosen.code), None)
    if row is None:
        raise NewsletterRefused(["world: %s is not in the imported record" % chosen.code])

    birth = reading_number("n-birth", row, spec, "birth_rate", source_id="wb-wdi", digits=1, tick=tick_no)
    death = reading_number("n-death", row, spec, "death_rate", source_id="wb-wdi", digits=1, tick=tick_no)
    pop = reading_number("n-pop", row, spec, "pop_total", source_id="un-desa", digits=0, tick=tick_no)
    increase = computed_number("n-increase", [birth, death], field="natural_increase",
                               unit="لكل 1000 في السنة", digits=1, tick=tick_no,
                               operation=lambda v: v[0] - v[1], operation_name="subtract")

    def year_text(number):
        return str(number["measured_year"]) if number.get("measured_year") else "غير متاحة"

    claims = [
        claim("c-pop",
              "أكبر مقعد كامل سكانًا عند التكة %d: %s بـ%s نسمة."
              % (tick_no, row["name_ar"], pop["display"]),
              [pop], {"subject": chosen.code, "field": "pop_total", "relation": "rank_first",
                      "value": pop["value"]}),
        claim("c-birth",
              "معدل المواليد في %s %s لكل ألف، قراءة %s." % (row["name_ar"], birth["display"],
                                                              year_text(birth)),
              [birth], {"subject": chosen.code, "field": "birth_rate", "relation": "equals",
                        "value": birth["value"]}),
        claim("c-death",
              "معدل الوفيات %s لكل ألف، قراءة %s." % (death["display"], year_text(death)),
              [death], {"subject": chosen.code, "field": "death_rate", "relation": "equals",
                        "value": death["value"]}),
        claim("c-increase",
              "الزيادة الطبيعية %s لكل ألف%s: %s مواليد ناقص %s وفيات."
              % (increase["display"],
                 (" (%s)" % increase["rounding"]["note_ar"]) if increase["rounding"]["note_ar"] else "",
                 birth["display"], death["display"]),
              [increase, birth, death],
              {"subject": chosen.code, "field": "natural_increase", "relation": "equals",
               "value": increase["value"]}),
    ]

    issue = {
        "contract": CONTRACT_VERSION,
        "issue": {
            "id": "nashra-%s-t%d" % (chosen.code.lower(), tick_no),
            "tick": tick_no,
            "snapshot": {
                "state_digest": tick_module.state_hash(world),
                "engine_commit": engine_commit,
                "snapshot_file": snapshot_file,
                "ticks_run": ticks_run,
                "seed": world["world"].get("seed"),
            },
            "values": world["world"].get("values"),
            "dummy": bool(world["world"].get("dummy")),
        },
        "event": {
            "kind": "demographic_bulletin",
            "where": chosen.code,
            "where_name_ar": row["name_ar"],
            "what_ar": "نشرة سكان المقعد الأكبر بين المقاعد الكاملة عند التكة %d" % tick_no,
        },
        "numbers": [pop, birth, death, increase],
        "claims": claims,
        "data_status": "dummy" if world["world"].get("dummy") else "live",
    }
    issue["sources"] = _sources_for(issue, register)

    if issue["data_status"] == "dummy":
        for entry in issue["claims"]:
            entry["publishable"] = False
            entry["not_publishable_because"].append("data_status: dummy")
    verdicts = {s["id"]: s.get("arsenal_verdict") for s in issue["sources"]}
    for entry in issue["claims"]:
        cited = {n["source_id"] for n in issue["numbers"] if n["id"] in entry["numbers"]}
        undecided = sorted(i for i in cited if verdicts.get(i) not in (None, "allowed"))
        if undecided:
            entry["publishable"] = False
            entry["not_publishable_because"].append(
                "source not admitted by Arsenal: " + ", ".join(undecided))

    problems = validate(issue, contract, register)
    if problems:
        raise NewsletterRefused(problems)
    return issue
