from desksentinel.data import clean_rows, stratified_split


def test_clean_rows_dedupes_and_drops_conflicts():
    texts = ["Hello  World", "hello world", "Win a prize", "win a PRIZE", "", None, "ok"]
    labels = ["Safe Email", "Safe Email", "Phishing Email", "Safe Email", "Safe Email", "Safe Email", "Unknown"]
    rows = clean_rows(texts, labels)
    assert rows == [{"text": "Hello World", "label": 0}]


def test_split_is_seeded_disjoint_and_stratified():
    rows = [{"text": f"t{i}", "label": int(i % 3 == 0)} for i in range(1000)]
    a = stratified_split(rows, seed=42)
    b = stratified_split(rows, seed=42)
    assert a == b
    sets = {k: {r["text"] for r in v} for k, v in a.items()}
    assert not (sets["train"] & sets["test"]) and not (sets["val"] & sets["test"]) and not (sets["train"] & sets["val"])
    assert sum(len(v) for v in sets.values()) == 1000
    pos = sum(r["label"] for r in rows) / len(rows)
    test_pos = sum(r["label"] for r in a["test"]) / len(a["test"])
    assert abs(pos - test_pos) < 0.01


def test_split_is_deterministic_and_seed_dependent():
    rows = [{"text": f"t{i}", "label": int(i % 2 == 0)} for i in range(200)]
    first = stratified_split(rows, seed=42)
    again = stratified_split(rows, seed=42)
    other = stratified_split(rows, seed=7)
    assert [r["text"] for r in first["test"]] == [r["text"] for r in again["test"]]
    assert [r["text"] for r in first["train"]] == [r["text"] for r in again["train"]]
    assert [r["text"] for r in first["test"]] != [r["text"] for r in other["test"]]
    n = len(rows)
    assert abs(len(first["train"]) - round(n * 0.8)) <= 1
    assert abs(len(first["val"]) - round(n * 0.1)) <= 1
    assert abs(len(first["test"]) - round(n * 0.1)) <= 1
