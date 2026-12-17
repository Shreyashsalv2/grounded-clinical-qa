from app.corpus import load_chunks, note_index
from app.retrieval import index
from app.text import sentences, stem


def test_corpus_loads_all_notes():
    assert len(note_index()) == 20
    sections = {c.section for c in load_chunks()}
    assert {"Diagnosis", "Hospital course", "Discharge medications", "Follow-up", "Instructions"} <= sections


def test_note_id_restricts_results():
    hits = index().search("What medications was SYN-008 discharged on?")
    assert hits and all(h.chunk.note_id == "SYN-008" for h in hits)
    assert hits[0].chunk.section == "Discharge medications"


def test_finds_note_by_condition():
    hits = index().search("Which patient had a pulmonary embolism?")
    assert hits[0].chunk.note_id == "SYN-019"


def test_section_hint_routes_antibiotic_to_medications():
    assert index().search("What antibiotic was SYN-002 given?")[0].chunk.section == "Discharge medications"


def test_sentence_split_keeps_bullets():
    assert sentences("- Drug A 5 mg.\n- Drug B 10 mg.") == ["Drug A 5 mg.", "Drug B 10 mg."]
    assert len(sentences("First one. Second one.")) == 2


def test_stem():
    assert stem("medications") == stem("medication")
