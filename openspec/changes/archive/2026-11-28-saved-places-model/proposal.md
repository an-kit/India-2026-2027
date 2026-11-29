# Proposal

## Why

Ankit saves food and travel reels on Instagram into collections ("Jaipir", "Food India", "Surat") but has no way to get them back out by place or city when a trip comes up. The Jaipur pilot (`pilots/jaipur.html`) showed the idea works: 51 saved posts became 63 places with what each is known for. But that data is baked into one HTML file and cannot be repeated for other collections. The database only knows highway stops, so the two halves of the product (highway dhaba finder and saved places) need one shared notion of a place before either grows further.

## What Changes

- New shared `places` table: one row per real-world place, keyed by Google place ID, with our own name, type, city, area and notes. Google coordinates may be cached for at most 30 days; no other Google content is stored.
- New `cities` table with aliases (Baroda / Vadodara, Bombay / Mumbai) so every place belongs to a city and "saved places in Jaipur" is a lookup.
- New source tables for what was saved: `collections`, `posts` (all saved posts, not only place-like ones) and the many-to-many link between them, plus `mentions` linking a post to the places it names, with per-post "known for" dishes and a match status.
- An importer that loads a saved-posts export CSV (the format of `instagram-saved-export-2026-11-28.csv`) idempotently, normalising collection names, and a loader that turns a reviewed mentions file into places and mentions for collections marked for extraction.
- The Jaipur pilot data is loaded as the first reviewed mentions file.
- **BREAKING** (staging only, no real rows yet): `stops` becomes the highway profile of a place. `google_place_id`, `nickname`, `note` and `country` move to `places` / `cities`; `stops` gains `place_id`. `verifications` move from stops to places.

Out of scope: users, sharing with family, votes and day plans (stay in the pilot's browser storage), share-sheet capture of new saves, automatic language-model extraction from captions, the app UI and any API.

## Capabilities

### New Capabilities
- `saved-places`: what the user saved from social media (collections, posts, mentions) and the shared place and city catalog those saves resolve to, including the Google caching rule for places.

### Modified Capabilities
- `stop-catalog`: stops become a highway profile on a shared place; identity, nickname, note, country and verifications move to the place; the Google-content rule now allows coordinates cached for at most 30 days.

## Impact

- Depends on `dhaba-data-model` being archived first, so `stop-catalog` exists under `openspec/specs/` for this change's delta to apply to.
- `db/`: a new migration applied to `dhaba-staging` after `dhaba_schema.sql`, updates to `db/checks.sql`, a new importer and mentions loader, README updates.
- `seed_candidates.py` and the `candidates` table are unchanged; promoting a candidate now creates a place plus a stop.
- `pilots/jaipur.html` keeps working from its embedded data; switching it to read from the database is a later change.
- Personal data (Ankit's saved posts) is stored on staging. It is the user's own data and stays in the existing IAM-only cluster.
