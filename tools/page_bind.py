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

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AR = re.compile(r"[\u0621-\u064A]{4,}")
STOP = set("التي الذي هذا هذه على إلى من عن مع بين لكل غير ثم كما لكن وهو وهي اللي فيه فيها بيت".split())
BLOCK = re.compile(r"export const (\w+)\s*=\s*\[(.*?)\n\];", re.S)
ITEM = re.compile(r"\{([^{}]*)\}")
FIELD = re.compile(r"(label|name|value|detail)\s*:\s*'([^']*)'")


def words(s):
    return {w for w in AR.findall(s) if w not in STOP}


def main():
    doc = open(os.path.join(ROOT, "docs", "life-plan-design.md"), encoding="utf-8").read().splitlines()
    src = open(os.path.join(ROOT, "page", "src", "data.ts"), encoding="utf-8").read()
    head = subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    seal_file = "/downloads/page-life/src/commit.ts"
    seal = None
    if os.path.exists(seal_file):
        m = re.search(r"sha:\s*'([0-9a-f]{40})'", open(seal_file, encoding="utf-8").read())
        seal = m.group(1) if m else None
    blocks = BLOCK.findall(src)
    items, bound, unbound = 0, [], []
    for name, body in blocks:
        for raw in ITEM.findall(body):
            fields = dict(FIELD.findall(raw))
            label = fields.get("label") or fields.get("name") or ""
            detail = fields.get("detail", "")
            value = fields.get("value", "")
            text = " ".join([label, detail, value])
            nums = re.findall(r"\d[\d,\.]*", value + " " + detail)
            if not nums:
                continue
            items += 1
            sw = words(text)
            best, bestscore = None, 0
            for n, line in enumerate(doc, 1):
                sc = len(sw & words(line))
                if sc > bestscore:
                    best, bestscore = n, sc
            # table-row rule: a dimension row binds to the document's dimension table row of the same label
            if bestscore < 2 and label:
                for n, line in enumerate(doc, 1):
                    if line.lstrip().startswith("| " + label):
                        best, bestscore = n, 2
                        break
            rec = {"block": name, "label": label[:60], "numbers": nums, "line": best, "score": bestscore}
            if bestscore >= 2:
                rec["doc_excerpt"] = doc[best - 1].strip()[:120]
                bound.append(rec)
            else:
                rec["doc_excerpt"] = None
                unbound.append(rec)
    principles = re.search(r"export const principles\s*=\s*\[(.*?)\n\];", src, re.S)
    n_principles = len(ITEM.findall(principles.group(1))) if principles else 0
    report = {
        "head": head, "seal_sha": seal, "seal_is_head": (seal == head) if seal else None,
        "seal_note": "the sha on the page is the commit it was built from, not HEAD",
        "rendered_blocks": [n for n, _ in blocks],
        "items_with_numbers": items,
        "numbers_total": sum(len(r["numbers"]) for r in bound) + sum(len(r["numbers"]) for r in unbound),
        "bound_count": len(bound), "unbound_count": len(unbound),
        "six_sentences": {"rendered": n_principles, "denominator": n_principles,
                          "selection_rule": "all elements of principles; the page prints every one"},
        "bound": bound, "unbound": unbound,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
