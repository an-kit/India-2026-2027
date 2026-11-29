# Proposal

## Why

Matching places depends entirely on Google Places: every place needs a Google place ID, and on 2026-11-28 the 500-a-day quota stopped the Mumbai, Delhi and Agra suggestions mid-run. Google also allows coordinates to be kept only 30 days. A test on 15 saved places found Overture Maps (open data, downloadable, no quota) had 10 of them against 4 for OpenStreetMap, its IDs were 97% stable between two monthly releases, and its licences (CDLA-Permissive-2.0, Apache-2.0, CC0) allow keeping names and coordinates permanently.

## What Changes

- **BREAKING** (staging only): places are identified by our own ID plus provider references in a new `place_refs` table (`provider`, `external_id`), instead of a required unique `places.google_place_id`. Existing Google IDs move into `place_refs`.
- Coordinates record their provider; only Google-sourced coordinates expire after 30 days. Coordinates from open data are kept.
- Cities get a search area (bounding box) taken from Overture's city boundaries.
- The matcher tries Overture first, locally and free, accepting a candidate only when name, category and city area agree; only the rest go to Google, still with dry run, call cap and place-ID-only storage.
- A backfill adds Overture references (and their coordinates) to existing places where a confident match exists.
- The loaders (`load_mentions.py`, `load_suggestions.py`) look places up through references.
- Attribution for Overture data in the README.

Out of scope: monthly release refresh (noted in design for a later change), OpenStreetMap as a third provider, the app UI.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `saved-places`: place identity moves to provider references; the Google caching rule applies to Google-sourced data only; matching tries open data first with Google as a capped fallback; cities have search areas; backfill.
- `stop-catalog`: a stop's identity comes from its place's references, not a Google place ID.

## Impact

- Depends on `place-suggestions` being archived first, so this change does not race it on the same tables; after that archive, its loader requirement (Google place ID required) is updated by this change too.
- `db/004_place_refs.sql` (new), `db/match_places.py`, `db/load_mentions.py`, `db/load_suggestions.py`, `db/purge_place_coords.sql`, `db/checks.sql`, `db/README.md`, a city-area seed, and a backfill script. `seed_candidates.py` and the `candidates` table are unchanged.
- New dependency for matching: DuckDB (Python 3.10+), reading Overture's public S3 data anonymously. The project venv is Python 3.8, so the matcher needs a newer Python environment.
- Staging: one migration plus backfilled references. No new AWS resources or costs; fewer Google calls.
