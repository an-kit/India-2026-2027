"""Apply a reviewed area file to places.area for one city (OpenSpec change jaipur-areas).

An area file is JSON:
  {"city": "Jaipur", "areas": [{"place": "Lalaji Chole Bhature", "google_place_id": "ChIJ...",
                                "area": "Chandpole, Old City", "source": "caption", "note": "..."}]}
Every entry needs a place ID, an area and a source of caption, reel (what the place's own
saved reel says or shows; OpenSpec change reel-details), landmark or overture.
Google is never a source: only the Google place ID may be stored. A bad entry stops
the whole file before anything is written.

Only the area of places that already exist in the city changes; unknown places are
skipped and reported, never created. Everything runs in one transaction and only
counts are printed.

Usage (from the project root):
  db/.venv/bin/python db/load_areas.py db/areas/jaipur.json --dry-run
  db/.venv/bin/python db/load_areas.py db/areas/jaipur.json
"""
import argparse
import json
import re
import sys

SOURCES = {"caption", "reel", "landmark", "overture"}


def _text(v):
    return v.strip() if isinstance(v, str) and v.strip() else None


def validate(doc):
    """Return (city, rows, problems). rows are dicts with google_place_id, area, source, place."""
    if not isinstance(doc, dict) or not isinstance(doc.get("areas"), list):
        return None, [], ["file must be an object with a 'city' and an 'areas' list"]
    city, rows, problems, seen = _text(doc.get("city")), [], [], set()
    if not city:
        problems.append("file needs a 'city'")
    for i, e in enumerate(doc["areas"]):
        e = e if isinstance(e, dict) else {}
        where = f"areas[{i}] ({e.get('place')!r})"
        r = {k: _text(e.get(k)) for k in ("place", "google_place_id", "area", "source")}
        src = (r["source"] or "").lower()
        if not r["google_place_id"]:
            problems.append(f"{where}: needs google_place_id")
        if not r["area"]:
            problems.append(f"{where}: needs area")
        if not src:
            problems.append(f"{where}: needs a source")
        elif "google" in src:
            problems.append(f"{where}: Google can never be the source of an area")
        elif src not in SOURCES:
            problems.append(f"{where}: source {r['source']!r} not one of {sorted(SOURCES)}")
        if r["google_place_id"] in seen:
            problems.append(f"{where}: place appears more than once")
        seen.add(r["google_place_id"])
        r["source"] = src
        rows.append(r)
    return city, rows, problems


def apply_areas(conn, city, rows, dry_run=False):
    """Update areas inside one transaction. Returns (updated, unchanged, skipped)."""
    found = conn.run("SELECT id FROM cities WHERE name = :c", c=city)
    if len(found) != 1:
        raise SystemExit(f"city {city!r} matches {len(found)} cities; nothing was written")
    city_id = found[0][0]
    updated = unchanged = 0
    skipped = []
    conn.run("BEGIN")
    try:
        for r in rows:
            cur = conn.run("SELECT id, area FROM places WHERE google_place_id = :g AND city_id = :c",
                           g=r["google_place_id"], c=city_id)
            if not cur:
                skipped.append(r["place"] or r["google_place_id"])
                continue
            pid, area = cur[0]
            if area == r["area"]:
                unchanged += 1
                continue
            conn.run("UPDATE places SET area = :a WHERE id = :p", a=r["area"], p=pid)
            updated += 1
        conn.run("ROLLBACK" if dry_run else "COMMIT")
    except Exception:
        conn.run("ROLLBACK")
        print("FAILED (rolled back): nothing was written")
        raise
    return updated, unchanged, skipped


def main():
    import apply

    ap = argparse.ArgumentParser()
    ap.add_argument("json_path")
    ap.add_argument("--dry-run", action="store_true", help="run every update, then roll back")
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
        city, rows, problems = validate(json.load(f))
    if problems:
        print(f"{len(problems)} problem(s); nothing was written:")
        for p in problems:
            print("  " + p)
        sys.exit(1)
    conn = apply.connect(a)
    try:
        if a.schema:
            conn.run(f"SET search_path TO {a.schema}")
        updated, unchanged, skipped = apply_areas(conn, city, rows, a.dry_run)
    finally:
        conn.close()
    verb = "would update" if a.dry_run else "updated"
    print(f"{city}: {verb} {updated}, unchanged {unchanged}, skipped {len(skipped)}")
    for s in skipped:
        print(f"  skipped (not a {city} place): {s}")


if __name__ == "__main__":
    main()
