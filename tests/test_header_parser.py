from desksentinel.tools.header_parser import get_body_text, parse_auth_results, parse_headers

SPOOF = (
    "From: Billing <billing@paypal.com>\r\n"
    "Return-Path: <bounce@evil.example>\r\n"
    "Reply-To: support@evil.example\r\n"
    "Authentication-Results: mx.example; spf=fail dkim=none dmarc=fail\r\n"
    "Subject: Action required\r\n\r\n"
    "Click here to verify.\r\n"
)

CLEAN = (
    "From: Alice <alice@example.com>\r\n"
    "Return-Path: <alice@example.com>\r\n"
    "Authentication-Results: mx.example; spf=pass dkim=pass dmarc=pass\r\n"
    "Subject: Lunch\r\n\r\n"
    "Noon works.\r\n"
)


def test_spoofed_headers_flagged():
    r = parse_headers(SPOOF)
    assert r["from_domain"] == "paypal.com"
    assert any(f.startswith("return-path-mismatch") for f in r["flags"])
    assert any(f.startswith("reply-to-detour") for f in r["flags"])
    assert "spf-fail" in r["flags"] and "dmarc-fail" in r["flags"]


def test_clean_headers_have_no_flags():
    assert parse_headers(CLEAN)["flags"] == []


def test_auth_results_parsing():
    assert parse_auth_results("spf=pass dkim=fail dmarc=none") == {"spf": "pass", "dkim": "fail", "dmarc": "none"}


def test_body_extraction():
    assert get_body_text(CLEAN).strip() == "Noon works."


def test_body_only_input_does_not_crash():
    assert parse_headers("just some text with no headers")["flags"] == []
