# Design

## Context

- Ankit's agent produced `final_enhanced_reels-trip-places.json` from our private reel export: 333 posts, each with `places_known` (what we already matched) and `enhance.places` (name, city, area, type, dishes_or_things_to_try, price, hours, tips, confidence), plus `corrections` and `notes`. 639 places in all; 380 high, 188 medium, 71 low confidence. It contains full captions, so it is private like `exports/`.
- Places, posts and mentions live in Aurora (`db/002_saved_places.sql`). A mention is one post naming one place, with `known_for`; `place_known_for` rolls it up per place. `db/load_mentions.py` loads a reviewed mentions file and **replaces all mentions of every post in the file**.
- `db/match_places.py` proposes Google place IDs for `draft` entries (capped calls, review sheet outside the repo). `db/load_areas.py` applies reviewed areas with sources caption, landmark or overture.
- `db/publish_site.py` exports `site/places.json` (`n, t, a, city, g, k, p, sug`), and `site/app.js` renders cards, the detail sheet and search (`hay()`).

## Goals / Non-Goals

**Goals:** short, reviewed, plain-text details per mention; a Try line, a Good to know section and dish search on the site; new trip-city places through the existing matching path; no lost mentions.

**Non-goals:** places outside the five trip cities (kept in the private export for the highway finder); storing captions, notes or the agent's raw file; Delhi and Agra (no reels there); live prices or opening hours from Google.

## Decisions

### Store details on `mentions`, not on `places`

Migration `db/004_place_details.sql` adds nullable `try_this` (200), `tips` (200), `price` (60), `hours` (80) to `mentions`, each with a length check and a check that an empty string is stored as NULL. A view `place_details` rolls them up per place: distinct try values (most mentioned first, up to 3), distinct tips (up to 2), and price and hours from the newest post that has them.

Why: details come from a particular reel, just like `known_for`, and different reels can disagree. Keeping them per mention keeps the source, and reloading a post's file stays safe. Alternative: columns on `places`; rejected because two reels would overwrite each other and `places` holds only our own descriptive fields.

### One builder script, two reviewed files

`db/reel_details.py build EXPORT --out DIR` reads the agent's file (passed as a path, kept in `exports/`) and the current staging data (read only), and writes:

1. `db/mentions/reels-details.json`: a normal mentions file for every post that gets details, containing **all** of that post's current mentions from the database (so the replace-all load keeps them) with the new detail fields added to the matching ones. Matching an `enhance` place to an existing mention is by post plus normalised name (also checking the `places_known` name); unclear matches go in the review sheet, not the file.
2. `db/mentions/reels-new.draft.json`: for the same posts, all current mentions plus `draft` entries for trip-city places not on the site, with confidence high or medium and a real name (names like "unnamed", "(ASR ...)" or empty are dropped). Draft entries carry the details too.
3. `db/areas/reels-<city>.json`: areas for existing places that have none, source `reel`.
4. A review sheet in the scratchpad (outside the repo) listing every match, correction, dropped place and the reason, for Ankit to skim.

Corrections: the agent already wrote corrected names in `enhance`; the sheet shows each correction note next to the name, and Ankit can edit the file before loading.

### Loading

- `load_mentions.py` learns the four optional detail fields (same length rules, refused file if too long). Existing files without them load exactly as before.
- Phase 1 loads `reels-details.json` straight away (no Google calls).
- Phase 2 runs `match_places.py` on `reels-new.draft.json` in batches of at most 100 calls, each batch approved by Ankit, then the reviewed file is loaded. New places are mentions of their reel, so they show as saved places with reel links, not suggestions.
- A safety check in the builder's tests and in a dry run: the number of mentions per post after loading is never less than before.

### Site

`publish_site.py` adds `d` to a place when it has details: `{"try": [...], "tips": [...], "price": "...", "hours": "..."}` (keys left out when empty). `app.js`:

- Card: a "Try: a, b" line under the name (first two), set with `textContent`.
- Detail sheet: a "Good to know" block with tips, price and hours, and a small "from a reel" note.
- Search: `hay()` includes `d.try`.

No new hosts, so the Content-Security-Policy is unchanged.

## Risks / Trade-offs

- **Wrong matches between agent names and our places** -> the builder only attaches details when post and name agree, and lists the rest for review.
- **Out-of-date prices and hours** -> labelled "from a reel"; prices only as the reel said them.
- **Replace-all loading could drop mentions** -> the builder copies every current mention of a post into the file, and a check compares counts before and after.
- **Google quota** -> about 100 Text Search calls in total, in approved batches; only place IDs kept, review sheets deleted after each batch.
- **places.json grows** -> a few short strings per place; well under 100 KB extra.
