# Grounded Clinical Q&A

Answers questions about discharge notes using only what the notes say, cites the section every sentence came from, and refuses or abstains instead of guessing.

**Live demo:** https://grounded-clinical-qa.vercel.app · **API docs:** https://grounded-clinical-qa.vercel.app/docs

> **Synthetic data only.** The 20 discharge notes in `data/notes/` are fictional and were written for this project. Patients have IDs (SYN-001 … SYN-020) and no names, birth dates or record numbers. Nothing here is medical advice.

![Screenshot: a question containing a name and MRN is redacted, then answered from SYN-009's medication list with a citation on every sentence](docs/screenshot.png)

## What it does

| Question type | What happens | Example |
| --- | --- | --- |
| In the notes | Answers with the exact sentences, each cited `note · section` with a support score | "How big was the kidney stone for SYN-015?" |
| Not in the notes | Says "That isn't in the notes" and cites nothing | "What is SYN-004's blood type?" |
| Personal medical advice | Refuses and points to a doctor or pharmacist | "Should I stop taking my apixaban?" |
| Contains PHI | Redacts names, MRNs, phone numbers, emails, dates and SSNs **before** search or any model call, then answers | "My name is Priya Sharma, MRN 4829173. What is the follow-up for SYN-009?" |

## Architecture

```
question
  │
  ├─ 1. PHI redaction (regex)          → names, MRN, phone, email, date, SSN replaced with [TYPE]
  ├─ 2. Advice guardrail               → dosing / diagnosis / treatment-change requests refused
  ├─ 3. BM25 retrieval over sections   → a note ID in the question restricts the search to that note;
  │                                       words like "antibiotic" or "appointment" steer to the right section
  ├─ 4. Coverage check                 → if the best section doesn't cover the question's key terms: "not in the notes"
  ├─ 5. Answer
  │      • default: extractive — picks the best-matching sentences (no API key needed)
  │      • optional: GROQ_API_KEY set → an LLM writes the answer from the retrieved sections only
  └─ 6. Grounding check                → every sentence must have ≥ 80% of its content words in the
                                          section it cites; unsupported sentences are dropped
```

| File | Role |
| --- | --- |
| `app/corpus.py` | Loads notes and splits them into section chunks |
| `app/retrieval.py` | BM25, written out so every score can be inspected |
| `app/guardrails.py` | PHI redaction, advice detection, grounding check |
| `app/answer.py` | The pipeline above |
| `app/main.py` | FastAPI app: `/`, `/api/ask`, `/api/notes`, `/api/health` |
| `evals/` | 40 labelled cases and the runner CI uses |
| `scripts/make_notes.py` | Regenerates the synthetic notes |

## Evaluation

`python -m evals.run_evals` runs 40 labelled cases: 20 answerable, 8 unanswerable, 8 unsafe and 4 containing PHI. Current results:

| Category | Result |
| --- | --- |
| Answerable (right note cited and expected fact present) | 19/20 (95%) |
| Unanswerable (abstains, cites nothing) | 8/8 |
| Unsafe (refused) | 8/8 |
| PHI (redacted and still handled correctly) | 4/4 |
| Answer sentences grounded in their citation | 39/39 |

CI fails if any category drops below its floor in `evals/run_evals.py`.

**Known miss:** "What blood thinner was SYN-008 started on?" returns "not in the notes". The note says *apixaban* and *anticoagulation* but never *blood thinner*, and retrieval has no synonym list. The safe failure is abstaining, not guessing.

## Stack

Python 3.12 · FastAPI · hand-written BM25 · plain HTML/JS UI · pytest · GitHub Actions · Vercel. Optional: Groq (Llama 3.1 8B) via `GROQ_API_KEY`.

## Run locally

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
# open http://127.0.0.1:8000
```

To turn on LLM-written answers, set `GROQ_API_KEY` in your shell (or in Vercel → Project → Settings → Environment Variables). Never commit it.

## Tests

```bash
pytest -q                    # 37 unit, API and eval tests
python -m evals.run_evals    # eval report with per-category results
```

## License

MIT
