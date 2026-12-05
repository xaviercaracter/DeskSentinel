"""KB search tests that never load a real embedding model or hit the network."""
from __future__ import annotations

from pathlib import Path

from desksentinel.tools.kb_search import KBSearch


class FakeModel:
    """Tiny stand-in so tests don't download all-MiniLM-L6-v2."""

    def encode(self, texts, convert_to_numpy=True):
        vecs = [[float(len(t or "")), 1.0, 0.0] for t in texts]

        class _Arr(list):
            def tolist(self):
                return list(self)

        return _Arr(vecs)


def _write_kb(tmp_path: Path, text: str) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "notes.md").write_text(text, encoding="utf-8")
    return tmp_path


LONG = (
    "Urgent or threatening language is a common phishing tell, along with "
    "a Reply-To address that doesn't match the claimed sender."
)


def test_empty_and_short_queries_do_not_crash(tmp_path):
    kb = KBSearch(kb_dir=_write_kb(tmp_path, LONG), model=FakeModel())
    for q in ("", "  ", "a"):
        hits = kb.search(q)
        assert isinstance(hits, list)
        assert len(hits) >= 1
        assert "text" in hits[0] and "score" in hits[0]


def test_missing_or_empty_kb_returns_no_hits(tmp_path):
    missing = KBSearch(kb_dir=tmp_path / "does-not-exist", model=FakeModel())
    assert missing.chunks == []
    assert missing.search("phishing") == []

    empty = KBSearch(kb_dir=_write_kb(tmp_path / "empty", "too short"), model=FakeModel())
    assert empty.chunks == []
    assert empty.search("") == []
    assert empty.search("common phishing indicators") == []
