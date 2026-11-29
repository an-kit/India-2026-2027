# Proposal

## Why

Only the `Jaipir` collection has been turned into places. Ankit's other place collections hold 220 more saved posts (Food India, Travel, Surat, Vadodara and more) that still cannot be found by city. The loader, cities and Google caching rule from `saved-places-model` are in place; what is missing is getting from captions to reviewed mentions files and matching names to Google place IDs.

## What Changes

- Mark the place collections for extraction: Food India, Food India New, Travel, Surat, Vadodara food list, Rajkot, Mumbai food, Food in ny, Food NJ, Toronto, Food Canada, Food — outside India, Kids travel, Michelin stars, Safari and travel in Africa, Order India food.
- Claude reads each caption in this session and writes a draft mentions file per collection group: place names, type, city, area and what each place is known for, or `noplace` with a hint.
- A new matching script looks up each drafted place with Google Places Text Search and proposes place IDs for review. It has a dry run that prints the call count, a call cap, and it persists only place IDs.
- New cities found in captions are added to `seed_cities.sql` after Ankit confirms them.
- Ankit reviews each mentions file before it is loaded with the existing `load_mentions.py`.

Out of scope: automatic or unattended extraction, reading video, audio or on-screen text (posts without a place in the caption stay `noplace`), storing prices and hours, the app UI, saves outside collections and Facebook saves.

## Capabilities

### New Capabilities
None.

### Modified Capabilities
- `saved-places`: adds a requirement for matching saved place names to Google place IDs (dry run, call cap, only place IDs kept).

## Impact

- `db/match_places.py` (new), `db/seed_cities.sql` (more cities), `db/mentions/*.json` (one file per collection group), `db/README.md`.
- Staging data: `collections.extract` flags, new cities, places and mentions. No schema change.
- Google Places API (New) calls with the existing key in SSM `/dhaba/staging/google-places-key`, capped at 500 Text Search requests per day. The cost is estimated from a dry run and approved by Ankit before any call.
- Captions are read in this session only to draft mentions; they are not copied into the repo beyond short `noplace` hints.
