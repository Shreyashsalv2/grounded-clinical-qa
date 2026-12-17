"""BM25 retrieval over section chunks, written out so every score is explainable."""
from collections import Counter
from dataclasses import dataclass
import math

from .corpus import Chunk, load_chunks
from .text import content_tokens, note_ids, section_hint_terms


@dataclass
class Hit:
    chunk: Chunk
    score: float


class BM25:
    def __init__(self, chunks: tuple[Chunk, ...], k1: float = 1.4, b: float = 0.75):
        self.chunks = chunks
        self.k1, self.b = k1, b
        # The section title and diagnosis are indexed with the body, so "medications" or
        # "heart failure" find the right section even when the body never says them.
        self.docs = [content_tokens(f"{c.section} {c.diagnosis} {c.text}") for c in chunks]
        self.tf = [Counter(d) for d in self.docs]
        self.avgdl = sum(len(d) for d in self.docs) / max(len(self.docs), 1)
        df: Counter = Counter()
        for d in self.docs:
            df.update(set(d))
        n = len(self.docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def score(self, query: list[str], i: int) -> float:
        tf, dl = self.tf[i], len(self.docs[i])
        s = 0.0
        for t in query:
            if t not in tf:
                continue
            f = tf[t]
            s += self.idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / self.avgdl))
        return s

    def search(self, question: str, k: int = 4) -> list[Hit]:
        query = content_tokens(question)
        wanted = set(note_ids(question))
        hits = []
        for i, c in enumerate(self.chunks):
            if wanted and c.note_id not in wanted:
                continue
            s = self.score(query, i)
            hinted = section_hint_terms(c.section) & set(query)
            if hinted:
                s = s * 1.5 + 4.0 * len(hinted)
            if s > 0:
                hits.append(Hit(c, s))
        hits.sort(key=lambda h: h.score, reverse=True)
        return hits[:k]


_INDEX: BM25 | None = None


def index() -> BM25:
    global _INDEX
    if _INDEX is None:
        _INDEX = BM25(load_chunks())
    return _INDEX
