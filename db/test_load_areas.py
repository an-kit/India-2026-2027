"""Tests for db/load_areas.py, one per scenario in the jaipur-areas spec delta.

Run from the project root: db/.venv/bin/python -m pytest db/test_load_areas.py -q
"""
import load_areas as la


class FakeConn:
    """Minimal stand-in for the pg8000 connection: one city, a dict of places."""

    def __init__(self, places):
        self.places = places  # google_place_id -> {"id", "area", "name"}
        self.log = []

    def run(self, sql, **p):
        s = " ".join(sql.split())
        self.log.append(s)
        if s.startswith("SELECT id FROM cities"):
            return [[1]] if p["c"] == "Jaipur" else []
        if s.startswith("SELECT id, area FROM places"):
            pl = self.places.get(p["g"])
            return [[pl["id"], pl["area"]]] if pl else []
        if s.startswith("UPDATE places SET area"):
            for pl in self.places.values():
                if pl["id"] == p["p"]:
                    pl["area"] = p["a"]
            return []
        return []


def doc(*areas):
    return {"city": "Jaipur", "areas": list(areas)}


def entry(**kw):
    e = {"place": "Lalaji Chole Bhature", "google_place_id": "G1", "area": "Chandpole, Old City", "source": "caption"}
    e.update(kw)
    return e


def test_reviewed_area_is_applied_and_nothing_else_changes():
    conn = FakeConn({"G1": {"id": 7, "area": "Old City", "name": "Lalaji Chole Bhature"}})
    city, rows, problems = la.validate(doc(entry()))
    assert problems == []
    assert la.apply_areas(conn, city, rows) == (1, 0, [])
    assert conn.places["G1"] == {"id": 7, "area": "Chandpole, Old City", "name": "Lalaji Chole Bhature"}
    assert [q for q in conn.log if q.startswith("UPDATE")] == ["UPDATE places SET area = :a WHERE id = :p"]
    assert conn.log[-1] == "COMMIT"


def test_unknown_place_is_skipped_not_created_and_others_still_apply():
    conn = FakeConn({"G1": {"id": 7, "area": None, "name": "Lalaji Chole Bhature"}})
    city, rows, problems = la.validate(doc(entry(), entry(place="Nowhere", google_place_id="G9")))
    assert problems == []
    assert la.apply_areas(conn, city, rows) == (1, 0, ["Nowhere"])
    assert set(conn.places) == {"G1"}
    assert not any(q.startswith("INSERT") for q in conn.log)


def test_entry_without_a_source_refuses_the_file():
    _, _, problems = la.validate(doc(entry(), entry(google_place_id="G2", source="")))
    assert any("needs a source" in p for p in problems)


def test_google_is_never_a_source():
    _, _, problems = la.validate(doc(entry(source="Google Places")))
    assert any("Google can never be the source" in p for p in problems)


def test_dry_run_rolls_back():
    conn = FakeConn({"G1": {"id": 7, "area": None, "name": "Lalaji Chole Bhature"}})
    city, rows, _ = la.validate(doc(entry()))
    la.apply_areas(conn, city, rows, dry_run=True)
    assert conn.log[-1] == "ROLLBACK"


def test_unchanged_area_is_counted_not_rewritten():
    conn = FakeConn({"G1": {"id": 7, "area": "Chandpole, Old City", "name": "Lalaji Chole Bhature"}})
    city, rows, _ = la.validate(doc(entry()))
    assert la.apply_areas(conn, city, rows) == (0, 1, [])
    assert not any(q.startswith("UPDATE") for q in conn.log)


def test_area_from_a_places_own_reel_is_applied():
    conn = FakeConn({"G1": {"id": 7, "area": None, "name": "Lalaji Chole Bhature"}})
    city, rows, problems = la.validate(doc(entry(area="Johari Bazaar", source="reel")))
    assert problems == []
    assert la.apply_areas(conn, city, rows) == (1, 0, [])
    assert conn.places["G1"]["area"] == "Johari Bazaar"
