"""The eighth test, as a proposal. It closes stage 2. Not in tests/, not published.

Why it is needed. The seven tests close the population: the accounting identity, the
household and person weights, the ledger, vacancies filled from people, school and
hospital capacity, genealogy acyclicity, and council voting weights. Not one of them
says that a named person holds a post, that every post is filled, or that a spy's
access comes from a post. Test 4 is the nearest, and it only says an institution's
vacancies are filled from people and the chain closes; it says nothing about the
named layer (office holders, advisers, revolution actors, spies).

Clause A  every named person holds a post that exists in an institution or the government
Clause B  every post in the named layer is filled by a named person
Clause C  a spy's access is derived from their post; a person with no post cannot be recruited

The contract it expects from the engine once stage 2 exists:

    state(world)["named"] = {
        "persons": [{"id": str, "post_id": str | None}],
        "posts":   [{"id": str, "kind": "institution" | "government", "holder_id": str | None}],
        "spies":   [{"person_id": str, "post_id": str}],
    }

Run it with:  python3 -m unittest proposals.test_named_layer -v
"""
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine import formulas, importer, tick, values  # noqa: E402
from tools import make_dummy_data  # noqa: E402

SPEC = importer.load_field_spec(os.path.join(ROOT, "data", "fields.csv"))
CAT = importer.load_catalogue(os.path.join(ROOT, "data", "catalogue.csv"), 195)
FORMULAS = formulas.coefficients(values.resolve()["values"])

POST_KINDS = ("institution", "government")


def violations(named):
    """Every way the named layer can be wrong, one string per violation, no counting."""
    out = []
    posts = {p["id"]: p for p in named.get("posts", [])}
    persons = {p["id"]: p for p in named.get("persons", [])}

    for post_id, post in posts.items():
        if post.get("kind") not in POST_KINDS:
            out.append("B:post-kind-unknown:" + post_id)
        holder = post.get("holder_id")
        if not holder:
            out.append("B:post-with-no-holder:" + post_id)
        elif holder not in persons:
            out.append("B:holder-is-not-a-named-person:" + post_id)

    for person_id, person in persons.items():
        post_id = person.get("post_id")
        if not post_id:
            out.append("A:person-without-a-post:" + person_id)
        elif post_id not in posts:
            out.append("A:post-does-not-exist:" + person_id)
        elif posts[post_id].get("holder_id") != person_id:
            out.append("A:post-holds-someone-else:" + person_id)

    for spy in named.get("spies", []):
        person_id = spy.get("person_id")
        person = persons.get(person_id)
        if person is None:
            out.append("C:spy-is-not-a-named-person:" + str(person_id))
            continue
        if not person.get("post_id"):
            out.append("C:spy-has-no-post:" + person_id)
            continue
        if spy.get("post_id") != person["post_id"]:
            out.append("C:spy-access-is-not-from-the-post:" + person_id)

    return out


def world(full=100):
    readings = make_dummy_data.build([r["code"] for r in CAT], list(SPEC))
    countries = importer.import_world(CAT, SPEC, readings, 2025, FORMULAS)
    record = {"world": {"dummy": True, "values": {"version": "test", "sha256": "x"}},
              "countries": countries}
    codes = [c["code"] for c in countries]
    return tick.build_world(record, set(codes[:full]), FORMULAS)


class TheNamedLayer(unittest.TestCase):
    def test_the_world_has_a_named_layer_and_it_holds(self):
        """Fails today: the state carries no named layer at all."""
        named = tick.state(world()).get("named")
        self.assertIsNotNone(named, "the named layer does not exist yet: no persons, no posts, no spies")
        self.assertEqual(violations(named), [])


class ItCatchesEachClause(unittest.TestCase):
    """A fixture per clause, so the test is not passing for want of anything to check."""

    def clean(self):
        return {
            "posts": [{"id": "post-finance-min", "kind": "government", "holder_id": "prs-1"},
                      {"id": "post-police-chief", "kind": "institution", "holder_id": "prs-2"}],
            "persons": [{"id": "prs-1", "post_id": "post-finance-min"},
                        {"id": "prs-2", "post_id": "post-police-chief"}],
            "spies": [{"person_id": "prs-2", "post_id": "post-police-chief"}],
        }

    def test_a_clean_layer_passes(self):
        self.assertEqual(violations(self.clean()), [])

    def test_a_person_without_a_post_fails(self):
        named = self.clean()
        named["persons"].append({"id": "prs-3", "post_id": None})
        self.assertIn("A:person-without-a-post:prs-3", violations(named))

    def test_a_post_with_no_holder_fails(self):
        named = self.clean()
        named["posts"].append({"id": "post-army-chief", "kind": "institution", "holder_id": None})
        self.assertIn("B:post-with-no-holder:post-army-chief", violations(named))

    def test_a_spy_without_a_post_fails(self):
        named = self.clean()
        named["persons"].append({"id": "prs-4", "post_id": None})
        named["spies"].append({"person_id": "prs-4", "post_id": None})
        self.assertIn("C:spy-has-no-post:prs-4", violations(named))

    def test_a_spy_whose_access_is_not_their_post_fails(self):
        named = self.clean()
        named["spies"].append({"person_id": "prs-1", "post_id": "post-police-chief"})
        self.assertIn("C:spy-access-is-not-from-the-post:prs-1", violations(named))
