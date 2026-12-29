"""The importer, and the four things it refuses."""
import csv

from .derive import gdp_per_capita, satisfaction_scores

REQUIRED_FIELD_COLUMNS = ["subsystem", "field", "unit", "source", "measured_year",
                          "definition", "kind", "missing_rule", "conversion"]
REQUIRED_CATALOGUE_COLUMNS = ["code", "name_ar", "name_en", "region", "entity"]
KINDS = {"raw", "derived", "design"}
# An entity is either a surface state or a subsurface one. A subsurface entity is
# not a state with a smaller polygon: it has no surface polygon and no country colour,
# and it is drawn only when the underground layer is opened.
ENTITIES = ("state", "subsurface")


class ImportRefused(Exception):
    def __init__(self, code, detail):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def load_field_spec(path):
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ImportRefused("field_spec_empty", "the field map has no rows")
    missing_cols = [c for c in REQUIRED_FIELD_COLUMNS if c not in rows[0]]
    if missing_cols:
        raise ImportRefused("field_spec_columns", f"missing columns: {', '.join(missing_cols)}")
    for i, row in enumerate(rows, start=2):
        for col in ("unit", "source", "measured_year", "definition", "missing_rule"):
            if not (row.get(col) or "").strip():
                raise ImportRefused(
                    "field_spec_incomplete",
                    f"line {i} field {row.get('field')!r} has no {col}",
                )
        kind = (row.get("kind") or "").strip()
        if kind not in KINDS:
            raise ImportRefused("field_spec_bad_kind", f"line {i} kind {kind!r}")
        if kind == "design" and row["measured_year"].strip() != "not measured":
            raise ImportRefused(
                "field_spec_year",
                f"line {i} field {row['field']!r} is a design value but claims a measurement year",
            )
    return {r["field"].strip(): r for r in rows}


def load_catalogue(path, expected_rows, expected_entities=None):
    """Read the catalogue and count it against what the values file declares.

    `expected_entities` is the declared split, {"state": 194, "subsurface": 1}. The
    file is counted, never trusted: a row whose entity is neither declared value is
    refused, and so is a split that does not add up to the declared numbers.
    """
    with open(path, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        raise ImportRefused("catalogue_empty", "the catalogue has no rows")
    missing_cols = [c for c in REQUIRED_CATALOGUE_COLUMNS if c not in rows[0]]
    if missing_cols:
        raise ImportRefused("catalogue_columns", f"missing columns: {', '.join(missing_cols)}")
    if len(rows) != expected_rows:
        raise ImportRefused(
            "catalogue_rows",
            f"{len(rows)} rows, the values file requires exactly {expected_rows}",
        )
    seen, dupes = set(), []
    for r in rows:
        code = (r["code"] or "").strip()
        if not code:
            raise ImportRefused("catalogue_code", f"a row has no code: {r}")
        if code in seen:
            dupes.append(code)
        seen.add(code)
    if dupes:
        raise ImportRefused("duplicate_code", f"duplicated codes: {', '.join(sorted(dupes))}")
    counts = {name: 0 for name in ENTITIES}
    for i, r in enumerate(rows, start=2):
        entity = (r.get("entity") or "").strip()
        if entity not in ENTITIES:
            raise ImportRefused(
                "catalogue_entity",
                f"line {i} entity {entity!r}, expected one of {', '.join(ENTITIES)}",
            )
        counts[entity] += 1
    if expected_entities:
        for entity, declared in expected_entities.items():
            if entity not in ENTITIES:
                raise ImportRefused("catalogue_entity", f"declared entity {entity!r} is not one of {', '.join(ENTITIES)}")
            if counts.get(entity, 0) != declared:
                raise ImportRefused(
                    "catalogue_entity_split",
                    f"{counts.get(entity, 0)} rows with entity {entity!r}, the values file declares {declared}",
                )
    return rows


def service_spend_per_head(health, education, transport, communication, gdp, pop):
    """Health, education, transport and communication per head, from the four COFOG lines.

    A missing line makes the field unknown: the whole of economic affairs is never
    substituted for the transport and communication groups inside it.
    """
    lines = {"cofog_707_health": health, "cofog_709_education": education,
             "cofog_7045_transport": transport, "cofog_7046_communication": communication}
    missing = sorted(k for k, v in lines.items() if v is None)
    if missing:
        return None, "missing COFOG lines: " + ", ".join(missing)
    if gdp is None or not pop:
        return None, "gdp_nominal or pop_total missing"
    return sum(lines.values()) / 100 * gdp / pop, None


def in_window(year, reference_year, window=2):
    return year is not None and (reference_year - window) <= year <= reference_year


def derive_pass(fields, formulas, surface=True):
    """Fill the derived fields that have inputs. Anything without inputs stays unknown.

    `surface` is the entity type: a subsurface entity provides no surface services, so
    that component stays unknown for it and no assumption stands in for a reading that
    cannot exist.
    """
    raw = lambda k: (fields[k]["raw"] if k in fields and "raw" in fields[k] else None)
    gdppc, why = gdp_per_capita(raw("gdp_nominal"), raw("pop_total"))
    if gdppc is None:
        fields["gdp_per_capita"] = {"derived": True, "unknown": True, "reason": why}
    else:
        fields["gdp_per_capita"] = {"derived": True, "computed": gdppc,
                                    "formula": "gdp_nominal / pop_total"}
    spend, why = service_spend_per_head(raw("cofog_707_health"), raw("cofog_709_education"),
                                       raw("cofog_7045_transport"), raw("cofog_7046_communication"),
                                       raw("gdp_nominal"), raw("pop_total"))
    if spend is None:
        fields["service_spend_pc"] = {"derived": True, "unknown": True, "reason": why}
    else:
        fields["service_spend_pc"] = {"derived": True, "computed": spend,
                                      "formula": "(707 + 709 + 7045 + 7046) x output / population"}
    parts, sat, missing, known, on_assumption, not_known, assumed = satisfaction_scores(
        kcal=raw("food_supply_kcal"), unemployment=raw("unemployment"),
        institutions=raw("institutions"), tax_burden=raw("tax_burden"),
        freedoms=raw("freedoms_index"), gdppc=gdppc,
        cleanliness_index=raw("cleanliness_index"), service_spend_pc=spend,
        f=formulas, inflation=raw("inflation_cpi"), surface=surface)
    if sat is None:
        fields["satisfaction"] = {"derived": True, "unknown": True, "coverage": 0.0,
                                  "assumed": 0.0, "missing_weight": 100.0,
                                  "assumed_inputs": [], "missing": missing,
                                  "reason": "no satisfaction input available"}
    else:
        fields["satisfaction"] = {"derived": True, "computed": sat,
                                  "formula": "weighted seven scores, renormalised",
                                  "coverage": known, "assumed": on_assumption,
                                  "missing_weight": not_known,
                                  "assumed_inputs": assumed, "missing": missing,
                                  "components": {k: v for k, v in parts.items() if v is not None}}
    return fields


def import_world(catalogue_rows, field_spec, readings, reference_year, formulas):
    """Build country records. A missing reading is unknown, never zero."""
    countries = []
    for row in catalogue_rows:
        code = row["code"].strip()
        given = readings.get(code, {})
        fields = {}
        for name, spec in field_spec.items():
            # A derived field is never imported as data: it is computed by the tick
            # from its inputs. Importing a reading for it is what let an imported
            # satisfaction number sit next to a computed one.
            if spec["kind"] == "derived":
                fields[name] = {"derived": True, "status": "computed_by_tick",
                                "source": spec["source"], "unit": spec["unit"]}
                continue
            if spec["kind"] == "design":
                entry = given.get(name)
                if entry is None or entry[0] is None:
                    fields[name] = {"design": None, "unknown": True,
                                    "reason": "no design value for this country"}
                else:
                    fields[name] = {"design": entry[0], "unit": spec["unit"],
                                    "source": spec["source"], "year": None}
                continue
            entry = given.get(name)
            if entry is None:
                fields[name] = {"unknown": True, "reason": "no reading for this country"}
                continue
            value, year = entry
            if value is None:
                fields[name] = {"unknown": True, "reason": "reading is empty"}
                continue
            if not in_window(year, reference_year):
                fields[name] = {
                    "unknown": True,
                    "reason": f"reading year {year} is outside {reference_year}-2..{reference_year}",
                }
                continue
            fields[name] = {
                "raw": value,
                "unit": spec["unit"],
                "source": spec["source"],
                "year": year,
                "kind": spec["kind"],
            }
        if "satisfaction" in field_spec:
            derive_pass(fields, formulas, surface=(row.get("entity") or "state") != "subsurface")
        countries.append({
            "code": code,
            "name_ar": row["name_ar"],
            "name_en": row["name_en"],
            "region": row["region"],
            "entity": (row.get("entity") or "state").strip(),
            "fields": fields,
        })
    return countries


def missing_report(countries, field_spec):
    """Unknown counts per raw field, separately, never a single total.

    Derived fields are not counted here: they are not readings, so they cannot be
    missing. What the tick could not compute is reported by the tick itself.
    """
    out = {}
    for name, spec in field_spec.items():
        def missing(entry):
            if entry.get("unknown"):
                return True
            if entry.get("derived"):
                return "computed" not in entry          # derived but nothing to compute it from
            return False
        out[name] = sum(1 for c in countries if missing(c["fields"][name]))
    return out


def derived_fields(field_spec):
    return [n for n, s in field_spec.items() if s["kind"] == "derived"]


def declared_entities(world_values):
    """The entity split the values file declares, or None when it declares none."""
    if "catalogue_surface" not in world_values or "catalogue_subsurface" not in world_values:
        return None
    return {"state": world_values["catalogue_surface"],
            "subsurface": world_values["catalogue_subsurface"]}


def entity_counts(rows):
    """The split the rows actually carry, counted the same way load_catalogue counts it."""
    counts = {name: 0 for name in ENTITIES}
    for r in rows:
        entity = (r.get("entity") or "").strip()
        counts[entity] = counts.get(entity, 0) + 1
    return counts
