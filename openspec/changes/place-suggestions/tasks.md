# Tasks

## 1. Schema

- [x] 1.1 Write `db/003_place_suggestions.sql` (`suggestions` table, `suggested_places_in`) and add its checks to `db/checks.sql` (no source rejected, second suggestion for a place rejected, dismissed hidden, suggested-only place absent from `saved_places_in`, saved flag set for a saved place), and verify all checks pass in a throwaway schema after migrations 002 and 003
- [x] 1.2 Add Delhi (aliases New Delhi, Dilli) and Agra to `db/seed_cities.sql`, and verify `find_city('New Delhi')` returns Delhi in the throwaway schema

## 2. Tools

- [x] 2.1 Teach `db/match_places.py` to read a top-level `suggestions` list, and verify with the mocked test that a suggestions draft of 20 places dry-runs to 20 calls with no requests
- [x] 2.2 Write `db/load_suggestions.py` with the checks and upserts from design.md, and verify in a throwaway schema that an unknown city or a missing source stops the load with nothing written, that loading twice leaves counts unchanged, and that a saved place's name is not overwritten
- [x] 2.3 Document suggestions in `db/README.md`, and verify the documented commands run as written in a throwaway schema

## 3. Apply to staging

- [x] 3.1 After Ankit approves, apply `003_place_suggestions.sql` and `seed_cities.sql` to staging, and verify `checks.sql` passes with rollback and saved-place counts are unchanged

## 4. Mumbai, Delhi and Agra

- [x] 4.1 Research and draft `db/suggestions/mumbai-delhi-agra.draft.json` (food leaning vegetarian-friendly, and sights; up to 25 places per city, only places a source names, each with a reason in Claude's own words and 1 to 3 source URLs), and verify every entry has a source and a known type
- [ ] 4.2 Dry-run the matcher, get Ankit's approval for the calls, match, review, and write `db/suggestions/mumbai-delhi-agra.json` with only place IDs; verify no Google names or addresses are in the file
- [ ] 4.3 Load the file, and verify `suggested_places_in` returns suggestions for Mumbai, Delhi and Agra, that Mumbai flags places Ankit already saved, and that `saved_places_in('Delhi')` is still empty; delete the review sheet

## Workflow follow-up

- Archive this change after Ankit has looked at the suggestions.
