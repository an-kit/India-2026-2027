# Design

## Context

See proposal.md. Staging has 246 places in 49 cities from saved posts (`saved-places` spec, archived changes `saved-places-model` and `saved-places-backlog`). `places` is shared and keyed by Google place ID; `saved_places_in` lists places with matched or verify mentions. `match_places.py` proposes Google IDs from a draft and writes a review sheet outside the repo.

## Goals / Non-Goals

**Goals:** a separate, labelled home for researched places; reuse places, cities, matching and the Google rule.

**Non-Goals:** UI, ranking, automatic research, storing prices or hours.

## Decisions

- **Table `suggestions`** (`db/003_place_suggestions.sql`): `id`, `place_id INT NOT NULL UNIQUE REFERENCES places ON DELETE CASCADE`, `reason TEXT NOT NULL`, `sources TEXT[] NOT NULL CHECK (cardinality(sources) >= 1)`, `suggested_by TEXT NOT NULL DEFAULT 'claude'`, `status TEXT NOT NULL DEFAULT 'suggested' CHECK IN ('suggested','dismissed')`, `match_status TEXT NOT NULL CHECK IN ('matched','verify')`, `created_at`. One suggestion per place keeps listings simple; a later re-suggestion updates the reason and sources. Alternative considered: a `source` column on `mentions` with a fake post. Rejected because mentions require a saved post and would leak into `saved_places_in`.
- **`suggested_places_in(city TEXT, country TEXT DEFAULT NULL)`** returns active suggestions in the city via `find_city`, with `saved BOOLEAN` true when the place also has a matched or verify mention. `saved_places_in` is unchanged, so suggestions never count as saves.
- **Suggestions file** `db/suggestions/<name>.json`: `{"suggestions": [{"status", "google_place_id", "name", "type", "city", "country", "area", "reason", "sources": [...]}]}`. The draft uses `status: "draft"` without a place ID, exactly like mention drafts, and `match_places.py` gains support for a top-level `suggestions` list. Only `matched` and `verify` entries load; `unmatched` ones stay in the file for the record.
- **Loader `db/load_suggestions.py`** validates everything first (status, required fields, type, city exists via `find_city`, at least one source, a place appears once), then upserts places by place ID (keeping nickname and note, and not overwriting the name or area of a place Ankit already saved) and upserts suggestions by place ID, in one transaction.
- **Research.** Claude searches the web for each city (vegetarian-friendly food and main sights), keeps up to 25 places per city, only ones a source names, and records 1 to 3 source URLs per place. Reasons are written in Claude's own words, at most one short sentence. Places Ankit already saved are still suggested when a source recommends them, and the listing flags them as saved.
- **Cities.** Add Delhi (aliases New Delhi, Dilli) and Agra to `seed_cities.sql`.

## Risks / Trade-offs

- [Research picks closed or tourist-trap places] → Each needs a source; the matcher shows Google business status; closed ones are left out; Ankit can dismiss any.
- [Suggested place later saved by Ankit] → It appears in both listings, which is intended; the suggestions listing flags it.
- [Places cost] → One call per suggested place, about 60 for three cities, approved before running.

## Migration Plan

Apply `003_place_suggestions.sql` and the updated `seed_cities.sql` to staging after testing in a throwaway schema. Rollback: `DROP FUNCTION suggested_places_in; DROP TABLE suggestions;` then delete places that have neither mentions nor a stop.
