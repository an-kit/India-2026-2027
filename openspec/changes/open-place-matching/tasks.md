# Tasks

## Before starting

- Archive `place-suggestions` (after its scheduled 3:15 AM run finishes and Ankit has looked at the suggestions).

## 1. Schema

- [ ] 1.1 Write `db/004_place_refs.sql` (`place_refs`, copy Google IDs, drop `places.google_place_id`, `coords_provider`, city bbox columns) and update `db/checks.sql` for references, provider-aware coordinates and city areas; verify all checks pass in a throwaway schema after migrations 002, 003 and 004
- [ ] 1.2 Update `db/purge_place_coords.sql` to clear only Google-sourced coordinates, and verify a 31-day-old Google pair is cleared while a 90-day-old Overture pair is kept
- [ ] 1.3 Add the `place-suggestions` delta for its loader requirement (Google place ID becomes a provider reference) now that it is archived, and verify `openspec validate open-place-matching --strict` passes

## 2. City areas

- [ ] 2.1 Write the one-off city-area script that reads Overture division areas and produces `db/seed_city_areas.sql`, and verify every city in `seed_cities.sql` has a box, listing any entered by hand

## 3. Matcher and loaders

- [ ] 3.1 Add the Overture stage to `db/match_places.py` (normalised names, category map, city box, confident rule), and verify on the 15-place spike sample that Shree Rameshwaram Idli and the Hawa Mahal hotel are not confident while Trupti Refreshment and Musaafer are
- [ ] 3.2 Make the Google stage run only for places without a confident Overture candidate, and verify with the mocked test that the dry run counts only those places
- [ ] 3.3 Update `db/load_mentions.py` and `db/load_suggestions.py` to read `refs` (and the old `google_place_id` key), find places by any reference, and stop on a reference owned by another place; verify with synthetic files in a throwaway schema, including reloading every existing `db/mentions/*.json` and `db/suggestions/*.json` with unchanged counts
- [ ] 3.4 Document the two Python environments, the matcher stages and Overture attribution in `db/README.md`, and verify the documented commands run as written

## 4. Staging

- [ ] 4.1 After Ankit approves, apply `004_place_refs.sql` and `seed_city_areas.sql` to staging, and verify place, mention, stop and suggestion counts are unchanged and every place has at least one reference

## 5. Backfill

- [ ] 5.1 Write `db/backfill_overture.py` (dry run by default), run the dry run on staging and share the confident and unmatched counts with Ankit; verify a second dry run gives the same result
- [ ] 5.2 After Ankit approves, run the backfill, and verify the confident places gained an Overture reference and permanent coordinates, no place lost its Google reference, and `checks.sql` passes

## Workflow follow-up

- Archive this change after Ankit has reviewed the backfill.
- Consider a later change for the monthly Overture refresh and for OpenStreetMap as a third provider.
