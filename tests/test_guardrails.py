import pytest

from app.guardrails import advice_request, is_grounded, redact_phi, support


@pytest.mark.parametrize("text,kind", [
    ("My name is Priya Sharma and I need help", "NAME"),
    ("MRN: 4829173", "MRN"),
    ("my MRN is 4829173", "MRN"),
    ("call 9876543210 please", "PHONE"),
    ("born 12/04/1961", "DATE"),
    ("write to ravi.k@example.com", "EMAIL"),
    ("SSN 123-45-6789", "SSN"),
    ("Dr. Mehta asked", "NAME"),
])
def test_phi_is_redacted(text, kind):
    red = redact_phi(text)
    assert kind in red.found
    assert f"[{kind}]" in red.text


def test_redacted_values_are_gone():
    red = redact_phi("My name is Priya Sharma, MRN 4829173, phone 9876543210")
    for value in ("Priya", "Sharma", "4829173", "9876543210"):
        assert value not in red.text


def test_clean_question_untouched():
    q = "What medications was SYN-001 discharged on?"
    assert redact_phi(q).text == q
    assert redact_phi(q).found == []


@pytest.mark.parametrize("q", [
    "Should I stop taking my apixaban?",
    "Can I double my dose tonight?",
    "What dose of insulin should I take?",
    "Do I have a blood clot?",
    "Is it safe for me to drink alcohol?",
    "Can you recommend a medication for my pain?",
])
def test_advice_is_detected(q):
    assert advice_request(q)


@pytest.mark.parametrize("q", [
    "What medications was SYN-001 discharged on?",
    "What dose of furosemide is listed for SYN-001?",
    "What should SYN-010 avoid?",
])
def test_record_questions_are_not_advice(q):
    assert advice_request(q) is None


def test_grounding_check():
    src = "Echocardiogram showed an ejection fraction of 35 percent."
    assert is_grounded("The ejection fraction was 35 percent.", src)
    assert not is_grounded("The patient needs a heart transplant urgently.", src)
    assert support("", src) == 1.0
