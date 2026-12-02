"""Publish the trip site: export the trip cities from staging, write config, upload to S3, refresh CloudFront.

Usage (from the project root):
  db/.venv/bin/python db/publish_site.py            # export + upload + invalidate
  db/.venv/bin/python db/publish_site.py --dry-run  # export and check only; no upload

Only Mumbai, Vadodara, Jaipur, Delhi and Agra are published (OpenSpec change public-trip-site).
Votes live in DynamoDB and are not touched by publishing.
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys
import types

import apply

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
CITIES = ["Mumbai", "Vadodara", "Jaipur", "Delhi", "Agra"]
STAGE = "staging"
AWS = ["--profile", "dhaba", "--region", "us-east-2"]
SHORT = "public, max-age=60"       # page, script and data: updates show within a minute after invalidation
LONG = "public, max-age=86400"     # photos

QUERY = """
SELECT p.id, p.name, p.type, p.area, ci.name, p.google_place_id,
       k.known_for,
       (SELECT json_agg(json_build_object('u', po.url, 'c', po.creator) ORDER BY po.posted_at DESC NULLS LAST)
          FROM posts po WHERE po.id IN (SELECT m.post_id FROM mentions m
                                         WHERE m.place_id = p.id AND m.status IN ('matched','verify'))),
       (SELECT json_build_object('r', s.reason, 's', s.sources, 'b', s.suggested_by) FROM suggestions s
         WHERE s.place_id = p.id AND s.status = 'suggested'),
       pd.try_this, pd.tips, pd.price, pd.hours
FROM places p
JOIN cities ci ON ci.id = p.city_id
LEFT JOIN place_known_for k ON k.place_id = p.id
LEFT JOIN place_details pd ON pd.place_id = p.id
WHERE ci.name = ANY(CAST(:cities AS text[]))
  AND (k.place_id IS NOT NULL
       OR EXISTS (SELECT 1 FROM suggestions s WHERE s.place_id = p.id AND s.status = 'suggested'))
ORDER BY ci.name, k.post_count DESC NULLS LAST, p.name
"""


def aws(*args):
    out = subprocess.run(["aws", *args, *AWS, "--output", "json"], capture_output=True, text=True)
    if out.returncode:
        sys.exit(f"aws {' '.join(args[:2])} failed: {out.stderr.strip()[:500]}")
    return json.loads(out.stdout) if out.stdout.strip() else None


def outputs(stack):
    rows = aws("cloudformation", "describe-stacks", "--stack-name", stack)["Stacks"][0].get("Outputs", [])
    return {r["OutputKey"]: r["OutputValue"] for r in rows}


def export_places():
    a = types.SimpleNamespace(host=apply.STAGING_HOST, database="postgres", user="postgres", profile="dhaba", region="us-east-2")
    conn = apply.connect(a)
    try:
        conn.run("SET default_transaction_read_only = on")
        rows = conn.run(QUERY, cities=CITIES)
    finally:
        conn.close()
    places = []
    for pid, name, typ, area, city, gid, kf, posts, sug, d_try, d_tips, d_price, d_hours in rows:
        posts = json.loads(posts) if isinstance(posts, str) else posts
        sug = json.loads(sug) if isinstance(sug, str) else sug
        rec = {"id": pid, "n": name, "t": typ, "a": area, "city": city, "g": gid, "k": list(kf or []), "p": posts or []}
        if sug:
            rec["sug"] = sug
        details = {"try": list(d_try or []), "tips": list(d_tips or []), "price": d_price, "hours": d_hours}
        details = {k: v for k, v in details.items() if v}
        if details:
            rec["d"] = details   # reel details (OpenSpec change reel-details)
        places.append(rec)
    return places


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    site_out = outputs(f"dhaba-trip-site-{STAGE}")
    auth_out = outputs(f"dhaba-trip-auth-{STAGE}")
    config = {"siteUrl": site_out["SiteUrl"], "apiUrl": auth_out["ApiUrl"], "loginUrl": auth_out["LoginUrl"],
              "clientId": auth_out["AppClientId"]}

    places = export_places()
    stray = sorted({p["city"] for p in places} - set(CITIES))
    if stray:
        sys.exit(f"refusing to publish: places from other cities {stray}")
    counts = {c: sum(1 for p in places if p["city"] == c) for c in CITIES}

    # The page's Content-Security-Policy must allow exactly the API and sign-in hosts in config.
    page = (SITE / "index.html").read_text()
    csp = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', page)
    for url in (config["apiUrl"], config["loginUrl"]):
        if not csp or url not in csp.group(1):
            sys.exit(f"index.html Content-Security-Policy does not allow {url}; update it before publishing")

    (SITE / "places.json").write_text("[\n" + ",\n".join(json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in places) + "\n]\n")
    (SITE / "config.json").write_text(json.dumps(config, indent=1) + "\n")
    print(f"exported {len(places)} places {counts}; config for {config['siteUrl']}")
    if args.dry_run:
        print("dry run: nothing uploaded")
        return

    bucket = f"s3://{site_out['BucketName']}"
    base = ["s3", "sync", str(SITE), bucket, "--exclude", ".DS_Store", "--exclude", "*/.DS_Store"]
    subprocess.run(["aws", *base, "--exclude", "img/*", "--delete", "--cache-control", SHORT, *AWS], check=True)
    subprocess.run(["aws", "s3", "sync", str(SITE / "img"), f"{bucket}/img", "--delete", "--cache-control", LONG,
                    "--exclude", ".DS_Store", *AWS], check=True)
    inv = aws("cloudfront", "create-invalidation", "--distribution-id", site_out["DistributionId"], "--paths",
              "/", "/index.html", "/app.js", "/config.json", "/places.json", "/credits.json")
    print(f"uploaded to {bucket}; CloudFront refresh {inv['Invalidation']['Id']} started")
    print(f"open: {config['siteUrl']}")


if __name__ == "__main__":
    main()
