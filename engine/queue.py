"""The request queue over the world's 1746 places.

The rules are the owner's, from his execution model of 30 December 2026 (the text is kept in
docs/place-request-queue.md §١, and nothing here goes past it):

- 194 AI states, each responsible for its country, its resources and its budget; 1746 places
  (a capital, two cities and six villages in every surface state), each with an AI responsible
  for it, drawn on the map with its state;
- institutions — hospital, police, army, school, factory — each ask for labour, budget,
  maintenance and expansion;
- the AI measures the shortfall at its place, raises a request with the reason, the evidence,
  the location, the resources, the labour, the expertise, the build time and the operation,
  and the request enters the player's queue: execute, defer or reject, and the decision is
  recorded;
- execution is a project built over ticks, not a building that appears; when it completes it
  is working capacity, and the AI asks for what comes next;
- an AI request passes the same build condition a human one passes: no building without
  resources, labour, expertise, build time and operation, and no request without evidence of
  the shortfall;
- a cost or a duration that is not decided stays unknown and is never invented to let a
  project move; unknown country resources stop the request and name what is missing, and they
  never become zero.

The five place states are his, and they are derived, never stored: a place is `being_built`
while a project of it runs, `awaiting_execution` while a request of it is in the player's
queue or ordered and not started, `broken` when a request was stopped or a built facility is
not operating, `needs` while a measured shortfall (or an unmeasurable one) is open, and
`complete` when nothing is open. The state is read off the requests and the facilities, so
there is one owner per fact: nothing writes a place's state directly.

The build condition itself is not re-implemented here. `engine/works.ConstructionProject` owns
it, and this module builds one from the request and asks it to start: an AI request and a
human one go through the same code and get the same refusal, by name.
"""
from __future__ import annotations

import json
from typing import Optional

from engine import works

PLACE_STATES = ("needs", "awaiting_execution", "being_built", "complete", "broken")
REQUEST_STATES = ("raised", "deferred", "rejected", "approved", "started", "complete", "stopped")
DECISIONS = {"approve": "approved", "defer": "deferred", "reject": "rejected"}
GATE_FIELDS = ("site", "resources", "labour", "expertise", "build_time", "operation")
GATE_ARABIC = {"site": "الموقع", "resources": "الموارد", "labour": "العمالة",
               "expertise": "الخبرة", "build_time": "زمن البناء", "operation": "التشغيل",
               "evidence": "الدليل"}

QUEUE_ERROR = "طابور الطلبات: "
UNDECIDED = "غير مقرر"
NO_EVIDENCE = "طلب من غير دليل نقص مرفوض"


class QueueError(ValueError):
    """A request, a decision or a transition that breaks its own contract."""


# --------------------------------------------------------------------------- readings

def reading(value=None, unit="", status="known", source="", reason="", register_row=""):
    """One field of a request: its value, its unit, its source, and its status."""
    return {"value": value, "unit": unit, "status": status, "source": source,
            "reason": reason, "register_row": register_row}


def is_known(row):
    return (row.get("status") == "known" and row.get("value") is not None
            and bool(str(row.get("source") or "").strip()))


def constant(config, name, country=None, fixture=None):
    """A constant the build needs, resolved for a country: decided, or undecided and named.

    A fixture can supply it for one named country to demonstrate the machine. That value is
    labelled with the fixture's own source and is never written as a decision of the game.
    """
    if fixture:
        supplied = (fixture.get("countries", {}).get(country) or {}).get(name)
        if supplied is not None:
            return reading(supplied.get("value"), supplied.get("unit", ""), "known",
                           supplied.get("source", ""), "قيمة سيناريو اختبار، مش قرار")
    row = (config.get("constants") or {}).get(name)
    if row is None:
        raise QueueError(QUEUE_ERROR + "ثابت مش معلن في config/slice/queue.json: " + name)
    if row.get("status") == "decided":
        return reading(row.get("value"), row.get("unit", ""), "known", row.get("source", ""))
    return reading(None, row.get("unit", ""), "undecided", "",
                   row.get("why", ""), row.get("register_row") or "")


# --------------------------------------------------------------------------- shortfalls

def _shortfall(need, value, unit, denominator, denominator_label, readings, source):
    return {"need": need, "status": "known" if value > 0 else "none", "value": int(value),
            "unit": unit, "denominator": int(denominator),
            "denominator_label": denominator_label, "readings": readings, "source": source,
            "missing": "", "reason": ""}


def _unknown(need, missing, reason):
    return {"need": need, "status": "unknown", "value": None, "unit": "",
            "denominator": None, "denominator_label": "", "readings": {}, "source": "",
            "missing": missing, "reason": reason}


def measure(place, needs, source):
    """What the AI at this place measures: one shortfall per need that applies to its kind."""
    out = []
    inventory = place["inventory"]
    for need, rule in needs.items():
        if place["kind"] not in rule["applies_to"]:
            continue
        if inventory.get("status") == "unknown":
            out.append(_unknown(need, inventory.get("missing", "pop_total"), inventory.get("reason", "")))
            continue
        out.append(_measure_one(need, inventory, source))
    return out


def _measure_one(need, inventory, source):
    if need == "housing":
        households, units = inventory["households"], inventory["housing_units"]
        return _shortfall(need, households - units, "أسرة بلا وحدة سكنية", households,
                          "أسرة في الموضع", {"households": households, "housing_units": units}, source)
    if need == "hospital":
        cases, beds = inventory["hospital_cases"], inventory["hospital_beds"]
        return _shortfall(need, cases - beds, "حالة بلا سرير", cases, "حالة في الموضع",
                          {"hospital_cases": cases, "hospital_beds": beds}, source)
    if need == "police":
        posts, officers = inventory["police_posts"], inventory["police_officers"]
        return _shortfall(need, posts - officers, "شاغر شرطة", posts, "منصب شرطة في الموضع",
                          {"police_posts": posts, "police_officers": officers}, source)
    if need == "army":
        filled = inventory.get("commander_filled")
        return _shortfall(need, 0 if filled else 1, "وحدة بلا قائد", 1, "وحدة جيش في الموضع",
                          {"army_units": inventory.get("army_units"), "commander_filled": bool(filled)},
                          source)
    if need == "school":
        pupils, seats = inventory["school_pupils"], inventory["school_seats"]
        return _shortfall(need, pupils - seats, "طالب بلا مقعد", pupils, "طالب في الموضع",
                          {"school_pupils": pupils, "school_seats": seats}, source)
    if need == "water":
        people, connected = inventory["water_people"], inventory["water_connected"]
        return _shortfall(need, people - connected, "نسمة بلا وصلة مياه", people, "نسمة في القرية",
                          {"water_people": people, "water_connected": connected}, source)
    raise QueueError(QUEUE_ERROR + "نوع نقص مش معلن: " + need)


def country_funding(country, places_in_country):
    """The country's resource reading a request draws on: measured revenue, split over places.

    gdp_nominal × tax_burden is the country's tax revenue in its own money, both readings
    measured; dividing it by the country's places gives a pool per place. It is a pool, not an
    allocation: how the pool is split between projects is a policy row the register does not
    decide, so nothing here divides it further.
    """
    gdp = (country["fields"].get("gdp_nominal") or {}).get("raw")
    tax = (country["fields"].get("tax_burden") or {}).get("raw")
    missing = []
    if gdp is None:
        missing.append("gdp_nominal")
    if tax is None:
        missing.append("tax_burden")
    if missing:
        return reading(None, "عملة", "unknown", "", "قراءة ناقصة: " + ", ".join(missing))
    return reading(round(gdp * tax / 100.0 / places_in_country, 2), "عملة",
                   "known", "gdp_nominal × tax_burden ÷ عدد مواضع الدولة (عالم تجريبي)")


# --------------------------------------------------------------------------- requests

def request_id(place_id, need):
    return "REQ:%s:%s" % (place_id, need)


def reason_text(place, shortfall, labels):
    label = labels["need." + shortfall["need"]]
    readings = "، ".join("%s %s" % (key.replace("_", " "), value)
                         for key, value in shortfall["readings"].items())
    return ("%s في %s: نقص مقاس %s %s من %s %s (%s)."
            % (label, place["name"], format(shortfall["value"], ","), shortfall["unit"],
               format(shortfall["denominator"], ","), shortfall["denominator_label"], readings))


def raise_one(place, shortfall, country, places_in_country, config, labels, fixture, tick):
    """One request with its eight fields, or a stopped request when the country is unmeasured."""
    need = shortfall["need"]
    funding = country_funding(country, places_in_country)
    inventory = place["inventory"]
    available = inventory.get("workers") if inventory.get("status") == "known" else None
    if available is None:
        labour = reading(None, "عامل", "unknown", "",
                         "قراءة العمالة في الموضع مش موجودة (البطالة أو السكان ناقصين)")
    else:
        labour = reading(available, "عامل متاح", "known",
                         "سكان الموضع × (1 − البطالة) — العالم التجريبي")
    request = {
        "id": request_id(place["id"], need),
        "place_id": place["id"],
        "country": place["country"],
        "country_name": place["country_name"],
        "ai": place["ai"],
        "need": need,
        "quantity": shortfall["value"],
        "unit": shortfall["unit"],
        "reason": reason_text(place, shortfall, labels),
        "evidence": {key: shortfall[key] for key in
                     ("value", "unit", "denominator", "denominator_label", "readings", "source")},
        "location": {"place_id": place["id"], "name": place["name"], "country": place["country"],
                     "country_name": place["country_name"], "kind": place["kind"],
                     "x": place["x"], "y": place["y"], "lat": place["lat"], "lon": place["lon"]},
        "funding": funding,
        "resources": constant(config, "unit_cost", place["country"], fixture),
        "labour": labour,
        "expertise": constant(config, "expertise_basis", place["country"], fixture),
        "build_time": constant(config, "build_duration", place["country"], fixture),
        "operation": constant(config, "operation_cost", place["country"], fixture),
        "state": "raised",
        "tick": tick,
        "decision": None,
        "gate": None,
        "project": None,
        "history": [],
    }
    request["resources"]["unit"] = ("%s لكل %s" % (request["resources"]["unit"], shortfall["unit"])
                                    if request["resources"]["unit"] else shortfall["unit"])
    if not is_known(funding):
        # his rule: unknown country resources stop the request and name what is missing,
        # and they never become zero
        request["state"] = "stopped"
        request["history"].append({"tick": tick, "event": "stopped",
                                   "why": "موارد الدولة مجهولة: " + (funding["reason"] or "بلا قراءة")})
    return request


def evidence_ok(request):
    evidence = request.get("evidence") or {}
    return (evidence.get("value") is not None and evidence.get("denominator") is not None
            and bool(str(evidence.get("source") or "").strip()))


def gate(request, config, fixture=None):
    """The same build condition a human build passes, asked of this request.

    `works.ConstructionProject` owns the condition; this builds one from the request's own
    fields and lets it refuse by name. Nothing is invented to make it pass.
    """
    if not evidence_ok(request):
        return {"passed": False, "missing": ["evidence"], "message": NO_EVIDENCE, "reasons": {}}
    labour_demand = constant(config, "labour_demand", request["country"], fixture)
    requirements = {
        "site": works.Requirement(value=request["location"]["place_id"],
                                  source="world/dummy-places.json", status="provided"),
        "resources": works.Requirement(value=request["resources"].get("value"),
                                       source=request["resources"].get("source") or None,
                                       status="provided" if is_known(request["resources"]) else "undecided"),
        "labour": works.Requirement(value=labour_demand.get("value"),
                                    source=labour_demand.get("source") or None,
                                    status="provided" if is_known(labour_demand) else "undecided"),
        "expertise": works.Requirement(value=request["expertise"].get("value"),
                                       source=request["expertise"].get("source") or None,
                                       status="provided" if is_known(request["expertise"]) else "undecided"),
        "build_time": works.Requirement(value=request["build_time"].get("value"),
                                        source=request["build_time"].get("source") or None,
                                        status="provided" if is_known(request["build_time"]) else "undecided"),
        "operation": works.Requirement(value=request["operation"].get("value"),
                                       source=request["operation"].get("source") or None,
                                       status="provided" if is_known(request["operation"]) else "undecided"),
    }
    project = works.ConstructionProject(id=request["id"], owner=request["country"],
                                        technology="", requirements=requirements)
    reasons = {"site": {"status": "provided", "reason": "الموقع معروف: " + request["location"]["place_id"],
                        "register_row": ""}}
    for name in ("resources", "labour", "expertise", "build_time", "operation"):
        source = labour_demand if name == "labour" else request[name]
        reasons[name] = {"status": source.get("status"), "reason": source.get("reason", ""),
                         "register_row": source.get("register_row", "")}
    try:
        project.start()
    except works.WorksError as exc:
        missing = list(project.missing())
        return {"passed": False, "missing": missing,
                "message": works.BUILD_REFUSAL + "، ".join(GATE_ARABIC[name] for name in missing),
                "refusal_from_the_engine": str(exc), "reasons": reasons}
    return {"passed": True, "missing": [], "message": "", "reasons": reasons}


# --------------------------------------------------------------------------- the queue

class Queue:
    """One world's queue: the places, the requests, the ledger and the tick."""

    def __init__(self, state, config, labels, countries, places_record, fixture=None):
        self.state = state
        self.config = config
        self.labels = labels
        self.countries = countries
        self.places = {place["id"]: place for place in state["places"]}
        self.places_in_country = {}
        for place in state["places"]:
            self.places_in_country[place["country"]] = self.places_in_country.get(place["country"], 0) + 1
        self.source = state["source"]
        self.fixture = fixture

    # -- reads
    def request(self, request_id_):
        for request in self.state["requests"]:
            if request["id"] == request_id_:
                return request
        raise QueueError(QUEUE_ERROR + "طلب مش موجود: " + str(request_id_))

    def requests_of(self, place_id):
        return [request for request in self.state["requests"] if request["place_id"] == place_id]

    # -- writes
    def decide(self, request, decision, note=""):
        if decision not in DECISIONS:
            raise QueueError(QUEUE_ERROR + "قرار مش معلن: " + str(decision))
        if request["state"] == "stopped":
            raise QueueError(QUEUE_ERROR + "الطلب موقوف على قراءة ناقصة، ومابيتقررش عليه")
        if request["state"] not in ("raised", "deferred"):
            raise QueueError(QUEUE_ERROR + "الطلب «%s» حالته «%s» ومش مستني قرار"
                             % (request["id"], request["state"]))
        tick = self.state["tick"]
        request["state"] = DECISIONS[decision]
        request["decision"] = {"tick": tick, "decision": decision, "note": note}
        request["history"].append({"tick": tick, "event": "decision", "decision": decision, "note": note})
        if decision == "approve":
            request["gate"] = gate(request, self.config, self.fixture)
        self.state["ledger"].append({"tick": tick, "request": request["id"], "decision": decision,
                                     "note": note})
        return request

    def start(self, request):
        if request["state"] != "approved":
            raise QueueError(QUEUE_ERROR + "الطلب «%s» مش معتمد، حالته «%s»"
                             % (request["id"], request["state"]))
        result = gate(request, self.config, self.fixture)
        request["gate"] = result
        if not result["passed"]:
            request["history"].append({"tick": self.state["tick"], "event": "refused",
                                       "why": result["message"]})
            return result
        duration = request["build_time"]["value"]
        request["project"] = {"state": "building", "remaining": int(duration), "total": int(duration)}
        request["state"] = "started"
        request["history"].append({"tick": self.state["tick"], "event": "started",
                                   "duration": int(duration)})
        return result

    def advance(self, ticks=1):
        completed = []
        for _ in range(int(ticks)):
            self.state["tick"] += 1
            for request in list(self.state["requests"]):
                if request["state"] != "started":
                    continue
                project = request["project"]
                project["remaining"] -= 1
                if project["remaining"] > 0:
                    continue
                self._complete(request, self.places[request["place_id"]])
                completed.append(request["id"])
        return completed

    def _complete(self, request, place):
        quantity = int(request["quantity"])
        inventory = place["inventory"]
        field = {"housing": "housing_units", "hospital": "hospital_beds", "police": "police_officers",
                 "army": None, "school": "school_seats", "water": "water_connected"}[request["need"]]
        if field and inventory.get(field) is not None:
            inventory[field] += quantity
        if request["need"] == "army":
            inventory["commander_filled"] = True
        required = request["operation"].get("value")
        available = inventory.get("workers")
        operating = True
        why = ""
        if required is None:
            operating = False
            why = "التشغيل مش مقرر: كلفة الصيانة والطاقم"
        elif available is None:
            operating = False
            why = "المتاح من العمالة في الموضع مجهول"
        elif int(required) > int(available):
            operating = False
            why = "الشاغر فضل شاغر: مطلوب %s عامل تشغيل والمتاح %s" % (required, available)
        place.setdefault("facilities", []).append({
            "id": "FAC:%s" % request["id"], "need": request["need"], "capacity": quantity,
            "operating": operating, "reason": why, "tick": self.state["tick"],
        })
        request["project"]["state"] = "complete"
        request["state"] = "complete"
        request["history"].append({"tick": self.state["tick"], "event": "complete",
                                   "operating": operating})
        place["shortfalls"] = measure(place, self.config["needs"], self.source)
        open_needs = {request["need"] for request in self.requests_of(place["id"])
                      if request["state"] in ("raised", "deferred", "approved", "started")}
        for shortfall in place["shortfalls"]:
            if shortfall["status"] == "known" and shortfall["value"] > 0 \
                    and shortfall["need"] not in open_needs:
                self.state["requests"].append(raise_one(
                    place, shortfall, self.countries[place["country"]],
                    self.places_in_country[place["country"]], self.config, self.labels,
                    self.fixture, self.state["tick"]))
                break

    def stop_operation(self, place_id, facility_id, why):
        place = self.places[place_id]
        for facility in place.get("facilities", []):
            if facility["id"] == facility_id:
                facility["operating"] = False
                facility["reason"] = why
                return facility
        raise QueueError(QUEUE_ERROR + "مرفق مش موجود: " + facility_id)

    # -- derived
    def derive_states(self):
        by_place = {}
        for request in self.state["requests"]:
            by_place.setdefault(request["place_id"], []).append(request)
        counts = {name: 0 for name in PLACE_STATES}
        for place in self.state["places"]:
            place["state"] = place_state(place, by_place.get(place["id"], []))
            counts[place["state"]] += 1
        self.state["place_state_counts"] = counts
        return counts

    def summary(self):
        counts = self.derive_states()
        requests = self.state["requests"]
        by_state = {name: 0 for name in REQUEST_STATES}
        for request in requests:
            by_state[request["state"]] = by_state.get(request["state"], 0) + 1
        measurements = sum(len(place["shortfalls"]) for place in self.state["places"])
        known = sum(1 for place in self.state["places"] for s in place["shortfalls"] if s["status"] == "known")
        unknown = sum(1 for place in self.state["places"] for s in place["shortfalls"] if s["status"] == "unknown")
        none = sum(1 for place in self.state["places"] for s in place["shortfalls"] if s["status"] == "none")
        decisions = {"approve": 0, "defer": 0, "reject": 0}
        for entry in self.state["ledger"]:
            decisions[entry["decision"]] = decisions.get(entry["decision"], 0) + 1
        facilities = [f for place in self.state["places"] for f in place.get("facilities", [])]
        return {
            "tick": self.state["tick"],
            "places": {"value": len(self.state["places"]),
                       "denominator": self.state["counts"]["denominator_places"],
                       "status": "decided"},
            "place_states": {name: {"value": counts[name], "denominator": len(self.state["places"]),
                                    "status": "implemented"} for name in PLACE_STATES},
            "requests": {"value": len(requests), "denominator": measurements, "status": "implemented"},
            "request_states": {name: {"value": by_state.get(name, 0), "denominator": len(requests),
                                      "status": "implemented"} for name in REQUEST_STATES},
            "measurements": {"value": measurements, "denominator": measurements,
                             "status": "implemented", "known": known, "unknown": unknown, "none": none},
            "decisions": {name: {"value": decisions.get(name, 0), "denominator": len(self.state["ledger"]),
                                 "status": "implemented"} for name in DECISIONS},
            "facilities": {"value": len(facilities), "denominator": len(facilities),
                           "operating": sum(1 for f in facilities if f["operating"]),
                           "not_operating": sum(1 for f in facilities if not f["operating"]),
                           "status": "implemented"},
            "constants": {name: {"status": row.get("status"), "register_row": row.get("register_row"),
                                 "register_phase": row.get("register_phase")}
                          for name, row in self.config["constants"].items()},
        }

    def to_dict(self):
        return self.state

    @classmethod
    def from_dict(cls, state, config, labels, countries, fixture=None):
        return cls(state, config, labels, countries, None, fixture)


def place_state(place, requests):
    if any(request["state"] == "started" for request in requests):
        return "being_built"
    if any(request["state"] in ("raised", "deferred", "approved") for request in requests):
        return "awaiting_execution"
    if any(request["state"] == "stopped" for request in requests):
        return "broken"
    if any(not facility.get("operating", True) for facility in place.get("facilities", [])):
        return "broken"
    if any(shortfall["status"] == "unknown" or (shortfall["status"] == "known" and shortfall["value"] > 0)
           for shortfall in place["shortfalls"]):
        return "needs"
    return "complete"


def build_queue(world, places_record, config, labels, fixture=None, tick=0):
    """The whole queue from the world file and the generated places."""
    places = [dict(place) for place in places_record["places"]]
    per_country = {}
    for place in places:
        per_country[place["country"]] = per_country.get(place["country"], 0) + 1
    countries = {country["code"]: country for country in world["countries"]}
    source = "world/dummy-places.json (fixture مولّد، بذرة %s)" % places_record.get("seed")
    state = {
        "world": {"dummy": world["world"].get("dummy", True),
                  "label": world["world"].get("label", ""),
                  "seed": world["world"].get("seed"),
                  "entities": world["world"].get("entities", {}),
                  "reference_year": world["world"].get("reference_year")},
        "structure": config["place_structure"],
        "counts": places_record["counts"],
        "source": source,
        "tick": tick,
        "places": places,
        "requests": [],
        "ledger": [],
        "fixture": fixture,
    }
    queue = Queue(state, config, labels, countries, places_record, fixture)
    for place in places:
        place["shortfalls"] = measure(place, config["needs"], source)
        place.setdefault("facilities", [])
        for shortfall in place["shortfalls"]:
            if shortfall["status"] == "known" and shortfall["value"] > 0:
                state["requests"].append(raise_one(place, shortfall, countries[place["country"]],
                                                   per_country[place["country"]], config, labels,
                                                   fixture, tick))
    queue.derive_states()
    return queue


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)
