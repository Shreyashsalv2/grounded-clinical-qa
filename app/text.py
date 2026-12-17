"""Small text helpers shared by retrieval, answering and the grounding check."""
import re

STOPWORDS = frozenset("""
a an and are as at be been by can could did do does for from had has have how i in is it its
me my of on or s she he his her they their the this that to was were what when where which who
whom why will with you your patient patients note notes tell about please give list show any
discharge discharged summary record
""".split())

_TOKEN = re.compile(r"[a-z0-9]+(?:[.-][a-z0-9]+)*")
NOTE_ID = re.compile(r"\bSYN-?(\d{3})\b", re.IGNORECASE)


def stem(tok: str) -> str:
    """Very light stemming so 'medications' matches 'medication'."""
    for suffix in ("ations", "ation", "ings", "ing", "ies", "es", "s"):
        if len(tok) > len(suffix) + 3 and tok.endswith(suffix):
            return tok[: -len(suffix)]
    return tok


def tokens(text: str) -> list[str]:
    """All lowercase tokens, stemmed."""
    return [stem(t) for t in _TOKEN.findall(text.lower())]


def content_tokens(text: str) -> list[str]:
    """Tokens without stopwords or note IDs."""
    return [t for t in tokens(text) if t not in STOPWORDS and not re.fullmatch(r"syn-?\d{3}", t)]


def note_ids(text: str) -> list[str]:
    return [f"SYN-{m}" for m in NOTE_ID.findall(text)]


def sentences(text: str) -> list[str]:
    """Split a section body into sentences; bullet lines count as one sentence each."""
    out: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("- "):
            out.append(line[2:].strip())
            continue
        out.extend(s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line) if s.strip())
    return out


# Question words that point at a section even when the section text never uses them.
SECTION_HINTS = {
    "Discharge medications": "medication medicine medicines drug drugs antibiotic antibiotics tablet tablets pill pills dose doses inhaler inhalers anticoagulant anticoagulation insulin thinner thinners",
    "Follow-up": "follow-up followup appointment appointments clinic review visit visits check-up",
    "Instructions": "instruction instructions advice avoid warning warnings return precautions",
    "Diagnosis": "diagnosis diagnosed condition admitted admission problem",
    "Hospital course": "course treated treatment happened hospital stay procedure surgery",
}
_HINT_TOKENS = {sec: set(tokens(words)) for sec, words in SECTION_HINTS.items()}


def section_hint_terms(section: str) -> set[str]:
    return _HINT_TOKENS.get(section, set())
