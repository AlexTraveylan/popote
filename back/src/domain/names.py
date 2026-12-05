import re
import unicodedata

_NON_WORD = re.compile(r"[^a-z0-9]+")
_STOP_WORDS = frozenset({"de", "d", "du", "des", "la", "le", "les", "l", "a", "au", "aux", "en", "et"})
_PREPOSITIONS = frozenset({"de", "d", "du", "des", "a", "au", "aux", "en"})
_PROCESSED = frozenset({"frit", "sec", "seche", "sechee", "poudre"})


_LIGATURES = str.maketrans({"œ": "oe", "Œ": "oe", "æ": "ae", "Æ": "ae"})


def _strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.translate(_LIGATURES))
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def _singular(word: str) -> str:
    if len(word) > 3 and word.endswith(("s", "x")):
        return word[:-1]
    return word


def _words(name: str) -> list[str]:
    return _NON_WORD.sub(" ", _strip_accents(name).lower()).split()


def name_tokens(name: str) -> tuple[str, ...]:
    return tuple(_singular(word) for word in _words(name) if word not in _STOP_WORDS)


def normalize_name(name: str) -> str:
    return " ".join(name_tokens(name))


def names_match(wanted: str, candidate: str) -> bool:
    wanted_tokens = name_tokens(wanted)
    candidate_tokens = name_tokens(candidate)
    if not wanted_tokens or not candidate_tokens or wanted_tokens[0] != candidate_tokens[0]:
        return False
    if not set(wanted_tokens) <= set(candidate_tokens):
        return False
    if (set(candidate_tokens) - set(wanted_tokens)) & _PROCESSED:
        return False
    return not (set(_words(candidate)) - set(_words(wanted))) & _PREPOSITIONS
