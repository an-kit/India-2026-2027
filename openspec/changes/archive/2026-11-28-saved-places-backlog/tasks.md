# Tasks

## 1. Matching script

- [x] 1.1 Write `db/match_places.py` (reads a draft mentions file, one Text Search per `draft` place with the field mask and page size from design.md, `--dry-run`, `--max-calls` default 100, review sheet written only to a path given on the command line), and verify with a mocked Places call that a 40-place draft reports 40 calls in dry run with zero requests, and stops after 10 with `--max-calls 10`
- [x] 1.2 Document drafting, matching, review and loading in `db/README.md`, and verify the documented dry-run command runs as written on a small draft

## 2. Cost gate

- [x] 2.1 Check current Google Places API (New) Text Search pricing for the chosen field mask, run `--dry-run` over every batch's draft as it is written, and give Ankit a total call count and cost estimate; verify by Ankit's explicit approval before the first real call

## 3. Batch 1: Surat, Vadodara food list, Rajkot

- [x] 3.1 Draft `db/mentions/gujarat.draft.json` from the batch's captions, and verify every post in the three collections appears exactly once
- [x] 3.2 Run the matcher, review matches with Ankit, and write `db/mentions/gujarat.json` with only place IDs; verify no Google display names or addresses are in the file
- [x] 3.3 Add any new cities to `seed_cities.sql` after Ankit confirms them and apply it, mark the three collections for extraction, load the file, and verify `saved_places_in` for Surat, Vadodara and Rajkot lists the matched and verify places

## 4. Batch 2: Food India, Food India New

- [x] 4.1 Draft `db/mentions/food-india.draft.json`, skipping posts already in batch 1, and verify every remaining post in the two collections appears exactly once
- [x] 4.2 Match, review with Ankit, and write `db/mentions/food-india.json` with only place IDs; verify no Google display names or addresses are in the file
- [x] 4.3 Add confirmed new cities, mark the two collections, load the file, and verify `saved_places_in` returns places for each city in the batch

## 5. Batch 3: Travel, Kids travel

- [x] 5.1 Draft `db/mentions/travel.draft.json`, skipping posts already in earlier batches, and verify every remaining post appears exactly once
- [x] 5.2 Match, review with Ankit, and write `db/mentions/travel.json` with only place IDs; verify no Google display names or addresses are in the file
- [x] 5.3 Add confirmed new cities, mark the two collections, load the file, and verify `saved_places_in` returns places for each city in the batch

## 6. Batch 4: remaining place collections

- [x] 6.1 Draft `db/mentions/other.draft.json` for Mumbai food, Food in ny, Food NJ, Toronto, Food Canada, Food — outside India, Michelin stars, Safari and travel in Africa and Order India food, skipping posts already done, and verify every remaining post appears exactly once
- [x] 6.2 Match, review with Ankit, and write `db/mentions/other.json` with only place IDs; verify no Google display names or addresses are in the file
- [x] 6.3 Add confirmed new cities, mark the collections, load the file, and verify `saved_places_in` returns places for each city in the batch

## 7. Integration check

- [x] 7.1 Verify on staging that all 220 posts in the 16 collections have at least one mention, report counts by status and the number of `noplace` posts, confirm `checks.sql` still passes with rollback, and delete the review sheets

## Workflow follow-up

- Archive this change after Ankit has reviewed the loaded places.
- Consider a change for storing prices and hours from captions, and one for unattended extraction of new saves.
