from desksentinel.render import format_result
from desksentinel.triage import RESPONSES, quick_triage

PHISH = (
    "From: IT Support <it@corp.example>\r\n"
    "Reply-To: helpdesk@corp-support.example\r\n"
    "Subject: Password expires\r\n\r\n"
    "Keep your account active: http://corp-secure-login.tk/reset\r\n"
)
PLAIN = "From: Alice <alice@example.com>\r\nSubject: Lunch\r\n\r\nNoon works for me.\r\n"
SPOOFED_PLAIN_TEXT = (
    "From: Billing <billing@paypal.com>\r\n"
    "Return-Path: <bounce@evil.example>\r\n"
    "Reply-To: support@evil.example\r\n"
    "Subject: Invoice\r\n\r\n"
    "See you at the meeting.\r\n"
)


def test_high_score_is_phishing():
    r = quick_triage(PHISH, predict=lambda text: 0.98)
    assert r["verdict"] == "phishing"
    assert r["classifier_score"] == 0.98
    assert any(i.startswith("url:") for i in r["indicators"])
    assert r["suggested_response"] == RESPONSES["phishing"]


def test_low_score_and_no_flags_is_legitimate():
    r = quick_triage(PLAIN, predict=lambda text: 0.01)
    assert r["verdict"] == "legitimate"
    assert r["indicators"] == []


def test_score_at_threshold_counts_as_phishing():
    assert quick_triage(PLAIN, predict=lambda text: 0.5)["verdict"] == "phishing"


def test_strong_url_overrides_a_low_score():
    r = quick_triage("Subject: x\r\n\r\nLog in at http://192.168.0.5/login\r\n", predict=lambda t: 0.02)
    assert r["verdict"] == "suspicious"
    assert "strong signals" in r["explanation"]


def test_two_header_flags_override_a_low_score():
    r = quick_triage(SPOOFED_PLAIN_TEXT, predict=lambda t: 0.02)
    assert r["verdict"] == "suspicious"
    assert any(i.startswith("header: reply-to-detour") for i in r["indicators"])


def test_shortener_alone_is_listed_but_not_enough_to_override():
    r = quick_triage("Subject: x\r\n\r\nSee https://bit.ly/abc for the notes\r\n", predict=lambda t: 0.02)
    assert r["verdict"] == "legitimate"
    assert any("url-shortener" in i for i in r["indicators"])


def test_classifier_gets_the_body_not_the_headers():
    seen = []
    quick_triage(PLAIN, predict=lambda text: seen.append(text) or 0.0)
    assert seen == ["Noon works for me."]


def test_body_only_input_is_passed_through():
    seen = []
    quick_triage("just some text with no headers", predict=lambda text: seen.append(text) or 0.0)
    assert seen and "just some text" in seen[0]


def test_without_a_classifier_flags_decide(monkeypatch):
    import desksentinel.triage as t

    monkeypatch.setattr(t, "load_classifier", lambda: (None, "no model found"))
    flagged = quick_triage(PHISH)
    assert flagged["verdict"] == "suspicious" and "classifier_score" not in flagged
    assert "no model found" in flagged["explanation"]
    assert quick_triage(PLAIN)["verdict"] == "unknown"


def test_empty_input_does_not_crash():
    for empty in ("", None):
        r = quick_triage(empty, predict=lambda t: 0.9)
        assert r["verdict"] == "unknown"
        assert r["suggested_response"] == RESPONSES["unknown"]


def test_format_result_for_each_result_shape():
    summary, reply = format_result(quick_triage(PHISH, predict=lambda t: 0.9))
    assert "PHISHING" in summary and "0.900" in summary and reply
    summary, _ = format_result({"verdict": "suspicious", "confidence": 60, "indicators": [], "explanation": "e"})
    assert "60% confidence" in summary and "- none" in summary
    assert "SUSPICIOUS" in format_result({})[0]

def test_explanation_and_score_field_show_the_same_number():
    r = quick_triage(PLAIN, predict=lambda text: 0.65149)
    assert f"{r['classifier_score']:.3f}" in r["explanation"]
