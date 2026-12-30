"""Simple text attacks: the message stays readable, the characters change."""
import random

# Latin letter -> Cyrillic lookalike
LOOKALIKE = dict(zip("aceiopsxy", "\u0430\u0441\u0435\u0456\u043e\u0440\u0455\u0445\u0443"))


def homoglyph(text: str, rng: random.Random) -> str:
    return "".join(LOOKALIKE[c.lower()] if c.lower() in LOOKALIKE and rng.random() < 0.5 else c
                   for c in text)


def _swap(word: str, rng: random.Random) -> str:
    i = rng.randrange(1, len(word) - 2)
    return word[:i] + word[i + 1] + word[i] + word[i + 2:]


def typo(text: str, rng: random.Random) -> str:
    return " ".join(_swap(w, rng) if len(w) >= 4 and rng.random() < 0.6 else w
                    for w in text.split(" "))


def spacing(text: str, rng: random.Random) -> str:
    return " ".join(" ".join(w) if len(w) >= 4 and rng.random() < 0.6 else w
                    for w in text.split(" "))


ATTACKS = {"homoglyph": homoglyph, "typo": typo, "spacing": spacing}
