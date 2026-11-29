"""Load a reviewed suggestions file into places and suggestions.

An optional "suggested_by" (a friend's first name, default "claude") credits who recommended it.
A suggestions file is JSON:
  {"suggestions": [{"status": "matched", "google_place_id": "ChIJ...",
                    "name": "Karim's", "type": "food", "city": "Delhi", "country": "IN",
                    "area": "Jama Masjid", "reason": "Old Delhi institution since 1913",
                    "sources": ["https://..."]}]}
Only matched and verify entries load; unmatched ones stay in the file for the
record, and a leftover "draft" stops the load. Every entry needs a reason and at
least one source URL, its city must already exist (add new ones to
seed_cities.sql), and a place may appear only once. All of this is checked before
anything is written.

Places are inserted by Google place ID if new; an existing place (one you saved,
or a highway stop) is left exactly as it is. Suggestions are upserted by place:
a reload updates the reason, sources and match status but never brings back a
suggestion you dismissed.

Usage (from the project root):
  python db/load_suggestions.py db/suggestions/mumbai-delhi-agra.json
  python db/load_suggestions.py --schema tmp_check FILE.json   # test schema
"""
import argparse
import json
import re
import sys

import apply

TYPES = {"food", "cafe", "sight", "shopping", "experience"}
REQUIRED = ("google_place_id", "name", "type", "city", "country", "reason")


def clean(v):
    return v.strip() or None if isinstance(v, str) else v


def validate(doc):
    problems, rows, seen = [], [], set()
    if not isinstance(doc, dict) or not isinstance(doc.get("suggestions"), list):
        return [], ["file must be an object with a 'suggestions' list"]
    for i, s in enumerate(doc["suggestions"]):
        where = f"suggestions[{i}] ({s.get('name')!r})"
        st = s.get("status")
        if st == "unmatched":
            continue
        if st not in ("matched", "verify"):
            problems.append(f"{where}: status {st!r}; only matched, verify or unmatched may remain")
            continue
        r = {k: clean(s.get(k)) for k in REQUIRED + ("area",)}
        r["suggested_by"] = clean(s.get("suggested_by")) or "claude"
        if len(r["suggested_by"]) > 40:
            problems.append(f"{where}: suggested_by must be at most 40 characters")
        missing = [k for k in REQUIRED if not r[k]]
        sources = [u.strip() for u in s.get("sources") or [] if isinstance(u, str) and u.strip().startswith("http")]
        if missing:
            problems.append(f"{where}: needs {', '.join(missing)}")
        if not sources:
            problems.append(f"{where}: needs at least one source URL")
        if r["type"] and r["type"] not in TYPES:
            problems.append(f"{where}: type {r['type']!r} not one of {sorted(TYPES)}")
        if r["google_place_id"] in seen:
            problems.append(f"{where}: place {r['google_place_id']} appears more than once")
        seen.add(r["google_place_id"])
        r.update(status=st, sources=sources)
        rows.append(r)
    return rows, problems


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
        rows, problems = validate(json.load(f))

    conn = apply.connect(a)
    try:
        if a.schema:
            conn.run(f"SET search_path TO {a.schema}")
        city_ids = {}
        for city, country in sorted({(r["city"], r["country"]) for r in rows if r["city"] and r["country"]}):
            found = conn.run("SELECT id FROM find_city(:c, :k)", c=city, k=country)
            if len(found) != 1:
                problems.append(f"city {city!r} ({country}) matches {len(found)} cities; add it to seed_cities.sql")
            else:
                city_ids[(city, country)] = found[0][0]
        if problems:
            print(f"{len(problems)} problem(s); nothing was written:")
            for p in problems:
                print("  " + p)
            sys.exit(1)

        conn.run("BEGIN")
        try:
            new_places = new_suggestions = 0
            for r in rows:
                inserted = conn.run(
                    """INSERT INTO places (google_place_id, name, type, city_id, area)
                       VALUES (:g, :n, :t, :c, :a)
                       ON CONFLICT (google_place_id) DO NOTHING RETURNING id""",
                    g=r["google_place_id"], n=r["name"], t=r["type"],
                    c=city_ids[(r["city"], r["country"])], a=r["area"])
                new_places += len(inserted)
                pid = conn.run("SELECT id FROM places WHERE google_place_id = :g", g=r["google_place_id"])[0][0]
                (is_new,) = conn.run(
                    """INSERT INTO suggestions (place_id, reason, sources, match_status, suggested_by)
                       VALUES (:p, :r, CAST(:s AS text[]), :m, :b)
                       ON CONFLICT (place_id) DO UPDATE
                         SET reason = EXCLUDED.reason, sources = EXCLUDED.sources, suggested_by = EXCLUDED.suggested_by,
                             match_status = EXCLUDED.match_status
                       RETURNING (xmax = 0)""",
                    p=pid, r=r["reason"], s=r["sources"], m=r["status"], b=r["suggested_by"])[0]
                new_suggestions += bool(is_new)
            conn.run("COMMIT")
        except Exception:
            conn.run("ROLLBACK")
            print("FAILED (rolled back): nothing was written")
            raise
    finally:
        conn.close()
    print(f"{len(rows)} suggestions loaded ({new_suggestions} new, {len(rows) - new_suggestions} updated); "
          f"{new_places} new places")


if __name__ == "__main__":
    main()
