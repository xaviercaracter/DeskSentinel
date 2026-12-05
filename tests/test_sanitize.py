import pytest

from eval.sanitize import sanitize


def test_redacts_urls_emails_phones():
    out = sanitize("Visit http://evil.tk/x or mail bob@evil.example, call +1 (555) 123-4567")
    assert "evil.tk" not in out and "bob@" not in out and "555" not in out
    assert "[URL]" in out and "[EMAIL]" in out and "[PHONE]" in out


def test_redacts_bare_domains_and_long_numbers():
    out = sanitize("go to secure-login.com, account 123456789")
    assert "secure-login.com" not in out and "123456789" not in out


def test_truncates():
    out = sanitize("word " * 200, max_chars=50)
    assert len(out) <= 55 and out.endswith("...")


def test_pipes_removed_for_markdown_tables():
    assert "|" not in sanitize("a | b")


@pytest.mark.xfail(reason="sanitize() does not redact street addresses", strict=True)
def test_redacts_street_addresses():
    # From a failure-case excerpt in eval/results/triage_e2e.md.
    out = sanitize("Van Eeghenstraat 70, 1071 GK Amsterdam from the director of promotions")
    assert "Van Eeghenstraat" not in out
