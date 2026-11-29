# Tasks

## Before starting

- Archive `dhaba-data-model` after Ankit's review, so `openspec/specs/stop-catalog/` exists for this change's delta.

## 1. Schema migration

- [x] 1.1 Write `db/002_saved_places.sql` with the empty-table guard, `cities` plus `find_city`, `places`, the rebuilt `stops`, `stop_exits` and `verifications`, `place_freshness`, the updated `trip_stops`, `collections`, `posts`, `post_collections` and `mentions`, and verify it applies cleanly after `dhaba_schema.sql` and `seed_columbus_chicago.sql` in a temporary schema
- [x] 1.2 Verify the guard by inserting one stop in the temporary schema before running `002`, and confirm `002` aborts with its error and leaves the stop in place
- [x] 1.3 Add `place_known_for` and `saved_places_in(city)` to the migration, and verify the two-creators scenario and the highway-only exclusion scenario from `specs/saved-places` with SQL in the temporary schema
- [x] 1.4 Write `db/purge_place_coords.sql`, and verify that a place with coordinates fetched 31 days ago is cleared while one fetched 5 days ago is kept
- [x] 1.5 Write `db/seed_cities.sql`, and verify that running it twice leaves 9 cities and that `find_city('baroda')` and `find_city('Bombay')` return Vadodara and Mumbai
- [x] 1.6 Update `db/checks.sql` with expected rejects and accepts for every constraint in `specs/saved-places` and the changed `specs/stop-catalog` scenarios, and verify all checks pass in the temporary schema with no rows left behind
- [x] 1.7 Update `db/README.md` with the new apply order (`dhaba_schema.sql`, `seed_columbus_chicago.sql`, `002_saved_places.sql`, `seed_cities.sql`) and the weekly coordinate purge, and verify the documented commands run as written against the temporary schema

## 2. Apply to staging

- [x] 2.1 After Ankit approves, apply `002_saved_places.sql` then `seed_cities.sql` to `dhaba-staging` with `db/apply.py`, and verify the new tables exist, 9 cities are present and corridors, segments, exits and trips still have their seed counts (2, 3, the loaded exits, 1)
- [x] 2.2 Run `db/checks.sql` against staging in a rolled-back transaction, and verify all checks pass with no rows left behind

## 3. Import saved posts

- [x] 3.1 Write `db/import_saved_posts.py` (exact header check, collection name normalisation, upserts in one transaction, counts-only output), and verify against a small synthetic CSV in a temporary schema: a post in two collections gives one post and two links, "Travel" and "Travel " merge, and a wrong header stops with an error before writing
- [x] 3.2 Import `instagram-saved-export-2026-11-28.csv` into staging, and verify 908 posts are stored and every one of the export's 1,174 rows maps to a post-collection link (fewer links only where normalised names merge duplicates)
- [x] 3.3 Re-run the same import, and verify the post, collection and link counts are unchanged and no `extract` flag was reset
- [x] 3.4 Document the importer in `db/README.md`, including that the export file stays outside the repo, and verify the documented command runs as written

## 4. Load mentions

- [x] 4.1 Write `db/load_mentions.py` (URL-to-shortcode matching, city must exist, place upsert that keeps nickname and note, replace-per-post in one transaction, rejection of posts outside marked collections), and verify each rule against synthetic data in a temporary schema, including the "Exercises"-only rejection and an unknown-city rejection
- [x] 4.2 Write the one-off conversion from `pilots/jaipur.html` to `db/mentions/jaipur.json`, and verify the file groups the pilot's 63 places (57 matched, 3 verify, 3 unmatched) by post across 51 posts, as 89 place mentions plus 14 noplace mentions, with no `lat`/`lng`
- [x] 4.3 Mark the `Jaipir` collection for extraction on staging and load `db/mentions/jaipur.json`, and verify no posts are reported as unmatched and `saved_places_in('Jaipur')` returns the 60 matched and verify places with their posts
- [x] 4.4 Load `db/mentions/jaipur.json` a second time, and verify place and mention counts are unchanged
- [x] 4.5 Document the mentions file format and loader in `db/README.md`, and verify the documented command runs as written

## Workflow follow-up

- Archive this change after Ankit has reviewed the staging data.
- Decide which other collections to mark for extraction (including "BDq list").
- Propose a follow-up change for automatic extraction from captions, producing the same mentions file format.
