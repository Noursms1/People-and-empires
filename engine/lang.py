"""A deterministic language, drawn from the world seed.

The underground layer has terms nobody has deciphered. A term still has a form in the
language it is written in, and that form is not invented per view: it is a pure function
of (world seed, term id), so the same seed and the same term give the same word in every
process, and a different seed gives a different word.

The syllables and the rules are fixed here, not sampled at run time: no `random`, no
`hash()` (which Python salts per process), only SHA-256 over a canonical encoding. The
words this produces are stored in the world record, so a view reads them and never
generates one itself.

Nothing here is a translation. A word is the term's form, not its meaning: the meaning
stays `None` until somebody deciphers it.
"""
import hashlib
import json

# Fixed inventory: a consonant-vowel syllable set, the same on every machine.
SYLLABLES = ("ka", "ro", "mi", "tal", "ven", "su", "dor", "ni", "ash", "ul", "mer", "ith")
MIN_SYLLABLES = 2
MAX_SYLLABLES = 3


def draw(seed, term, salt):
    """A number in [0, 1) from SHA-256 over a canonical encoding of the three parts."""
    blob = json.dumps([seed, term, salt], ensure_ascii=False, sort_keys=True)
    return int(hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16], 16) / 2 ** 64


def word(seed, term):
    """The term's word: same seed and same term, same word, in any process."""
    span = MAX_SYLLABLES - MIN_SYLLABLES + 1
    count = MIN_SYLLABLES + int(draw(seed, term, "syllable_count") * span)
    parts = []
    for i in range(count):
        parts.append(SYLLABLES[int(draw(seed, term, "syllable_%d" % i) * len(SYLLABLES))])
    return "".join(parts)
