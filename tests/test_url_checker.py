from desksentinel.tools.url_checker import check_url, check_urls, extract_urls


def test_extract_strips_trailing_punctuation():
    assert extract_urls("go to https://example.com/a. now") == ["https://example.com/a"]


def test_ip_literal_host_flagged():
    r = check_url("http://192.168.1.1/login")
    assert "host-is-ip-literal" in r["flags"]
    assert r["score"] >= 3


def test_shortener_and_bad_tld():
    assert "url-shortener-hides-destination" in check_url("https://bit.ly/abc")["flags"]
    assert "suspicious-tld" in check_url("http://yourcompany-secure-login.tk/reset")["flags"]


def test_homoglyph_flagged():
    r = check_url("https://\u0430pple.com/secure")  # Cyrillic a
    assert any(f.startswith("homoglyph-lookalike") for f in r["flags"])


def test_at_sign_trick():
    assert "credential-redirect-trick(@)" in check_url("http://paypal.com@evil.example/x")["flags"]


def test_clean_url_scores_zero():
    assert check_url("https://www.example.com/help")["score"] == 0


def test_results_sorted_worst_first():
    out = check_urls("https://www.example.com and http://10.0.0.1/x")
    assert out[0]["host"] == "10.0.0.1"
