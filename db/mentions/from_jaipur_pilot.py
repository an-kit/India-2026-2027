"""One-off: turn the data embedded in pilots/jaipur.html into db/mentions/jaipur.json.

The pilot lists places, each with the posts that named it, plus posts that named
no place. The mentions file is grouped the other way round, by post. Mapping:
  known -> known_for, oldcity -> area "Old City", place_id -> google_place_id,
  status unchanged (matched, verify, unmatched), noplace posts -> noplace + hint.
The pilot's lat/lng are dropped: their fetch time is unknown, so they cannot be
kept under the 30-day Google cache rule. details (price and hours from captions)
and note (how the match was made) are carried as details / match_note for review;
the loader ignores them.

Usage (from the project root):
  python3 db/mentions/from_jaipur_pilot.py
"""
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
PILOT = ROOT / "pilots" / "jaipur.html"
OUT = ROOT / "db" / "mentions" / "jaipur.json"


def embedded_lists(html):
    dec = json.JSONDecoder()
    first_place = html.index('{"name"')
    places, _ = dec.raw_decode(html[html.rindex("[", 0, first_place):])
    key = '"noplace": '
    noplace, _ = dec.raw_decode(html[html.index(key) + len(key):])
    return places, noplace


def main():
    places, noplace = embedded_lists(PILOT.read_text(encoding="utf-8"))
    by_post = {}
    for p in places:
        mention = {"status": p["status"], "name": p["name"], "known_for": p["known"] or None}
        if p["status"] in ("matched", "verify"):
            mention.update(google_place_id=p["place_id"], type=p["type"], city="Jaipur", country="IN",
                           area="Old City" if p["oldcity"] else None)
        if p["details"]:
            mention["details"] = p["details"]
        if p["note"]:
            mention["match_note"] = p["note"]
        for post in p["posts"]:
            by_post.setdefault(post["url"], {"url": post["url"], "creator": post["creator"], "mentions": []})
            by_post[post["url"]]["mentions"].append(mention)
    for n in noplace:
        by_post.setdefault(n["url"], {"url": n["url"], "creator": n["creator"], "mentions": []})
        by_post[n["url"]]["mentions"].append({"status": "noplace", "hint": n["hint"] or None})

    doc = {"source": "instagram", "collection": "Jaipir", "from": "pilots/jaipur.html",
           "posts": list(by_post.values())}
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    counts = {}
    for post in doc["posts"]:
        for m in post["mentions"]:
            counts[m["status"]] = counts.get(m["status"], 0) + 1
    print(f"wrote {OUT.relative_to(ROOT)}: {len(doc['posts'])} posts, {len(places)} places, mentions {counts}")


if __name__ == "__main__":
    main()
