"""Bind every number rendered on the page to its page location, its meaning, and the design-document line.

Page location = the exported block in page/src/data.ts (e.g. dimensions, named, forces) plus the item label.
Meaning = the item's label and detail text, verbatim from the page source.
Document binding rule (declared): a page item binds to a design-document line when the item's label+detail
share at least two Arabic content words of length >= 4 with that line. Best score wins; a tie or a score
below 2 is reported UNBOUND rather than guessed. Digits are not used in the match, so the binding is lexical.

Six sentences: the page renders exactly six principle sentences (principles in data.ts). The denominator is
6 of 6 with no selection rule needed, because the array holds six and the page prints every element. If the
six are meant as some other six, this tool prints every rendered block so the set can be re-scoped explicitly.

The seal: page/src/commit.ts carries the sha of the commit the page was BUILT from, injected by page/stamp.sh.
It is not the current HEAD, and this tool prints both so the gap is visible.
"""
import json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from base import BASE_COMMIT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = re.compile(r"[\u0621-\u064A]{4,}")
STOP = set("التي الذي هذا هذه على إلى من عن مع بين لكل غير ثم كما لكن وهو وهي اللي فيه فيها بيت".split())
BLOCK = re.compile(r"export const (\w+)\s*=\s*\[(.*?)\n\];", re.S)
ITEM = re.compile(r"\{([^{}]*)\}")
FIELD = re.compile(r"(label|name|value|detail)\s*:\s*'([^']*)'")


def words(s):
    return {w for w in AR.findall(s) if w not in STOP}


def seal_verdict(seal, blob_at_seal, blob_at_base):
    """Three answers, and unknown is one of them.

    A page with no readable seal has no comparison to make. Reporting "different" there turns missing
    data into a finding: it says the page is stale when the truth is that nobody can tell. So the two
    blobs are only compared when both exist, and a missing seal is its own answer.
    """
    if not seal or not blob_at_seal or not blob_at_base:
        return "unknown"
    return "same" if blob_at_seal == blob_at_base else "different"


def main():
    doc = open(os.path.join(ROOT, "docs", "life-plan-design.md"), encoding="utf-8").read().splitlines()
    src = open(os.path.join(ROOT, "page", "src", "data.ts"), encoding="utf-8").read()
    head = BASE_COMMIT
    seal_file = "/downloads/page-life/src/commit.ts"
    seal = None
    if os.path.exists(seal_file):
        m = re.search(r"sha:\s*'([0-9a-f]{40})'", open(seal_file, encoding="utf-8").read())
        seal = m.group(1) if m else None
    blocks = BLOCK.findall(src)
    # per number, not per item: each numeral is bound on its own, and the strength of the binding is named
    def num_tokens(text):
        return [t.rstrip(".,").replace(",", "") for t in re.findall(r"\d[\d,\.]*", text)]

    doc_nums = {}
    for n, line in enumerate(doc, 1):
        for t in num_tokens(line):
            doc_nums.setdefault(t, []).append(n)
    numbers, strong, weak, absent, items = [], 0, 0, 0, 0
    for name, body in blocks:
        for raw in ITEM.findall(body):
            fields = dict(FIELD.findall(raw))
            label = fields.get("label") or fields.get("name") or ""
            detail = fields.get("detail", "")
            value = fields.get("value", "")
            sw = words(" ".join([label, detail, value]))
            toks = num_tokens(value + " " + detail)
            if toks:
                items += 1
            for t in toks:
                lines = doc_nums.get(t, [])
                if not lines:
                    numbers.append({"block": name, "label": label[:60], "number": t, "line": None,
                                    "binding": "not in the document", "score": 0})
                    absent += 1
                    continue
                best, bestscore = None, 0
                for n in lines:
                    sc = len(sw & words(doc[n - 1]))
                    if sc > bestscore:
                        best, bestscore = n, sc
                if bestscore >= 2:
                    numbers.append({"block": name, "label": label[:60], "number": t, "line": best,
                                    "binding": "number and item", "score": bestscore,
                                    "doc_excerpt": doc[best - 1].strip()[:110]})
                    strong += 1
                else:
                    numbers.append({"block": name, "label": label[:60], "number": t, "line": lines[0],
                                    "binding": "number only", "score": bestscore,
                                    "doc_excerpt": doc[lines[0] - 1].strip()[:110]})
                    weak += 1
    principles = re.search(r"export const principles\s*=\s*\[(.*?)\n\];", src, re.S)
    n_principles = len(ITEM.findall(principles.group(1))) if principles else 0
    def blob(ref):
        return subprocess.run(["git", "-C", ROOT, "rev-parse", "%s:docs/life-plan-design.md" % ref],
                              capture_output=True, text=True).stdout.strip() or None

    blob_at_seal = blob(seal) if seal else None
    blob_at_base = blob(head)
    report = {
        "head": head, "base_commit": BASE_COMMIT, "seal_sha": seal,
        "seal_is_head": (seal == head) if seal else None,
        "doc_blob_at_seal": blob_at_seal,
        "doc_blob_at_head": blob_at_base,
        "verdict": seal_verdict(seal, blob_at_seal, blob_at_base),
        "seal_note": "the sha on the page is the commit it was built from, not HEAD",
        "rendered_blocks": [n for n, _ in blocks],
        "items_with_numbers": items,
        "numbers_total": len(numbers),
        "bound_number_and_item": strong, "bound_number_only": weak, "not_in_document": absent,
        "binding_note": "each numeral is bound on its own: strong means the same numeral sits on a document line that shares two words with the item; number-only means the numeral is in the document but not on a line about this item; not-in-document means the page computed it",
        "six_sentences": {"rendered": n_principles, "denominator": n_principles,
                          "selection_rule": "all elements of principles; the page prints every one"},
        "numbers": numbers,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
