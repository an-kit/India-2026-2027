# Design

## Context

See proposal.md. Staging has about 245 places, all keyed by `places.google_place_id NOT NULL UNIQUE` (migration 002), with `mentions`, `stops`, `verifications` and `suggestions` pointing at `places.id`, never at the Google ID. Coordinates columns (`lat`, `lng`, `coords_fetched_at`) exist but are unused; `purge_place_coords.sql` clears all coordinates older than 30 days. A spike on 2026-11-28 read Overture's public release `2026-11-18.0` (`s3://overturemaps-us-west-2/release/<release>/theme=places/type=place/`) with DuckDB 2.0 under Python 3.12: about 2 seconds per city box, schema columns `id`, `names.primary`, `basic_category`, `taxonomy`, `addresses`, `bbox`, `geometry`, `sources`, `operating_status`.

## Goals / Non-Goals

**Goals:** no single provider can block matching; keep coordinates where licences allow; fewer Google calls; no false matches loaded without review.

**Non-Goals:** monthly refresh, OpenStreetMap provider, offline copy of all of Overture, app UI.

## Decisions

- **`place_refs(place_id, provider, external_id, matched_at)`** with `PRIMARY KEY (provider, external_id)`, `provider CHECK IN ('google','overture')`, `place_id REFERENCES places ON DELETE CASCADE`, and an index on `place_id`. Migration `004_place_refs.sql` copies every `google_place_id` into it, then drops the column. A trigger-free invariant "every place has at least one reference" is checked in `checks.sql` and by the loaders, not by a deferred constraint, to keep the migration simple. Alternative considered: two nullable ID columns; rejected because each new provider would need a column and per-column licence rules.
- **Coordinates provenance:** add `coords_provider TEXT CHECK IN ('google','overture')` to `places`; the existing all-or-nothing coordinates check includes it. `purge_place_coords.sql` clears only `coords_provider = 'google'`.
- **City areas:** add `bbox_west, bbox_south, bbox_east, bbox_north` to `cities`. A one-off script reads Overture's `theme=divisions/type=division_area` for each city name and country (locality, else county) and writes `seed_city_areas.sql` for review; cities it cannot find get a hand-entered box.
- **Matcher, Overture stage** (`match_places.py`, run from a Python 3.10+ environment with `duckdb`; the project venv stays 3.8 for the loaders): for each city in the draft, load that city's box once into a temp table, then score each draft place: `jaro_winkler_similarity` on normalised names (lowercase, `&` to `and`, punctuation and words like "shree", "the", "restaurant" removed), category fit by a small map from our types to Overture `basic_category` and taxonomy values (food: restaurant, cafe, casual_eatery, fast_food, bakery, sweet shop, dessert, food stand and similar; sight: landmark, museum, park, monument, religious site and similar; cafe, shopping, experience likewise), and skip `operating_status` permanently closed. Confident means name score at least 0.90 and category fit and inside the box. The review sheet shows top 3 Overture candidates and, when used, top 3 Google results.
- **Matcher, Google stage:** unchanged behaviour (dry run, cap, partial results kept) but only for places without a confident Overture candidate.
- **Files:** mentions and suggestions entries carry `refs: [{"provider": "overture", "id": "..."}, {"provider": "google", "id": "..."}]`; loaders still accept the old `google_place_id` key and convert it, so existing files keep working. A place is found by any of its refs; refs found for a place are added; a ref already owned by a different place stops the load with a report.
- **Backfill** `db/backfill_overture.py`: for every place without an Overture ref, run the Overture stage with the place's own name, type and city; add the ref and Overture coordinates only when confident and not already owned by another place; write the rest to a review list. Dry run by default.
- **Attribution:** README line "Place data © Overture Maps Foundation and its contributors (CDLA-Permissive-2.0, Apache-2.0, CC0)".
- **Later (not this change):** a monthly job comparing stored Overture IDs with the newest release; about 3% of a city's IDs changed between October and November 2026.

## Risks / Trade-offs

- [Name similarity accepts a wrong place with a fitting category] → Review sheet before loading; backfill only adds refs, never renames places; matched vs verify stays a human choice for drafts.
- [Overture has duplicates of the same place] → Confident rule picks the best score; review shows the alternatives.
- [Two Python versions] → Loaders stay on the project venv; only the matcher and backfill need 3.10+; documented in the README. Upgrading the project venv is a separate decision.
- [City boundary lookup picks the wrong division (for example a district instead of a city)] → Seed file is reviewed before applying.

## Migration Plan

Archive `place-suggestions` first. Apply `004_place_refs.sql` in a throwaway schema with all checks, then on staging after approval. Rollback: recreate `google_place_id` from `place_refs` where `provider = 'google'` and drop `place_refs` and the new columns; places without a Google ref would then need deleting, so take a count first.
