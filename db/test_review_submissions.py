"""Tests for db/review_submissions.py (no AWS calls).

Run from the project root: python3 -m pytest db/test_review_submissions.py -q
"""
import sys
import types

# load_suggestions imports apply, which imports the database driver; these tests never connect.
sys.modules.setdefault("pg8000", types.ModuleType("pg8000"))
sys.modules.setdefault("pg8000.native", types.ModuleType("pg8000.native"))

import load_suggestions  # noqa: E402
import review_submissions as rs  # noqa: E402

ITEMS = [
    {"sub": "h1", "id": "0001-aa", "name": "Laxmi Mishthan Bhandar", "city": "Jaipur", "kind": "food", "area": "Johari Bazaar",
     "reason": "Best ghewar in town", "link": "https://www.instagram.com/reel/abc/", "first_name": "Hiral", "status": "pending"},
    {"sub": "a1", "id": "0002-bb", "name": "Some Cafe", "city": "Mumbai", "kind": "", "area": "", "reason": "Nice coffee",
     "link": "https://maps.app.goo.gl/x", "first_name": "Ashish", "status": "pending"},
    {"sub": "a1", "id": "0003-cc", "name": "Old one", "city": "Delhi", "kind": "food", "area": "", "reason": "x",
     "link": "https://example.com", "first_name": "Ashish", "status": "added"},
]


def test_list_shows_only_pending_oldest_first():
    assert [i["id"] for i in rs.pending(ITEMS)] == ["0001-aa", "0002-bb"]


def test_draft_carries_the_friend_and_their_words():
    doc, rejected = rs.make_draft(ITEMS, ["0001-aa"], ["0002-bb"])
    (s,) = doc["suggestions"]
    assert s["suggested_by"] == "Hiral" and s["reason"] == "Best ghewar in town" and s["sources"] == ["https://www.instagram.com/reel/abc/"]
    assert s["status"] == "draft" and s["submission"] == {"sub": "h1", "id": "0001-aa"}
    assert [r["id"] for r in rejected] == ["0002-bb"]


def test_missing_kind_defaults_to_food_with_a_note():
    doc, _ = rs.make_draft(ITEMS, ["0002-bb"], [])
    assert doc["suggestions"][0]["type"] == "food" and "match_note" in doc["suggestions"][0]


def test_reviewed_draft_passes_the_suggestions_loader_checks():
    doc, _ = rs.make_draft(ITEMS, ["0001-aa", "0002-bb"], [])
    for s, gid in zip(doc["suggestions"], ("ChIJtest1", "ChIJtest2")):
        s.update(status="matched", google_place_id=gid)
    rows, problems = load_suggestions.validate(doc)
    assert problems == [] and [r["suggested_by"] for r in rows] == ["Hiral", "Ashish"]


def test_only_pending_ids_can_be_drafted():
    for bad in (["0003-cc"], ["nope"]):
        try:
            rs.make_draft(ITEMS, bad, [])
        except SystemExit:
            pass
        else:
            raise AssertionError(f"{bad} must be refused")


def test_outcomes_after_matching():
    doc = {"suggestions": [{"status": "matched", "submission": {"sub": "h1", "id": "0001-aa"}},
                           {"status": "unmatched", "submission": {"sub": "a1", "id": "0002-bb"}},
                           {"status": "matched"}]}
    assert rs.outcomes(doc) == [("h1", "0001-aa", "added"), ("a1", "0002-bb", "not_added")]


def test_loader_defaults_suggested_by_to_claude():
    doc = {"suggestions": [{"status": "matched", "google_place_id": "ChIJx", "name": "X", "type": "food", "city": "Delhi",
                            "country": "IN", "reason": "r", "sources": ["https://example.com"]}]}
    rows, problems = load_suggestions.validate(doc)
    assert problems == [] and rows[0]["suggested_by"] == "claude"
