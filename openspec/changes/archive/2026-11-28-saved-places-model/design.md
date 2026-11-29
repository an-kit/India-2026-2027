# Design

## Context

See proposal.md for why. Current state:

- `dhaba-staging` (Aurora PostgreSQL 17, us-east-2, IAM auth) has `db/dhaba_schema.sql` and `db/seed_columbus_chicago.sql` applied. `stops`, `stop_exits` and `verifications` hold no rows; `db/checks.sql` only inserts inside a rolled-back transaction.
- `db/apply.py` runs one SQL file per transaction as `postgres` with an IAM token.
- The saved-posts export on hand is `instagram-saved-export-2026-11-28.csv` (outside the repo, in Downloads) with columns `Collection, Creator username, Post type, Caption, Post URL, Posted date, Media ID`: 1,174 rows, 908 unique media IDs, 64 collections, one row per post per collection.
- `pilots/jaipur.html` embeds 63 places (`name, type, known, details, note, place_id, status, oldcity, posts[{url, creator}], lat, lng`) plus 14 posts with no place (`url, creator, hint`).
- Google Places rule from the handoff: only the place ID is kept permanently; coordinates may be cached for up to 30 days.

## Goals / Non-Goals

**Goals:**
- One migration that moves staging from the highway-only schema to shared places, without touching corridors, segments, exits, trips or candidates.
- A repeatable path from an export plus a reviewed mentions file to rows that answer "my saved places in Jaipur".

**Non-Goals:**
- Producing mentions automatically from captions (a follow-up change chooses the model and where it runs).
- Meta's native "Download your information" JSON format; only the CSV format above is read.
- Changing `pilots/jaipur.html` to read from the database.

## Decisions

- **Migration file, not an edited base schema.** Add `db/002_saved_places.sql`, applied after `dhaba_schema.sql`. Staging already ran the base file, so editing it would leave staging and fresh installs different. Because the highway stop tables are empty, the migration drops and recreates `stops`, `stop_exits`, `verifications` and the two views instead of altering them column by column. It starts with a guard that raises an error if `stops` or `verifications` has any rows, so it can never silently drop real data.
- **`cities`**: `id`, `name`, `country CHAR(2)` with `CHECK (country ~ '^[A-Z]{2}$')`, `aliases TEXT[] NOT NULL DEFAULT '{}'`, unique index on `(country, lower(name))`. Lookup is a SQL function `find_city(text)` that matches `lower(name)` or any `lower(alias)`. Aliases are not unique across cities (India has two Aurangabads); the function may return several rows and callers pass a country when that matters. Corridors keep their own `US`/`CA` check; road data is unchanged.
- **`places`**: `id`, `google_place_id TEXT NOT NULL UNIQUE`, `name`, `type` (`CHECK IN ('food','cafe','sight','shopping','experience')`), `city_id NOT NULL`, `area`, `nickname`, `note`, `lat`, `lng`, `coords_fetched_at`, `created_at`. A check requires `lat`, `lng` and `coords_fetched_at` to be all null or all set. `name` is the name as the post or the user wrote it, not Google's display name. A place without a Google match is not created; it stays an unmatched mention. Alternative considered: nullable place ID for street stalls Google lacks. Rejected for now, since unmatched mentions already keep the written name and nothing needs them on a map yet.
- **Coordinate purge**: `db/purge_place_coords.sql` clears the three coordinate columns where `coords_fetched_at < now() - interval '30 days'`. It runs on the same weekly schedule as `purge_candidates.sql`.
- **`stops` as highway profile**: `stops(id, place_id INT NOT NULL UNIQUE REFERENCES places ON DELETE CASCADE, category, truck_rv_parking, open_late, thali, veg_only, chai, languages, price_level, created_at)`. `google_place_id`, `nickname`, `note` and `country` are removed (they live on the place and its city). Keeping the name `stops` means `stop_exits`, `trip_stops` and the highway spec still read naturally. `trip_stops` gains `place_id` and the place's nickname.
- **Verifications on places**: `verifications(id, place_id, verified_at, result, note)`. A `place_freshness` view replaces `stop_freshness`, and `trip_stops` joins it through the stop's place.
- **Source tables**: `collections(id, source CHECK IN ('instagram','facebook'), name, extract BOOLEAN NOT NULL DEFAULT FALSE, UNIQUE(source, name))`. `posts(id, source, media_id, url, creator, post_type, caption, posted_at, imported_at, UNIQUE(source, media_id))`. `post_collections(post_id, collection_id)` with a composite primary key. The `source` column leaves room for Facebook without a schema change.
- **`mentions`**: `id`, `post_id`, `place_id` nullable, `status CHECK IN ('matched','verify','unmatched','noplace')`, `name_as_written`, `known_for`, `hint`. A check enforces the status rules in the spec (matched or verify need a place; unmatched needs a written name and no place; noplace needs no place). `UNIQUE(post_id, place_id)` stops the same place being named twice in one post; Postgres ignores nulls in it, so a post can have several unmatched mentions.
- **Extraction gate in the loader, not a trigger.** Rejecting mentions for posts outside marked collections is a loader check that reports the offending posts. A trigger would also block manual fixes in SQL, which are useful during review.
- **Views**: `place_known_for(place_id, known_for TEXT[], post_count)` aggregates distinct non-empty `known_for` values and distinct posts over matched and verify mentions. `saved_places_in(city TEXT)` is a SQL function returning each saved place in the matching city with its type, area, known-for rollup and a JSON array of `{url, creator}` posts. Places with no matched or verify mention (highway-only stops) are excluded.
- **Importer `db/import_saved_posts.py`**: takes the CSV path, checks the header matches the seven expected columns exactly and stops otherwise, normalises collection names (trim, collapse internal whitespace), and upserts collections, posts (by source and media ID) and links in one transaction. A re-import updates the caption and URL but never resets a collection's `extract` flag. It prints counts only, never captions.
- **Mentions file and loader `db/load_mentions.py`**: a reviewed JSON file, one entry per post (keyed by post URL, resolved to a post through `posts.url`), each with a list of mentions `{status, google_place_id, name, type, city, country, area, known_for, hint}`. The loader requires every named city to exist (it does not create cities, which keeps typos like "Jaipir" out of the city list) and upserts places by Google place ID, without overwriting `nickname` or `note`. It replaces all mentions of each post in the file, in one transaction, so reloading a corrected file is idempotent. Any extraction method (the pilot's, a future model, hand edits) only has to produce this file.
- **Jaipur pilot conversion**: a one-off script reads the JSON embedded in `pilots/jaipur.html` and writes `db/mentions/jaipur.json`. `oldcity: true` becomes `area: "Old City"`, `known` becomes `known_for`, and the 14 no-place posts become `noplace` mentions with their hints. The pilot's `lat`/`lng` are dropped because their fetch time is unknown; coordinates are fetched fresh when the app needs a pin.
- **City seed**: `db/seed_cities.sql` inserts the cities the collections already point at (Jaipur, Vadodara with alias Baroda, Surat, Rajkot, Mumbai with alias Bombay, New York, Toronto, Columbus, Chicago) with `ON CONFLICT DO NOTHING`.

## Risks / Trade-offs

- [The migration drops highway tables] → Guard aborts if `stops` or `verifications` has rows; staging only, and `dhaba_schema.sql` plus `002` rebuild everything from files.
- [The export CSV format is not Meta's own and may change] → Exact header check fails loudly; the importer is small enough to adapt.
- [Captions are personal data stored on staging] → They are Ankit's own saves on an IAM-only cluster; the importer never prints captions, and the export file stays outside the repo.
- [Pilot place IDs and names came from a one-off matching run and may be wrong] → They keep their `verify` and `unmatched` statuses; the mentions file is reviewable JSON and reloads cleanly after fixes.
- [Pilot URLs may not match export URLs exactly (trailing slash, `/p/` vs `/reel/`)] → The loader normalises URLs to the shortcode before matching and reports any post it cannot find instead of skipping silently.
- [Alias collisions across cities] → `find_city` can return several rows; the loader requires a country with each city name.

## Migration Plan

1. Ankit reviews and archives `dhaba-data-model`, so `stop-catalog` exists under `openspec/specs/`.
2. Run `db/002_saved_places.sql` and `db/seed_cities.sql` in a temporary schema, then run the updated `db/checks.sql` there.
3. With Ankit's approval, apply `002_saved_places.sql` and `seed_cities.sql` to `dhaba-staging` through `db/apply.py`, then run `checks.sql` in a rolled-back transaction.
4. Import the export, mark `Jaipir` for extraction, and load `db/mentions/jaipur.json`.

Rollback: staging has no real highway rows, so roll back by dropping the new tables and re-running the stops section of `dhaba_schema.sql`. Imported saves can be re-created from the export and the mentions file.

## Open Questions

- Which collections besides `Jaipir` to mark for extraction (for example, whether "BDq list" holds places). This is data in the `extract` flag, not schema.
- Where and how automatic extraction from captions runs. A follow-up change decides that; it only has to emit the mentions file format above.
