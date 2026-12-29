"""The underground layer's terms, their drawn symbols, and its dictionary.

Nothing here is a name. The dictionary starts empty: every term is `missing`, every
meaning is `None`, and no term carries a label in any written language. What a term does
carry is a word in the underground language (engine/lang.py) and a symbol drawn as SVG
path data, so a view can show the term without inventing a translation for it.

A term is one depth level of one subsurface entity. The level is a display level, the
same one the layer draws, not a measurement.

Coverage has the same shape as satisfaction coverage: the known share of the terms, out
of all of them, with the denominator carried beside the percentage. It starts at 0.0.
"""
from . import lang

STATE_KNOWN = "known"
STATE_ASSUMED = "assumed"
STATE_MISSING = "missing"
STATES = (STATE_KNOWN, STATE_ASSUMED, STATE_MISSING)

DEPTH_LEVELS = 3          # display levels, the same number the layer draws
SYMBOL_BOX = 12           # the drawn symbol's box, in the view's own units
MIN_MARKS_PER_SYMBOL = 3

# Drawn marks inside the symbol box. Path data only: no glyph, no letter, no text.
MARKS = (
    "M2 6h8",              # bar
    "M6 2v8",              # post
    "M2 2l8 8",            # slash
    "M8 2l-6 8",           # backslash
    "M6 1l5 5-5 5-5-5z",   # diamond
    "M2 10l4-8 4 8z",      # triangle
    "M2 3h4v4h-4z",        # square
    "M2 8a4 4 0 0 1 8 0",  # arc
    "M2 2h4v4",            # corner
    "M6 1v4h4",            # corner, turned
    "M2 6h3m2 0h3",        # broken bar
    "M3 3l6 6m0-6l-6 6",   # cross
)


def symbol(seed, term):
    """The term's drawn symbol as SVG path data: marks chosen by the same hash as the word.

    The marks are drawn without replacement, so a symbol is a combination of different
    marks rather than the same one repeated.
    """
    pool = list(MARKS)
    parts = []
    for i in range(MIN_MARKS_PER_SYMBOL):
        pick = int(lang.draw(seed, term, "mark_%d" % i) * len(pool))
        parts.append(pool.pop(pick))
    return "".join(parts)


def term_id(code, level):
    return "%s:depth:%d" % (code, level)


def build(seed, subsurface_codes, depth_levels=DEPTH_LEVELS):
    """One term per depth level of every subsurface entity. All of them undeciphered."""
    terms = []
    for code in subsurface_codes:
        for level in range(1, depth_levels + 1):
            tid = term_id(code, level)
            terms.append({
                "id": tid,
                "entity": code,
                "level": level,
                "depth": -level,
                "state": STATE_MISSING,
                "meaning": None,
                "word": lang.word(seed, tid),
                "symbol": symbol(seed, tid),
            })
    return terms


def coverage(terms):
    """The dictionary's coverage: the known share of the terms, with its denominator."""
    n = len(terms)
    if not n:
        return {"known": 0.0, "assumed": 0.0, "missing": 0.0, "terms": 0,
                "deciphered": 0, "denominator": "no terms"}
    known = sum(1 for t in terms if t.get("state") == STATE_KNOWN)
    assumed = sum(1 for t in terms if t.get("state") == STATE_ASSUMED)
    return {
        "known": round(100.0 * known / n, 1),
        "assumed": round(100.0 * assumed / n, 1),
        "missing": round(100.0 * (n - known - assumed) / n, 1),
        "terms": n,
        "deciphered": known + assumed,
        "denominator": "%d terms" % n,
        "rule": "known share of the terms, the same shape as satisfaction coverage",
    }


def dictionary(terms):
    """The dictionary as one object: its terms, its coverage, and what it is not."""
    return {
        "state": "empty" if not any(t.get("state") != STATE_MISSING for t in terms) else "partly deciphered",
        "rule": "every term is known, assumed or missing; nothing is named before it is deciphered",
        "coverage": coverage(terms),
        "terms": terms,
    }
