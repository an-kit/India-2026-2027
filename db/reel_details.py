"""Turn the agent's enriched reel export into reviewable files (OpenSpec change reel-details).

Usage (from the project root):
  db/.venv/bin/python db/reel_details.py exports/enhanced-reels.json --sheet /path/outside/repo/reel-review.md

Reads the export (kept in the git-ignored exports/ folder; it holds full captions)
and, read only, the current posts, mentions and places on staging. Writes:

  db/mentions/reels-details.json    every post that gains details or a link to a place
                                    already on the site, with ALL its current mentions
                                    (load_mentions replaces a post's mentions), ready to load
  db/mentions/reels-new.draft.json  posts naming trip-city places not on the site yet:
                                    all current mentions plus "draft" entries for match_places
  db/areas/reels-<city>.json        areas, source reel, for places that have none
  --sheet FILE                      a review sheet (outside the repo): every match, link,
                                    new place, correction and dropped place with the reason

Kept: confidence high or medium, a real name, one of the trip cities. Dropped: low
confidence, unnamed stalls, other cities. The agent's notes and the captions are never
written out. Details are shortened to the database limits.
"""
import argparse
import difflib
import json
import pathlib
import re
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
TRIP_CITIES = {"mumbai": "Mumbai", "bombay": "Mumbai", "vadodara": "Vadodara", "baroda": "Vadodara",
               "jaipur": "Jaipur", "delhi": "Delhi", "new delhi": "Delhi", "old delhi": "Delhi", "agra": "Agra"}
TYPES = {"food", "cafe", "sight", "shopping", "experience"}
LIMITS = {"try_this": 200, "tips": 200, "price": 60, "hours": 80}
FROM_EXPORT = {"try_this": "dishes_or_things_to_try", "tips": "tips", "price": "price", "hours": "hours"}
AREA_MAX = 80
UNNAMED = re.compile(r"unnamed|\(asr|asr:|^\W*$|stall near|cart \(|^(a|the) (cafe|stall|shop)\b|\bstalls$|\barea$"
                     r"|world heritage|or similar|^\W*\w{1,2}\W*$", re.I)
# Annotations the agent added to a name ("(referred to as 'Raghu Dosa')"), removed from the stored name.
ANNOTATION = re.compile(r"\s*\((?:[^()]*\b(?:referred to|heard as|per transcript|asr|aka)\b[^()]*)\)", re.I)
# Details that are about the creator's own trip or contact numbers, not the place.
JUNK = re.compile(r"\bday[- ]?\d\b|\d{8,}|\b\d{5} ?\d{5}\b|\+91|phone|franchise|whatsapp", re.I)


def shortcode(url):
    m = re.search(r"instagram\.com/(?:[^/]+/)?(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)", url or "")
    return m.group(1) if m else None


def norm(s):
    s = (s or "").lower().replace("&", " and ")
    s = re.sub(r"\(.*?\)", " ", s)
    s = re.sub(r"\b(the|shree|shri|sri|new|restaurant|cafe|hotel|and co|co)\b", " ", s)
    return re.sub(r"[^a-z0-9]", "", s)


def same_name(a, b):
    a, b = norm(a), norm(b)
    if not a or not b:
        return False
    short, long_ = sorted((a, b), key=len)
    if a == b or (len(short) >= 5 and short in long_ and len(short) >= 0.6 * len(long_)):
        return True
    return difflib.SequenceMatcher(None, a, b).ratio() >= 0.88


def shorten(text, limit):
    text = re.sub(r"\s+", " ", (text or "").strip())
    if len(text) <= limit:
        return text or None
    cut = text[:limit - 1]
    for sep in ("; ", ", ", " "):
        i = cut.rfind(sep)
        if i > limit // 2:
            cut = cut[:i]
            break
    return cut.rstrip(" ,;") + "…"


def trip_city(city):
    first = (city or "").split(",")[0].strip().lower()
    return TRIP_CITIES.get(first)


def details_of(p):
    out = {k: shorten(p.get(src), LIMITS[k]) for k, src in FROM_EXPORT.items()}
    return {k: v for k, v in out.items() if v and not JUNK.search(v)}


def clean_name(name):
    return re.sub(r"\s+", " ", ANNOTATION.sub("", name or "")).strip()


def build(export, current, site_places):
    """Pure: return (details_doc, draft_doc, areas_by_city, sheet_lines).

    current: {shortcode: {"url": str, "mentions": [mention dicts as load_mentions reads them]}}
    site_places: [{"google_place_id", "name", "type", "city", "country", "area"}] for the trip cities
    """
    by_city = {}
    for sp in site_places:
        by_city.setdefault(sp["city"], []).append(sp)
    place_by_gid = {sp["google_place_id"]: sp for sp in site_places}
    changed, drafted, areas, sheet, canon = {}, {}, {}, [], {}
    counts = {"details": 0, "linked": 0, "new": 0, "new_mentions": 0, "low": 0, "unnamed": 0, "other_city": 0,
              "no_post": 0, "no_details": 0, "dup": 0}

    for post in export.get("posts", []):
        code = shortcode(post.get("url"))
        enh = post.get("enhance") or {}
        if not code or not enh.get("places"):
            continue
        if code not in current:
            counts["no_post"] += len(enh["places"])
            continue
        base = current[code]
        mentions = [dict(m) for m in base["mentions"]]
        known = [k.get("name") for k in post.get("places_known") or []]
        touched, new_here = False, []
        corr = " ".join(str(c) for c in enh.get("corrections") or [])
        if corr:
            sheet.append(f"- CORRECTION (reel {code}): {shorten(corr, 300)}")
        for ep in enh["places"]:
            raw = (ep.get("name") or "").strip()
            name = clean_name(raw)
            conf = (ep.get("confidence") or "").lower()
            city = trip_city(ep.get("city"))
            if conf not in ("high", "medium"):
                counts["low"] += 1
                sheet.append(f"- DROP low confidence: {name or '(no name)'} ({ep.get('city')})")
                continue
            if not name or UNNAMED.search(raw) or UNNAMED.search(name):
                counts["unnamed"] += 1
                sheet.append(f"- DROP unnamed: {name or '(no name)'} ({ep.get('city')})")
                continue
            if not city:
                counts["other_city"] += 1
                continue
            det = details_of(ep)
            if det.get("try_this") and norm(det["try_this"]) in norm(name):
                del det["try_this"]          # "Vada pav" at Ashok Vada Pav says nothing new
            words = [w for w in re.findall(r"[a-z]{4,}", name.lower())]
            fix = " [see correction above]" if corr and any(w in corr.lower() for w in words) else ""
            # 1. a place this post already names
            hit = next((m for m in mentions if m["status"] in ("matched", "verify")
                        and (same_name(name, m.get("name")) or any(
                            same_name(name, k) and same_name(k, m.get("name")) for k in known))), None)
            if hit:
                if det:
                    hit.update(det)
                    touched = True
                    counts["details"] += 1
                    sheet.append(f"- DETAILS {city}: {name} -> {hit['name']}: {det}{fix}")
                else:
                    counts["no_details"] += 1
                gp = place_by_gid.get(hit["google_place_id"])
                ar = shorten(ep.get("area"), AREA_MAX)
                if gp and not gp.get("area") and ar and not ar.endswith("…") and hit["google_place_id"] not in areas.get(city, {}):
                    areas.setdefault(city, {})[hit["google_place_id"]] = {
                        "place": gp["name"], "google_place_id": hit["google_place_id"], "area": ar, "source": "reel",
                        "note": f"reel {code}"}
                continue
            # 2. a place on the site that this post does not link yet
            same_city = [sp for sp in by_city.get(city, []) if same_name(name, sp["name"])]
            if len(same_city) == 1:
                sp = same_city[0]
                if any(m.get("google_place_id") == sp["google_place_id"] for m in mentions):
                    counts["dup"] += 1
                    continue
                mentions = [m for m in mentions if not (m["status"] == "unmatched" and same_name(name, m.get("name")))]
                mentions.append({"status": "matched", "google_place_id": sp["google_place_id"], "name": sp["name"],
                                 "type": sp["type"], "city": sp["city"], "country": sp["country"],
                                 "area": sp.get("area"), **det})
                touched = True
                counts["linked"] += 1
                sheet.append(f"- LINK {city}: {name} -> existing place {sp['name']} {det}{fix}")
                continue
            # 3. new place: a draft for match_places
            if any(same_name(name, d["name"]) for d in new_here):
                counts["dup"] += 1
                continue
            typ = ep.get("type") if ep.get("type") in TYPES else "food"
            # The same new place in several reels: one name, type and area everywhere (load_mentions needs that).
            first = next((c for c in canon.get(city, []) if same_name(name, c["name"])), None)
            if first is None:
                first = {"name": name, "type": typ, "area": shorten(ep.get("area"), AREA_MAX)}
                canon.setdefault(city, []).append(first)
            elif first["name"] != name:
                sheet.append(f"- SAME PLACE {city}: {name} -> {first['name']}")
            new_here.append({"status": "draft", **first, "city": city, "country": "IN", "confidence": conf, **det})
            counts["new_mentions"] += 1
            sheet.append(f"- NEW {city} ({conf}): {name} | area {ep.get('area') or '-'} | {det}{fix}")
        if touched:
            changed[code] = {"url": base["url"], "mentions": mentions}
        if new_here:
            keep = [m for m in mentions if not (m["status"] == "unmatched"
                                                and any(same_name(m.get("name"), d["name"]) for d in new_here))]
            drafted[code] = {"url": base["url"], "mentions": keep + new_here}

    counts["new"] = sum(len(v) for v in canon.values())
    details_doc = {"source": "instagram", "from": "reel-details", "posts": list(changed.values())}
    draft_doc = {"source": "instagram", "from": "reel-details", "posts": list(drafted.values())}
    area_docs = {c: {"city": c, "areas": list(v.values())} for c, v in areas.items()}
    head = [f"# Reel details review", "",
            "Counts: " + ", ".join(f"{k} {v}" for k, v in counts.items()),
            f"Posts to load now: {len(changed)}; posts with new places: {len(drafted)}; "
            f"areas: " + ", ".join(f"{c} {len(v['areas'])}" for c, v in area_docs.items()), ""]
    return details_doc, draft_doc, area_docs, head + sheet, counts


def mention_count(doc):
    return {shortcode(p["url"]): len(p["mentions"]) for p in doc["posts"]}


def fetch_current(conn, cities):
    """Read only: current mentions of every post, and the trip-city places."""
    conn.run("SET default_transaction_read_only = on")
    has_details = bool(conn.run("""SELECT 1 FROM information_schema.columns WHERE table_schema = current_schema()
                                     AND table_name = 'mentions' AND column_name = 'try_this'"""))
    det = "m.try_this, m.tips, m.price, m.hours" if has_details else "NULL, NULL, NULL, NULL"  # before 004
    rows = conn.run(
        f"""SELECT po.url, m.status, pl.google_place_id, coalesce(pl.name, m.name_as_written), pl.type, ci.name,
                  ci.country, pl.area, m.known_for, m.hint, {det}
           FROM posts po
           LEFT JOIN mentions m ON m.post_id = po.id
           LEFT JOIN places pl ON pl.id = m.place_id
           LEFT JOIN cities ci ON ci.id = pl.city_id
           ORDER BY po.id, m.id""")
    current = {}
    for url, st, gid, name, typ, city, country, area, kf, hint, tt, tp, pr, hr in rows:
        code = shortcode(url)
        if not code:
            continue
        post = current.setdefault(code, {"url": url, "mentions": []})
        if st is None:
            continue
        m = {"status": st}
        if st in ("matched", "verify"):
            m.update(google_place_id=gid, name=name, type=typ, city=city, country=country, area=area)
        elif st == "unmatched":
            m["name"] = name
        for k, v in (("known_for", kf), ("hint", hint), ("try_this", tt), ("tips", tp), ("price", pr), ("hours", hr)):
            if v:
                m[k] = v
        post["mentions"].append(m)
    places = [dict(zip(("google_place_id", "name", "type", "city", "country", "area"), r)) for r in conn.run(
        """SELECT p.google_place_id, p.name, p.type, c.name, c.country, p.area
           FROM places p JOIN cities c ON c.id = p.city_id WHERE c.name = ANY(CAST(:c AS text[]))""", c=cities)]
    return current, places


def write_json(path, doc):
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    import apply
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("--sheet", required=True, help="review sheet path, outside the repo")
    a = ap.parse_args()
    sheet = pathlib.Path(a.sheet).resolve()
    if ROOT in sheet.parents:
        sys.exit("--sheet must be outside the repo")
    export = json.loads(pathlib.Path(a.export).read_text(encoding="utf-8"))
    conn = apply.connect(types.SimpleNamespace(host=apply.STAGING_HOST, database="postgres", user="postgres",
                                               profile="dhaba", region="us-east-2"))
    try:
        current, places = fetch_current(conn, sorted(set(TRIP_CITIES.values())))
    finally:
        conn.close()
    details, draft, area_docs, lines, counts = build(export, current, places)
    for doc in (details, draft):
        before = {c: len(current[c]["mentions"]) for c in mention_count(doc)}
        lost = [c for c, n in mention_count(doc).items() if n < before[c]]
        if lost:
            sys.exit(f"refusing to write: posts would lose mentions {lost[:5]}")
    write_json(ROOT / "db/mentions/reels-details.json", details)
    write_json(ROOT / "db/mentions/reels-new.draft.json", draft)
    for city, doc in area_docs.items():
        write_json(ROOT / f"db/areas/reels-{city.lower()}.json", doc)
    sheet.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(lines[2])
    print(lines[3])
    print(f"review sheet: {sheet}")


if __name__ == "__main__":
    main()
