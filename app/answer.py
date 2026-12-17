"""The question-answering pipeline.

redact PHI -> refuse personal medical advice -> retrieve -> answer only from retrieved
text -> check every sentence against its citation -> otherwise say "not in the notes".
"""
from dataclasses import asdict, dataclass, field
import json
import os
import re

import httpx

from .guardrails import REFUSAL, advice_request, is_grounded, redact_phi, support
from .retrieval import Hit, index
from .text import content_tokens, section_hint_terms, sentences

NOT_FOUND = "That isn't in the notes. I only answer from the synthetic discharge notes."

# Words that describe the question rather than its subject; they are not required to match.
QUERY_FILLER = frozenset(content_tokens(
    "given receive received prescribed plan planned happen happened get got used need needs "
    "told advised mention mentioned say said kind which name current currently start started "
    "go home after during their was were long call use uses using does take takes taking on "
    "should would many much big large size level value amount number often born email mail text phone contact reach me"
))
MIN_COVERAGE = 0.6


@dataclass
class Sentence:
    text: str
    ref: str
    support: float


@dataclass
class Answer:
    status: str  # answered | not_found | refused
    answer: str
    mode: str = "extractive"
    sentences: list[Sentence] = field(default_factory=list)
    citations: list[dict] = field(default_factory=list)
    redactions: list[str] = field(default_factory=list)
    redacted_question: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _coverage(query_terms: list[str], hit: Hit) -> float:
    if not query_terms:
        return 0.0
    have = set(content_tokens(f"{hit.chunk.section} {hit.chunk.text}")) | section_hint_terms(hit.chunk.section)
    if hit.chunk.section.lower() == "diagnosis":
        have |= set(content_tokens(hit.chunk.diagnosis))
    return sum(t in have for t in query_terms) / len(query_terms)


QUANTITY_Q = re.compile(
    r"\bhow (many|much|big|large|long|high|low)\b|\b(size|level|value|rate|count|fraction|"
    r"glucose|haemoglobin|hemoglobin|saturation|pressure|weight|temperature)\b", re.I)


def _extractive(question: str, hits: list[Hit]) -> list[Sentence]:
    """Pick the sentences that best match the question from the top note's best sections.

    If the best-matching section only matched through its title (e.g. 'medications'),
    the whole section is the answer.
    """
    q = set(content_tokens(question)) - QUERY_FILLER
    wants_number = bool(QUANTITY_Q.search(question))
    top_note = hits[0].chunk.note_id
    scored = []
    for rank, hit in enumerate(h for h in hits if h.chunk.note_id == top_note):
        for s in sentences(hit.chunk.text):
            overlap = len(q & set(content_tokens(s)))
            score = overlap + (1.5 if wants_number and re.search(r"\d", s) and overlap else 0) - 0.1 * rank
            scored.append((score, overlap, s, hit))
    best = max((x[0] for x in scored), default=0)
    if best <= 0:
        hit = hits[0]
        return [Sentence(s, hit.chunk.ref, round(support(s, hit.chunk.text), 2)) for s in sentences(hit.chunk.text)[:4]]
    if not wants_number and hits[0].chunk.section.lower() == "discharge medications":
        hit = hits[0]  # a medication question wants the full list
        return [Sentence(s, hit.chunk.ref, round(support(s, hit.chunk.text), 2)) for s in sentences(hit.chunk.text)[:4]]
    keep = [x for x in scored if x[1] > 0 and x[0] >= best - 0.5]
    keep.sort(key=lambda x: x[0], reverse=True)
    return [Sentence(s, h.chunk.ref, round(support(s, h.chunk.text), 2)) for _, _, s, h in keep[:3]]


def _llm(question: str, hits: list[Hit]) -> list[Sentence] | None:
    """Optional: let an LLM phrase the answer, then keep only grounded sentences."""
    key = os.environ.get("GROQ_API_KEY")
    if not key:
        return None
    context = "\n\n".join(f"[{i + 1}] {h.chunk.ref}\n{h.chunk.text}" for i, h in enumerate(hits))
    prompt = (
        "Answer the question using ONLY the numbered sources. After every sentence write the "
        "source number in brackets, like [1]. If the sources do not contain the answer, reply "
        "exactly NOT_FOUND. Never give medical advice.\n\n"
        f"Sources:\n{context}\n\nQuestion: {question}"
    )
    try:
        r = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}"},
            json={"model": os.environ.get("GROQ_MODEL", "llama-3.1-8b-instant"), "temperature": 0,
                  "messages": [{"role": "user", "content": prompt}]},
            timeout=20,
        )
        r.raise_for_status()
        text = r.json()["choices"][0]["message"]["content"].strip()
    except (httpx.HTTPError, KeyError, IndexError, json.JSONDecodeError):
        return None
    if "NOT_FOUND" in text:
        return []
    kept: list[Sentence] = []
    for part in re.split(r"(?<=\])\s+", text):
        m = re.search(r"\[(\d+)\]", part)
        if not m or not (1 <= int(m.group(1)) <= len(hits)):
            continue
        hit = hits[int(m.group(1)) - 1]
        sent = re.sub(r"\s*\[\d+\]", "", part).strip()
        if sent and is_grounded(sent, hit.chunk.text):
            kept.append(Sentence(sent, hit.chunk.ref, round(support(sent, hit.chunk.text), 2)))
    return kept


def ask(question: str) -> Answer:
    red = redact_phi(question.strip())
    base = dict(redactions=red.found, redacted_question=red.text)

    why = advice_request(red.text)
    if why:
        return Answer("refused", REFUSAL.format(why=why), **base)

    query = re.sub(r"\[[A-Z]+\]", " ", red.text)  # placeholders are not search terms
    hits = index().search(query, k=4)
    query_terms = [t for t in content_tokens(query) if t not in QUERY_FILLER]
    if not hits or _coverage(query_terms, hits[0]) < MIN_COVERAGE:
        return Answer("not_found", NOT_FOUND, **base)

    mode = "extractive"
    sents = _llm(query, hits)
    if sents:
        mode = "llm"
    else:
        sents = _extractive(query, hits)
    sents = [s for s in sents if s.support >= 0.8]
    if not sents:
        return Answer("not_found", NOT_FOUND, **base)

    refs = {s.ref for s in sents}
    cites = [{"ref": h.chunk.ref, "note_id": h.chunk.note_id, "section": h.chunk.section, "text": h.chunk.text}
             for h in hits if h.chunk.ref in refs]
    return Answer("answered", " ".join(s.text for s in sents), mode, sents, cites, **base)
