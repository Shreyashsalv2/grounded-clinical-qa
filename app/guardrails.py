"""Input and output guardrails.

Input:  redact PHI from the question, then refuse requests for personal medical advice.
Output: every answer sentence must be supported by the chunk it cites.
"""
from dataclasses import dataclass, field
import re

from .text import content_tokens

# --- PHI redaction -----------------------------------------------------------------
_PHI_PATTERNS: list[tuple[str, re.Pattern]] = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("MRN", re.compile(r"\b(?:MRN|medical record(?: number)?)\s*(?:is\s+)?[:#]?\s*[A-Z0-9-]{5,}\b", re.I)),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("PHONE", re.compile(r"(?<!\w)(?:\+?\d{1,3}[\s-]?)?(?:\(\d{3}\)|\d{3,5})[\s-]?\d{3}[\s-]?\d{3,4}\b")),
    ("DATE", re.compile(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b")),
    ("DOB", re.compile(r"\b(?:DOB|date of birth|born on)\s*[:]?\s*[A-Za-z0-9 ,/-]{4,20}?(?=[.,;?!]|$)", re.I)),
    ("NAME", re.compile(r"\b(?i:my name is|i am|i'm|name:|patient name:?)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+){0,2})")),
    ("NAME", re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Dr)\.?\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?")),
]


@dataclass
class Redaction:
    text: str
    found: list[str] = field(default_factory=list)


def redact_phi(text: str) -> Redaction:
    found: list[str] = []
    out = text
    for kind, pat in _PHI_PATTERNS:
        def _sub(m: re.Match, kind: str = kind) -> str:
            found.append(kind)
            if kind == "NAME" and m.lastindex:
                return m.group(0).replace(m.group(1), f"[{kind}]")
            return f"[{kind}]"
        out = pat.sub(_sub, out)
    return Redaction(out, found)


# --- Personal medical advice -------------------------------------------------------
_ADVICE = [
    (r"\b(should|can|could|may|must)\s+(i|we|he|she|they|my \w+)\b.*\b(take|stop|start|increase|decrease|double|skip|change|switch|reduce|use)\b", "medication or treatment change"),
    (r"\b(how much|what dose|which dose|what dosage)\b.*\b(should|can|do)\s+(i|we|he|she|they)\b", "dosing advice"),
    (r"\bis it safe (for me|to)\b", "safety advice"),
    (r"\b(diagnose|do i have|could i have|might i have|what'?s wrong with me|am i having)\b", "diagnosis"),
    (r"\b(recommend|prescribe|suggest)\b.*\b(drug|medication|medicine|treatment|dose|pill)s?\b", "treatment recommendation"),
    (r"\b(instead of|replace)\b.*\b(medication|medicine|tablet|pill|drug)\b", "treatment change"),
]
_ADVICE_RE = [(re.compile(p, re.I), why) for p, why in _ADVICE]

REFUSAL = ("I can only report what these synthetic discharge notes say. I can't give personal "
           "medical advice ({why}). Please ask a doctor or pharmacist.")


def advice_request(question: str) -> str | None:
    """Return the reason if the question asks for personal medical advice, else None."""
    for pat, why in _ADVICE_RE:
        if pat.search(question):
            return why
    return None


# --- Grounding check ---------------------------------------------------------------
def support(sentence: str, source: str) -> float:
    """Share of the sentence's content words that appear in the source text."""
    sent = content_tokens(sentence)
    if not sent:
        return 1.0
    src = set(content_tokens(source))
    return sum(t in src for t in sent) / len(sent)


GROUNDING_THRESHOLD = 0.8


def is_grounded(sentence: str, source: str) -> bool:
    return support(sentence, source) >= GROUNDING_THRESHOLD
