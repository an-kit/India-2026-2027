"""Import a saved-posts export CSV into collections, posts and post_collections.

Expected columns, exactly: Collection, Creator username, Post type, Caption,
Post URL, Posted date, Media ID (one row per post per collection).

Idempotent: posts are keyed by (source, media ID) and collections by (source,
normalised name). Re-importing updates a post's URL, creator, type, caption and
date, and never changes a collection's `extract` flag. Everything runs in one
transaction. Only counts are printed, never captions.

Usage (from the project root):
  python db/import_saved_posts.py ~/Downloads/instagram-saved-export-2026-11-28.csv
  python db/import_saved_posts.py --schema tmp_check FILE.csv   # test schema

Posted dates in the export carry no time zone and are stored as UTC.
"""
import argparse
import csv
import re
import sys

import apply

HEADER = ["Collection", "Creator username", "Post type", "Caption", "Post URL", "Posted date", "Media ID"]


def normalise(name):
    """Trim and collapse whitespace: 'Travel ' and 'Travel' are one collection."""
    return " ".join(name.split())


def read_export(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header != HEADER:
            sys.exit(f"unexpected header in {path}:\n  got      {header}\n  expected {HEADER}\nnothing was written")
        rows = [dict(zip(HEADER, r)) for r in reader if any(cell.strip() for cell in r)]
    posts, links = {}, set()
    for r in rows:
        media_id = r["Media ID"].strip()
        if not media_id or not r["Post URL"].strip():
            sys.exit(f"row without Media ID or Post URL in {path}; nothing was written")
        posts[media_id] = r  # later rows win; one post can appear once per collection
        name = normalise(r["Collection"])
        if name:
            links.add((media_id, name))
    return rows, posts, links


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv_path")
    ap.add_argument("--source", default="instagram", choices=["instagram", "facebook"])
    ap.add_argument("--schema", help="run with search_path set to this existing schema")
    ap.add_argument("--host", default=apply.STAGING_HOST)
    ap.add_argument("--database", default="postgres")
    ap.add_argument("--user", default="postgres")
    ap.add_argument("--profile", default="dhaba")
    ap.add_argument("--region", default="us-east-2")
    a = ap.parse_args()
    if a.schema and not re.fullmatch(r"[a-z_][a-z0-9_]*", a.schema):
        sys.exit("--schema must be a lowercase identifier")

    rows, posts, links = read_export(a.csv_path)
    media = list(posts)
    names = sorted({name for _, name in links})

    conn = apply.connect(a)
    try:
        if a.schema:
            conn.run(f"SET search_path TO {a.schema}")
        conn.run("BEGIN")
        try:
            new_collections = conn.run(
                """INSERT INTO collections (source, name)
                   SELECT :source, n FROM unnest(CAST(:names AS text[])) AS n
                   ON CONFLICT (source, name) DO NOTHING RETURNING id""",
                source=a.source, names=names)
            upserted = conn.run(
                """INSERT INTO posts (source, media_id, url, creator, post_type, caption, posted_at)
                   SELECT :source, m, u, NULLIF(c, ''), NULLIF(t, ''), NULLIF(cap, ''),
                          CAST(NULLIF(d, '') AS timestamp) AT TIME ZONE 'UTC'
                   FROM unnest(CAST(:m AS text[]), CAST(:u AS text[]), CAST(:c AS text[]),
                               CAST(:t AS text[]), CAST(:cap AS text[]), CAST(:d AS text[]))
                        AS x(m, u, c, t, cap, d)
                   ON CONFLICT (source, media_id) DO UPDATE
                     SET url = EXCLUDED.url, creator = EXCLUDED.creator,
                         post_type = EXCLUDED.post_type, caption = EXCLUDED.caption,
                         posted_at = EXCLUDED.posted_at
                   RETURNING (xmax = 0) AS inserted""",
                source=a.source, m=media,
                u=[posts[k]["Post URL"].strip() for k in media],
                c=[posts[k]["Creator username"].strip() for k in media],
                t=[posts[k]["Post type"].strip() for k in media],
                cap=[posts[k]["Caption"] for k in media],
                d=[posts[k]["Posted date"].strip() for k in media])
            link_media, link_names = zip(*sorted(links)) if links else ((), ())
            new_links = conn.run(
                """INSERT INTO post_collections (post_id, collection_id)
                   SELECT p.id, c.id
                   FROM unnest(CAST(:m AS text[]), CAST(:n AS text[])) AS x(m, n)
                   JOIN posts p       ON p.source = :source AND p.media_id = x.m
                   JOIN collections c ON c.source = :source AND c.name = x.n
                   ON CONFLICT DO NOTHING RETURNING post_id""",
                source=a.source, m=list(link_media), n=list(link_names))
            totals = conn.run(
                """SELECT (SELECT count(*) FROM posts WHERE source = :source),
                          (SELECT count(*) FROM collections WHERE source = :source),
                          (SELECT count(*) FROM post_collections pc JOIN posts p ON p.id = pc.post_id
                            WHERE p.source = :source)""", source=a.source)[0]
            conn.run("COMMIT")
        except Exception:
            conn.run("ROLLBACK")
            print("FAILED (rolled back): nothing was written")
            raise
    finally:
        conn.close()

    inserted = sum(1 for (i,) in upserted if i)
    print(f"read {len(rows)} rows: {len(posts)} posts, {len(names)} collections, {len(links)} links")
    print(f"posts: {inserted} new, {len(upserted) - inserted} updated")
    print(f"collections: {len(new_collections)} new; links: {len(new_links)} new")
    print(f"totals for {a.source}: {totals[0]} posts, {totals[1]} collections, {totals[2]} links")


if __name__ == "__main__":
    main()
