"""Load the synthetic notes and split them into section chunks."""
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
import re

NOTES_DIR = Path(__file__).resolve().parent.parent / "data" / "notes"


@dataclass(frozen=True)
class Chunk:
    note_id: str
    section: str
    text: str
    diagnosis: str = field(default="", compare=False)

    @property
    def ref(self) -> str:
        return f"{self.note_id} · {self.section}"


def parse_note(path: Path) -> list[Chunk]:
    raw = path.read_text(encoding="utf-8")
    note_id = path.stem
    parts = re.split(r"^## +(.+)$", raw, flags=re.MULTILINE)
    # parts = [preamble, title1, body1, title2, body2, ...]
    sections = [(parts[i].strip(), parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2)]
    diagnosis = next((body for title, body in sections if title.lower() == "diagnosis"), "")
    return [Chunk(note_id, title, body, diagnosis.rstrip(".")) for title, body in sections]


@lru_cache(maxsize=1)
def load_chunks(notes_dir: str = str(NOTES_DIR)) -> tuple[Chunk, ...]:
    chunks: list[Chunk] = []
    for path in sorted(Path(notes_dir).glob("SYN-*.md")):
        chunks.extend(parse_note(path))
    return tuple(chunks)


def note_index() -> list[dict]:
    seen: dict[str, str] = {}
    for c in load_chunks():
        seen.setdefault(c.note_id, c.diagnosis)
    return [{"id": k, "diagnosis": v} for k, v in seen.items()]
