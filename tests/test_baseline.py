from eval.baseline import heuristic_predict, phrase_hits


def test_obvious_phish_flagged():
    assert heuristic_predict("URGENT: verify your account at http://192.168.0.5/login") == 1


def test_plain_note_not_flagged():
    assert heuristic_predict("Meeting moved to 3pm, see you there.") == 0


def test_phrase_hits():
    assert set(phrase_hits("Dear customer, click here")) == {"dear customer", "click here"}
