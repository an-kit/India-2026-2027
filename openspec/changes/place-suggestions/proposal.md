# Proposal

## Why

Ankit's saves cover Mumbai (36 places) but nothing in Delhi or Agra, and he wants to find good places there for a trip. Today every place must come from one of his saved posts, so places Claude researches have nowhere to go without being mistaken for his own saves.

## What Changes

- A new kind of source for places: suggestions. A suggestion links a shared place to a reason it was suggested, where the recommendation came from (source URLs), who suggested it, and a status of suggested or dismissed.
- Suggestions never appear in `saved_places_in`; a new listing returns a city's suggestions and flags any that Ankit has also saved.
- A suggestions file format and loader, reusing the existing matcher (dry run, call cap, place IDs only) and the city rules.
- First use: researched suggestions for Mumbai, Delhi and Agra, covering food (leaning vegetarian-friendly) and sights. Delhi and Agra are added as cities.

Out of scope: the app UI, automatic or scheduled research, ratings, prices and hours, and sharing suggestions with family.

## Capabilities

### New Capabilities
- `place-suggestions`: places suggested from research rather than saved by Ankit, kept apart from saves, with their reasons and sources, listed by city.

### Modified Capabilities
None. `saved-places` behaviour is unchanged: suggestions use its shared places, cities and matching rules but do not alter how saves are stored or listed.

## Impact

- `db/003_place_suggestions.sql` (new table, listing function), `db/load_suggestions.py` (new), a small change to `db/match_places.py` so it also reads suggestion drafts, `db/seed_cities.sql` (Delhi, Agra), `db/checks.sql`, `db/README.md`.
- Staging: one migration plus suggestion rows. Google Places calls are approved by Ankit before they run, within the 500-a-day quota.
- Research uses public web pages; only short paraphrased reasons and source links are stored, never copied text.
