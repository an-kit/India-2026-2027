"""Tests for the reel detail fields in db/load_mentions.py (OpenSpec change reel-details).

Run from the project root: python3 -m pytest db/test_load_mentions.py -q (no database calls)
"""
import sys
import types

# load_mentions imports apply, which imports the database driver; these tests never connect.
sys.modules.setdefault("pg8000", types.ModuleType("pg8000"))
sys.modules.setdefault("pg8000.native", types.ModuleType("pg8000.native"))

import load_mentions as lm  # noqa: E402


def mention(**kw):
    m = {"status": "matched", "google_place_id": "G1", "name": "Britannia & Co.", "type": "food",
         "city": "Mumbai", "country": "IN", "area": "Ballard Estate"}
    m.update(kw)
    return m


def doc(*mentions):
    return {"source": "instagram", "posts": [{"url": "https://www.instagram.com/reel/ABC/", "mentions": list(mentions)}]}


def test_old_files_without_details_load_unchanged():
    posts, problems = lm.validate(doc(mention()))
    assert problems == []
    m = posts[0][2][0]
    assert (m["try_this"], m["tips"], m["price"], m["hours"]) == (None, None, None, None)


def test_details_are_kept_with_the_mention():
    posts, problems = lm.validate(doc(mention(try_this="Berry pulao", tips="Closed Sundays, lunch only",
                                              price="Rs 450", hours="12 to 4 pm")))
    assert problems == []
    m = posts[0][2][0]
    assert (m["try_this"], m["tips"], m["price"], m["hours"]) == (
        "Berry pulao", "Closed Sundays, lunch only", "Rs 450", "12 to 4 pm")


def test_empty_details_are_stored_as_absent():
    posts, problems = lm.validate(doc(mention(try_this="  ", tips="")))
    assert problems == []
    assert posts[0][2][0]["try_this"] is None and posts[0][2][0]["tips"] is None


def test_an_over_long_tip_refuses_the_file():
    _, problems = lm.validate(doc(mention(tips="x" * 201)))
    assert any("tips must be text of at most 200" in p for p in problems)


def test_an_over_long_price_refuses_the_file():
    _, problems = lm.validate(doc(mention(price="x" * 61)))
    assert any("price must be text of at most 60" in p for p in problems)


def test_details_on_an_unmatched_mention_are_allowed():
    posts, problems = lm.validate(doc({"status": "unmatched", "name": "Goga Halwai", "try_this": "Sohan halwa"}))
    assert problems == []
    assert posts[0][2][0]["try_this"] == "Sohan halwa"
