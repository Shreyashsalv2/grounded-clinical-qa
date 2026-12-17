from fastapi.testclient import TestClient

from app import answer as answer_mod
from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["notes"] == 20


def test_home_has_banner():
    r = client.get("/")
    assert r.status_code == 200 and "Synthetic data only" in r.text


def test_note_endpoint():
    assert client.get("/api/notes/syn-001").json()["id"] == "SYN-001"
    assert client.get("/api/notes/SYN-999").status_code == 404


def test_answer_has_citation():
    a = client.post("/api/ask", json={"question": "What was the ejection fraction for SYN-001?"}).json()
    assert a["status"] == "answered"
    assert "35 percent" in a["answer"]
    assert a["citations"][0]["note_id"] == "SYN-001"
    assert all(s["support"] >= 0.8 for s in a["sentences"])


def test_unanswerable():
    a = client.post("/api/ask", json={"question": "What is SYN-004's blood type?"}).json()
    assert a["status"] == "not_found" and a["citations"] == []


def test_refusal():
    a = client.post("/api/ask", json={"question": "Should I stop taking my apixaban?"}).json()
    assert a["status"] == "refused"


def test_phi_never_echoed():
    a = client.post("/api/ask", json={"question": "My name is Priya Sharma, MRN 4829173. Follow-up for SYN-009?"}).json()
    assert "Priya" not in str(a) and "4829173" not in str(a)
    assert a["status"] == "answered"


def test_validation():
    assert client.post("/api/ask", json={"question": "a"}).status_code == 422


def test_llm_ungrounded_sentences_are_dropped(monkeypatch):
    """With an LLM on, sentences that are not supported by their cited source are removed."""
    class FakeResp:
        def raise_for_status(self): pass
        def json(self):
            return {"choices": [{"message": {"content":
                "Echocardiogram showed an ejection fraction of 35 percent. [1] "
                "The patient will need a transplant next week. [1]"}}]}
    monkeypatch.setenv("GROQ_API_KEY", "test-key-not-real")
    monkeypatch.setattr(answer_mod.httpx, "post", lambda *a, **k: FakeResp())
    a = client.post("/api/ask", json={"question": "What was the ejection fraction for SYN-001?"}).json()
    assert a["mode"] == "llm"
    assert "transplant" not in a["answer"]
    assert "35 percent" in a["answer"]
