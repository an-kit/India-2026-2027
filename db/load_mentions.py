"""Load a reviewed mentions file into places and mentions.

A mentions file is JSON:
  {"source": "instagram",
   "posts": [{"url": "https://www.instagram.com/reel/ABC/",
              "mentions": [{"status": "matched", "google_place_id": "ChIJ...",
                            "name": "Puran Ji Kachori Wala", "type": "food",
                            "city": "Jaipur", "country": "IN", "area": "Old City",
                            "known_for": "Dal kachori"},
                           {"status": "unmatched", "name": "Goga Halwai"},
                           {"status": "noplace", "hint": "Famous tapri in Jaipur"}]}]}
status is matched, verify, unmatched or noplace. matched and verify need
google_place_id, name, type, city and country; unmatched needs name; noplace
may carry a hint. Any mention may also carry reel details (OpenSpec change
reel-details): try_this and tips (at most 200 characters), price (60) and hours
(80); empty values are stored as absent. Other keys (details, match_note,
confidence) are kept in the file for review and ignored here.

Rules, all checked before anything is written (any problem stops the load):
  - each post URL resolves to a stored post by its shortcode (/p/, /reel/, /tv/)
  - each post is in at least one collection marked for extraction
  - each city exists (cities are never created here) for the given country
  - a place is not named twice in one post and has the same details everywhere
Places are upserted by Google place ID; nickname and note are never touched.
All mentions of every post in the file are replaced, in one transaction, so
reloading a corrected file is safe.

Usage (from the project root):
  python db/load_mentions.py db/mentions/jaipur.json
  python db/load_mentions.py --schema tmp_check FILE.json   # test schema
"""
import argparse
import json
import re
import sys

import apply

STATUSES = {"matched", "verify", "unmatched", "noplace"}
TYPES = {"food", "cafe", "sight", "shopping", "experience"}
PLACE_KEYS = ("name", "type", "city", "country", "area")
DETAIL_LIMITS = {"try_this": 200, "tips": 200, "price": 60, "hours": 80}


def shortcode(url):
    m = re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)", url or "")
    return m.group(1) if m else None


def clean(v):
    v = (v or "").strip() if isinstance(v, str) or v is None else v
    return v or None


def validate(doc):
    """Return (posts, problems): posts is [(url, code, [mention dicts])]."""
    problems, posts = [], []
    if not isinstance(doc, dict) or not isinstance(doc.get("posts"), list):
        return [], ["file must be an object with a 'posts' list"]
    for i, entry in enumerate(doc["posts"]):
        url = entry.get("url") if isinstance(entry, dict) else None
        code = shortcode(url)
        if not code:
            problems.append(f"posts[{i}]: no Instagram post URL ({url!r})")
            continue
        seen, mentions = set(), []
        for j, m in enumerate(entry.get("mentions") or []):
            where = f"post {code} mention {j}"
            st = m.get("status")
            if st not in STATUSES:
                problems.append(f"{where}: status {st!r} not one of {sorted(STATUSES)}")
                continue
            m = {k: clean(m.get(k)) for k in ("status", "google_place_id", "known_for", "hint")
                 + PLACE_KEYS + tuple(DETAIL_LIMITS)}
            for k, limit in DETAIL_LIMITS.items():
                if m[k] is not None and (not isinstance(m[k], str) or len(m[k]) > limit):
                    problems.append(f"{where}: {k} must be text of at most {limit} characters")
            if st in ("matched", "verify"):
                missing = [k for k in ("google_place_id", "name", "type", "city", "country") if not m[k]]
                if missing:
                    problems.append(f"{where}: {st} needs {', '.join(missing)}")
                elif m["type"] not in TYPES:
                    problems.append(f"{where}: type {m['type']!r} not one of {sorted(TYPES)}")
                elif m["google_place_id"] in seen:
                    problems.append(f"{where}: place {m['google_place_id']} named twice in one post")
                seen.add(m["google_place_id"])
            elif st == "unmatched" and not m["name"]:
                problems.append(f"{where}: unmatched needs name")
            mentions.append(m)
        posts.append((url, code, mentions))
    codes = [c for _, c, _ in posts]
    for c in {c for c in codes if codes.count(c) > 1}:
        problems.append(f"post {c} appears more than once in the file")
    return posts, problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("json_path")
    ap.add_argument("--schema", help="run with search_path set to this existing schema")
    ap.add_argument("--host", default=apply.STAGING_HOST)
    ap.add_argument("--database", default="postgres")
    ap.add_argument("--user", default="postgres")
    ap.add_argument("--profile", default="dhaba")
    ap.add_argument("--region", default="us-east-2")
    a = ap.parse_args()
    if a.schema and not re.fullmatch(r"[a-z_][a-z0-9_]*", a.schema):
        sys.exit("--schema must be a lowercase identifier")

    with open(a.json_path, encoding="utf-8") as f:
        doc = json.load(f)
    source = doc.get("source", "instagram") if isinstance(doc, dict) else "instagram"
    posts, problems = validate(doc)

    # One description per place across the whole file.
    places = {}
    for _, code, mentions in posts:
        for m in mentions:
            if m["status"] in ("matched", "verify") and m["google_place_id"]:
                desc = tuple(m[k] for k in PLACE_KEYS)
                prev = places.setdefault(m["google_place_id"], desc)
                if prev != desc:
                    problems.append(f"place {m['google_place_id']} has different details in post {code}")

    conn = apply.connect(a)
    try:
        if a.schema:
            conn.run(f"SET search_path TO {a.schema}")
        stored = {}
        for pid, url in conn.run("SELECT id, url FROM posts WHERE source = :s", s=source):
            if shortcode(url):
                stored[shortcode(url)] = pid
        marked = {r[0] for r in conn.run(
            """SELECT DISTINCT pc.post_id FROM post_collections pc
               JOIN collections c ON c.id = pc.collection_id WHERE c.extract""")}
        post_ids = {}
        for url, code, _ in posts:
            if code not in stored:
                problems.append(f"post {code} is not in the database (import the export first): {url}")
            elif stored[code] not in marked:
                problems.append(f"post {code} is in no collection marked for extraction")
            else:
                post_ids[code] = stored[code]
        city_ids = {}
        for city, country in sorted({(d[2], d[3]) for d in places.values() if d[2] and d[3]}):
            rows = conn.run("SELECT id FROM find_city(:c, :k)", c=city, k=country)
            if len(rows) != 1:
                problems.append(f"city {city!r} ({country}) matches {len(rows)} cities; add it or fix the name")
            else:
                city_ids[(city, country)] = rows[0][0]

        if problems:
            print(f"{len(problems)} problem(s); nothing was written:")
            for p in problems:
                print("  " + p)
            sys.exit(1)

        conn.run("BEGIN")
        try:
            place_ids, new_places = {}, 0
            for gid, (name, typ, city, country, area) in places.items():
                pid, inserted = conn.run(
                    """INSERT INTO places (google_place_id, name, type, city_id, area)
                       VALUES (:g, :n, :t, :c, :a)
                       ON CONFLICT (google_place_id) DO UPDATE
                         SET name = EXCLUDED.name, type = EXCLUDED.type,
                             city_id = EXCLUDED.city_id, area = EXCLUDED.area
                       RETURNING id, (xmax = 0)""",
                    g=gid, n=name, t=typ, c=city_ids[(city, country)], a=area)[0]
                place_ids[gid] = pid
                new_places += bool(inserted)
            removed = conn.run("DELETE FROM mentions WHERE post_id = ANY(CAST(:ids AS int[])) RETURNING id",
                               ids=list(post_ids.values()))
            rows = [(post_ids[code], place_ids.get(m["google_place_id"]) if m["status"] in ("matched", "verify") else None,
                     m["status"], m["name"], m["known_for"], m["hint"],
                     m["try_this"], m["tips"], m["price"], m["hours"])
                    for _, code, mentions in posts for m in mentions]
            if rows:
                cols = list(zip(*rows))
                conn.run(
                    """INSERT INTO mentions (post_id, place_id, status, name_as_written, known_for, hint,
                                            try_this, tips, price, hours)
                       SELECT * FROM unnest(CAST(:p AS int[]), CAST(:pl AS int[]), CAST(:s AS text[]),
                                            CAST(:n AS text[]), CAST(:k AS text[]), CAST(:h AS text[]),
                                            CAST(:tt AS text[]), CAST(:tp AS text[]), CAST(:pr AS text[]),
                                            CAST(:hr AS text[]))""",
                    p=list(cols[0]), pl=list(cols[1]), s=list(cols[2]), n=list(cols[3]),
                    k=list(cols[4]), h=list(cols[5]), tt=list(cols[6]), tp=list(cols[7]),
                    pr=list(cols[8]), hr=list(cols[9]))
            conn.run("COMMIT")
        except Exception:
            conn.run("ROLLBACK")
            print("FAILED (rolled back): nothing was written")
            raise
    finally:
        conn.close()

    by_status = {s: sum(1 for r in rows if r[2] == s) for s in sorted(STATUSES)}
    print(f"{len(post_ids)} posts, {len(places)} places ({new_places} new, {len(places) - new_places} updated)")
    print(f"mentions: {len(removed)} replaced by {len(rows)} " + ", ".join(f"{k} {v}" for k, v in by_status.items()))


if __name__ == "__main__":
    main()
