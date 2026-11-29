"""Propose Google place IDs for the draft places in a mentions draft file.

A draft is a mentions file (see load_mentions.py) in which places still needing a
Google ID have status "draft" with name, type, city, country (and optional area,
known_for). For each distinct (name, city, country) this runs one Places API (New)
Text Search and writes the top 3 results to a review sheet.

The review sheet holds Google display names and addresses to judge matches by
eye, so it must live outside the repo (pass a scratch path) and be deleted once
the batch is loaded. Only place IDs go into the final mentions file.

Usage (from the project root):
  python db/match_places.py db/mentions/gujarat.draft.json --dry-run
  python db/match_places.py db/mentions/gujarat.draft.json --review /path/outside/repo/gujarat.review.json --max-calls 100

The key is read from SSM /dhaba/staging/google-places-key and never printed.
"""
import argparse
import json
import pathlib
import sys
import time

import requests

from seed_candidates import places_key

PLACES = "https://places.googleapis.com/v1/places:searchText"
FIELD_MASK = "places.id,places.displayName,places.formattedAddress,places.businessStatus"
COUNTRY = {"IN": "India", "US": "USA", "CA": "Canada"}
REPO = pathlib.Path(__file__).resolve().parents[1]


def draft_places(doc):
    """Distinct draft places, in file order: [(name, city, country)].

    Reads a mentions draft (posts -> mentions) or a suggestions draft (a
    top-level "suggestions" list); both mark places needing an ID as "draft".
    """
    entries = [m for post in doc.get("posts", []) for m in post.get("mentions", [])]
    entries += doc.get("suggestions", [])
    seen = {}
    for m in entries:
        if m.get("status") == "draft":
            key = (m["name"].strip(), m["city"].strip(), m["country"].strip().upper())
            seen.setdefault(key, None)
    return list(seen)


def query_for(name, city, country):
    return f"{name}, {city}, {COUNTRY.get(country, country)}"


def search(key, query):
    resp = requests.post(PLACES, json={"textQuery": query, "pageSize": 3},
                         headers={"X-Goog-Api-Key": key, "X-Goog-FieldMask": FIELD_MASK}, timeout=30)
    if not resp.ok:
        # Google's error body explains the cause; it never echoes the key.
        raise RuntimeError(f"Places error {resp.status_code}: {resp.text[:800]}")
    return [{"id": p["id"], "name": p.get("displayName", {}).get("text"),
             "address": p.get("formattedAddress"), "status": p.get("businessStatus")}
            for p in resp.json().get("places", [])]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("draft")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-calls", type=int, default=100)
    ap.add_argument("--review", help="review sheet path, outside the repo")
    a = ap.parse_args(argv)

    places = draft_places(json.loads(pathlib.Path(a.draft).read_text(encoding="utf-8")))
    print(f"{len(places)} draft places = {len(places)} calls (cap {a.max_calls})")
    if a.dry_run:
        return 0
    if not a.review:
        sys.exit("--review PATH is required for a real run")
    review = pathlib.Path(a.review).resolve()
    if REPO in review.parents:
        sys.exit("the review sheet holds Google names and addresses; write it outside the repo")

    key = places_key()
    sheet, calls, error = [], 0, None
    for name, city, country in places:
        entry = {"name": name, "city": city, "country": country, "query": query_for(name, city, country)}
        if calls >= a.max_calls or error:
            entry["results"] = None  # not searched: call cap reached, or Google refused an earlier call
        else:
            try:
                entry["results"] = search(key, entry["query"])
                calls += 1
                time.sleep(0.2)
            except RuntimeError as e:  # e.g. the daily quota: keep what was already found
                error, entry["results"] = e, None
        sheet.append(entry)
    review.write_text(json.dumps(sheet, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    skipped = sum(1 for e in sheet if e["results"] is None)
    print(f"{calls} calls made, {skipped} places not searched; review sheet: {review}")
    if error:
        print(f"stopped early: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
