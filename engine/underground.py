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


def symbol(seed, term, salt=""):
    """The term's drawn symbol as SVG path data: marks chosen by the same hash as the word.

    The marks are drawn without replacement, so a symbol is a combination of different
    marks rather than the same one repeated. `salt` is what a collision is resolved with:
    the empty salt is the plain draw, and "retry:k" is the k-th re-draw.
    """
    prefix = (salt + "|") if salt else ""
    pool = list(MARKS)
    parts = []
    for i in range(MIN_MARKS_PER_SYMBOL):
        pick = int(lang.draw(seed, term, prefix + "mark_%d" % i) * len(pool))
        parts.append(pool.pop(pick))
    return "".join(parts)


def assign_symbols(seed, terms):
    """Give every term a distinct symbol, in a canonical order, with a salt for collisions.

    The order is fixed: term id ascending, so it does not depend on how the terms were
    collected. The first term in that order keeps the symbol the seed gives it; a term
    whose symbol repeats one already taken is re-drawn with `salt = "retry:k"`, k = 1, 2,
    ..., until its symbol is distinct, and the salt used is recorded on the term.

    The guarantee, in full: distinctness holds for every group, because a term is never
    accepted while its symbol is already taken. Stability holds for each term unless it
    collides with a term that comes before it in the canonical order, since only such a
    collision can make it re-draw. Appending a term that sorts last therefore never moves
    a symbol that was already assigned.
    """
    used = {}
    for term in sorted(terms, key=lambda t: t["id"]):
        salt = ""
        attempt = 0
        drawn = symbol(seed, term["id"], salt)
        while drawn in used:
            attempt += 1
            salt = "retry:%d" % attempt
            drawn = symbol(seed, term["id"], salt)
        used[drawn] = term["id"]
        term["symbol"] = drawn
        term["symbol_salt"] = salt
    return terms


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
            })
    return assign_symbols(seed, terms)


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


def answer_key(declaration, codes):
    """The server's stored answers, keyed by term id: what a term resolves to once deciphered.

    The words are the declaration's `terms_by_depth`, one per display depth. They never leave
    the server: a payload carries a term's state, its meaning (None until the game deciphers
    it) and its drawn symbol, and never a word from this key. Nothing calls `decipher` at the
    start of a game, so every term stays `missing`.
    """
    words = declaration.get("terms_by_depth") or {}
    return {term_id(code, -int(depth)): word
            for code in codes for depth, word in words.items()}


def decipher(terms, key):
    """Resolve the terms the key holds, and only those: the one way a term stops being missing."""
    out = []
    for term in terms:
        if term["id"] in key:
            term = dict(term, state=STATE_KNOWN, meaning=key[term["id"]])
        out.append(term)
    return out
