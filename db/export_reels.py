"""Export saved Instagram posts for an agent to watch and enrich (read-only).

Writes two JSON files into exports/ (git-ignored: captions and personal collection
names must never reach the public repo):
  exports/reels-trip-places.json  posts in collections marked for place extraction
  exports/reels-all.json          every saved post

Each post carries what we already know (caption, collections, linked places) and an
empty "enhance" block for the agent to fill in. The agent's filled-in file comes back
for review; nothing from it is loaded without Ankit approving it.

Usage (from the project root):
  db/.venv/bin/python db/export_reels.py
"""
import datetime
import json
import pathlib
import types

import apply

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "exports"

QUERY = """
SELECT po.id, po.media_id, po.url, po.creator, po.post_type, po.posted_at, po.caption,
       (SELECT json_agg(co.name ORDER BY co.name) FROM post_collections pc
          JOIN collections co ON co.id = pc.collection_id WHERE pc.post_id = po.id),
       (SELECT bool_or(co.extract) FROM post_collections pc
          JOIN collections co ON co.id = pc.collection_id WHERE pc.post_id = po.id),
       (SELECT json_agg(json_build_object('name', p.name, 'city', ci.name, 'area', p.area, 'type', p.type,
                                          'known_for', m.known_for, 'match', m.status) ORDER BY p.name)
          FROM mentions m JOIN places p ON p.id = m.place_id JOIN cities ci ON ci.id = p.city_id
         WHERE m.post_id = po.id AND m.status IN ('matched', 'verify')),
       (SELECT json_agg(m.name_as_written) FROM mentions m
         WHERE m.post_id = po.id AND m.status = 'unmatched')
FROM posts po
WHERE po.source = 'instagram'
ORDER BY po.posted_at DESC NULLS LAST, po.id
"""

INSTRUCTIONS = {
    "task": ("Watch and listen to each reel at 'url'. Using what is said, shown or written in the video "
             "(not only the caption), fill in 'enhance' for every post. Leave fields empty rather than guess."),
    "enhance_fields": {
        "places": ("One entry per real place shown or named: name (as on its signboard or as said), city, "
                   "area or landmark, type (food, cafe, sight, shopping, experience), dishes or things to try, "
                   "price (as said, with currency), hours or best time, tips (queue, cash only, closed days), "
                   "and confidence: high (clearly shown or named), medium, low."),
        "not_a_place": "true if the reel is a recipe, tutorial, meme or anything with no real place",
        "corrections": ("If 'places_known' has a wrong name, city, area or dish, say what is wrong and what the "
                        "reel shows instead."),
        "notes": "Anything else useful for trip planning, in your own words",
    },
    "rules": [
        "Do not copy Google Maps text or addresses; describe what the reel shows.",
        "Keep each post's 'id' unchanged so results can be matched back.",
        "Return the whole file with 'enhance' filled in, as JSON.",
    ],
}


def empty_enhance():
    return {"places": [], "not_a_place": None, "corrections": [], "notes": ""}


def export():
    a = types.SimpleNamespace(host=apply.STAGING_HOST, database="postgres", user="postgres", profile="dhaba", region="us-east-2")
    conn = apply.connect(a)
    try:
        conn.run("SET default_transaction_read_only = on")
        rows = conn.run(QUERY)
    finally:
        conn.close()
    posts = []
    for pid, media, url, creator, typ, posted, caption, cols, trip, places, unmatched in rows:
        load = lambda v: json.loads(v) if isinstance(v, str) else v  # noqa: E731
        posts.append({"id": pid, "media_id": media, "url": url, "creator": creator, "type": typ,
                      "posted": posted.date().isoformat() if posted else None, "collections": load(cols) or [],
                      "trip_collection": bool(trip), "caption": caption or "",
                      "places_known": load(places) or [], "names_not_matched": load(unmatched) or [],
                      "enhance": empty_enhance()})
    return posts


def write(path, posts, scope):
    doc = {"exported": datetime.date.today().isoformat(), "scope": scope, "count": len(posts),
           "reels": sum(1 for p in posts if p["type"] == "reel"), "instructions": INSTRUCTIONS, "posts": posts}
    path.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    return path


def main():
    OUT.mkdir(exist_ok=True)
    posts = export()
    trip = [p for p in posts if p["trip_collection"]]
    a = write(OUT / "reels-trip-places.json", trip, "posts in collections marked for place extraction")
    b = write(OUT / "reels-all.json", posts, "every saved Instagram post")
    for path, ps in ((a, trip), (b, posts)):
        print(f"{path.relative_to(ROOT)}: {len(ps)} posts ({sum(1 for p in ps if p['type'] == 'reel')} reels), "
              f"{sum(1 for p in ps if p['places_known'])} already linked to places, {path.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
