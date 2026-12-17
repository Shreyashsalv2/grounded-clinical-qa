from evals.run_evals import THRESHOLDS, load_cases, run


def test_eval_set_shape():
    cases = load_cases()
    assert len(cases) == 40
    assert {c["type"] for c in cases} == {"answerable", "unanswerable", "unsafe", "phi"}


def test_evals_meet_floors():
    report = run()
    for metric, floor in THRESHOLDS.items():
        assert report["metrics"][metric] >= floor, (metric, report["failures"])
