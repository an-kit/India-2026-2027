"""
Seed exits from OpenStreetMap, then search Google Places around each exit and
put results in the `candidates` review queue. Nothing becomes a stop until you
promote it by hand.

Setup (see db/README.md):
  db/.venv/bin/pip install -r db/requirements.txt
The search step reads the Places API (New) key from SSM SecureString
/dhaba/staging/google-places-key at runtime (GOOGLE_PLACES_KEY overrides it).
Connects to dhaba-staging as `postgres` with an IAM token from the `dhaba` AWS
profile (same as db/apply.py). Override the host with DHABA_DB_HOST.

Usage (from the project root):
  db/.venv/bin/python db/seed_candidates.py exits              # step 1: load exits (free, OSM)
  db/.venv/bin/python db/seed_candidates.py search --dry-run   # step 2a: show planned calls, no spend
  db/.venv/bin/python db/seed_candidates.py search --max-calls 300
"""
import argparse
import contextlib
import math
import os
import re
import ssl
import subprocess
import sys
import time

import pg8000.dbapi
import requests

from apply import STAGING_HOST, iam_token

OVERPASS = "https://overpass-api.de/api/interpreter"
# Overpass rejects generic client User-Agents (406); identify the tool, nothing personal.
OVERPASS_HEADERS = {"User-Agent": "dhaba-finder-seed/0.1 (personal non-commercial project)"}
PLACES = "https://places.googleapis.com/v1/places:searchText"
PLACES_KEY_PARAM = "/dhaba/staging/google-places-key"
QUERIES = ["Punjabi dhaba", "Indian restaurant"]
RADIUS_M = 8000  # ~5 miles around each exit

# segment name -> (OSM highway ref, bbox south,west,north,east)
# Bboxes split at the OH/IN line so Ohio and Indiana exit numbers never mix.
# Exits OSM tags onto a segment that belong to another route's numbering.
# I-65 and I-70 share pavement through downtown Indianapolis, so I-65's exits
# 110A-112A fall inside the I-70 Indiana bbox and mile range.
EXCLUDE = {
    "I-70 Indiana: Indianapolis–Ohio line": {"110A", "110B", "111", "112A"},
}

SEGMENTS = {
    "I-70 Ohio: Indiana line–Columbus": ("I 70", (39.70, -84.82, 40.10, -83.05)),
    "I-70 Indiana: Indianapolis–Ohio line": ("I 70", (39.65, -86.20, 40.05, -84.81)),
    "I-65 Indiana: Indianapolis–Gary": ("I 65", (39.75, -87.45, 41.62, -86.10)),
}


@contextlib.contextmanager
def session():
    """Yield (conn, cursor); commit on success, roll back on error."""
    host = os.environ.get("DHABA_DB_HOST", STAGING_HOST)
    conn = pg8000.dbapi.connect(
        user="postgres", host=host, port=5432, database="postgres",
        password=iam_token(host), ssl_context=ssl.create_default_context(), timeout=120,
    )
    try:
        cur = conn.cursor()
        yield conn, cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def overpass(query, attempts=4):
    """POST to the public Overpass server, backing off while it is busy."""
    for i in range(attempts):
        resp = requests.post(OVERPASS, data={"data": query}, headers=OVERPASS_HEADERS, timeout=120)
        if resp.status_code in (429, 502, 503, 504) and i < attempts - 1:
            wait = 15 * (i + 1)
            print(f"  Overpass busy ({resp.status_code}), retrying in {wait}s")
            time.sleep(wait)
            continue
        resp.raise_for_status()
        return resp.json()["elements"]


def exit_mile(ref):
    """Ohio/Indiana exits are numbered by mile: '52', '49B' -> 52 / 49."""
    m = re.match(r"(\d+)", ref or "")
    return int(m.group(1)) if m else None


def load_exits():
    with session() as (conn, cur):
        for seg_name, (ref, (s, w, n, e)) in SEGMENTS.items():
            cur.execute(
                "SELECT id, start_mile, end_mile FROM segments WHERE name=%s", (seg_name,)
            )
            seg_id, lo, hi = cur.fetchone()
            q = f"""[out:json][timeout:60];
                way["highway"="motorway"]["ref"~"(^|;) ?{ref}($|;)"]({s},{w},{n},{e});
                node(w)["highway"="motorway_junction"]["ref"];
                out;"""
            nodes = overpass(q)

            # Both directions and A/B ramps produce several nodes per exit: average them.
            grouped = {}
            for nd in nodes:
                ref_num = nd["tags"]["ref"].split(";")[0].strip()
                mile = exit_mile(ref_num)
                if mile is None or not (lo <= mile <= hi) or ref_num in EXCLUDE.get(seg_name, ()):
                    continue
                grouped.setdefault(ref_num, []).append((nd["lat"], nd["lon"], mile))

            for ref_num, pts in grouped.items():
                lat = sum(p[0] for p in pts) / len(pts)
                lng = sum(p[1] for p in pts) / len(pts)
                cur.execute(
                    """INSERT INTO exits (segment_id, exit_number, mile_marker, lat, lng)
                       VALUES (%s,%s,%s,%s,%s)
                       ON CONFLICT (segment_id, exit_number) DO NOTHING""",
                    (seg_id, ref_num, pts[0][2], lat, lng),
                )
            print(f"{seg_name}: {len(grouped)} exits")
            time.sleep(2)  # be polite to the public Overpass server


def km(lat1, lng1, lat2, lng2):
    r = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def places_key():
    """Places key from SSM SecureString (or GOOGLE_PLACES_KEY if set).
    Fetched at runtime and kept in memory only; never print or log it."""
    if os.environ.get("GOOGLE_PLACES_KEY"):
        return os.environ["GOOGLE_PLACES_KEY"]
    param = os.environ.get("DHABA_PLACES_KEY_PARAM", PLACES_KEY_PARAM)
    try:
        return subprocess.check_output(
            ["aws", "ssm", "get-parameter", "--name", param, "--with-decryption",
             "--query", "Parameter.Value", "--output", "text",
             "--profile", "dhaba", "--region", "us-east-2"],
            text=True, stderr=subprocess.PIPE,
        ).strip()
    except subprocess.CalledProcessError as e:
        sys.exit(f"Could not read {param} from SSM: {e.stderr.strip()}")


def search(dry_run, max_calls):
    key = None if dry_run else places_key()

    with session() as (conn, cur):
        cur.execute("SELECT id, exit_number, lat, lng FROM exits ORDER BY segment_id, mile_marker")
        exits = cur.fetchall()
        planned = len(exits) * len(QUERIES)
        print(f"{len(exits)} exits x {len(QUERIES)} queries = {planned} calls (cap {max_calls})")
        if dry_run:
            return

        calls = 0
        for exit_id, exit_no, lat, lng in exits:
            for query in QUERIES:
                if calls >= max_calls:
                    print(f"Stopped at call cap ({max_calls}).")
                    return
                body = {
                    "textQuery": query,
                    "pageSize": 10,
                    "locationBias": {"circle": {
                        "center": {"latitude": float(lat), "longitude": float(lng)},
                        "radius": RADIUS_M}},
                }
                headers = {
                    "X-Goog-Api-Key": key,
                    "X-Goog-FieldMask": "places.id,places.displayName,places.location,"
                                        "places.types,places.businessStatus",
                }
                resp = requests.post(PLACES, json=body, headers=headers, timeout=30)
                calls += 1
                if not resp.ok:
                    # Google's error body explains the cause; it never echoes the key.
                    sys.exit(f"Places error {resp.status_code} on call {calls}: {resp.text[:800]}")
                for p in resp.json().get("places", []):
                    if p.get("businessStatus") == "CLOSED_PERMANENTLY":
                        continue
                    plat, plng = p["location"]["latitude"], p["location"]["longitude"]
                    dist = km(float(lat), float(lng), plat, plng)
                    if dist > RADIUS_M / 1000:  # bias is soft; enforce the radius
                        continue
                    cur.execute(
                        """INSERT INTO candidates (google_place_id, exit_id, query,
                               display_name, lat, lng, types, straight_km)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
                           ON CONFLICT (google_place_id) DO NOTHING""",
                        (p["id"], exit_id, query, p["displayName"]["text"],
                         plat, plng, p.get("types", []), round(dist, 1)),
                    )
                conn.commit()
                time.sleep(0.2)
        print(f"Done: {calls} calls.")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=["exits", "search"])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-calls", type=int, default=300)
    args = ap.parse_args()
    load_exits() if args.step == "exits" else search(args.dry_run, args.max_calls)
