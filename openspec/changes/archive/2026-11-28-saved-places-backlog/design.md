# Design

## Context

See proposal.md for why. Staging already has 908 posts, 63 collections, 9 cities and the Jaipur places (`saved-places-model`, archived). `load_mentions.py` loads a reviewed mentions file and refuses posts outside marked collections and cities that do not exist. `seed_candidates.py` already calls Places API (New) Text Search with the key in SSM. The 16 place collections hold 220 posts not yet given mentions: Travel 98, Food India 74, Food India New 43, Surat 20, Vadodara food list 12, Rajkot 10, Mumbai food 7, Kids travel 6, Food in ny 5, Food NJ 4, Toronto 3, Food — outside India 3, Order India food 2, Food Canada 1, Michelin stars 1, Safari and travel in Africa 1 (a post can be in several).

## Goals / Non-Goals

**Goals:**
- Every one of the 220 posts gets reviewed mentions, even if only `noplace`.
- Google cost is known and approved before any call.

**Non-Goals:**
- Unattended or repeatable extraction (a later change, once new saves arrive through a share sheet).
- Watching videos; posts without a place in the caption stay `noplace`.

## Decisions

- **Extraction by Claude in session, in batches.** Batches follow collections: (1) Gujarat cities: Surat, Vadodara food list, Rajkot; (2) Food India and Food India New; (3) Travel and Kids travel; (4) the rest (Mumbai, US, Canada, outside India, Michelin, Safari, Order India food). Small, single-city batches first prove the flow before the large mixed ones. A post already in an earlier batch is skipped later, so each post has its mentions in exactly one file (the loader replaces a post's mentions, so a post in two files would flip-flop).
- **Draft, then match, then final file.** For each batch Claude writes `db/mentions/<batch>.draft.json`: the mentions file format with `status: "draft"` for places that need a Google ID, plus `unmatched` (named but no hope of matching, such as a street cart) and `noplace` with a short hint. `db/match_places.py` reads the draft and, for each draft place, runs one Text Search for `"<name>, <city>, <country>"`. It writes a review sheet to a path given on the command line (outside the repo, in the session scratchpad), listing the top 3 results with display name, address and business status. Claude and Ankit choose per place: `matched` (clear), `verify` (likely), or `unmatched`. The final `db/mentions/<batch>.json` keeps only the chosen place ID. The review sheet is deleted after the batch is loaded.
- **Field mask** `places.id,places.displayName,places.formattedAddress,places.businessStatus`, `pageSize` 3. Display name and address are needed to judge a match by eye; they live only in the review sheet, never the repo or database, in line with the place rule in `specs/saved-places`.
- **Cost gate.** `match_places.py --dry-run` prints the number of planned calls. Before the first real call, check current Places API (New) Text Search pricing for this field mask in Google's pricing page and give Ankit a count and cost estimate. `--max-calls` defaults to 100. The existing Google Cloud quota (500 Text Search requests per day) is a second limit.
- **Cities.** Draft places name a city in plain text. Before loading a batch, any city that `find_city` does not know is listed for Ankit, then added to `seed_cities.sql` (with aliases such as Baroda) and applied, because the loader never creates cities.
- **Marking collections.** A batch's collections are marked for extraction just before its file is loaded, with an `UPDATE collections SET extract = true` run through a one-line SQL file, so the loader's gate keeps working batch by batch.

## Risks / Trade-offs

- [Wrong Google match for common names like "Sharma Chaat"] → Every match is reviewed with name and address; doubtful ones are `verify`, and city is part of the query.
- [Captions name a place only in the video] → `noplace` with a hint; counted per batch so the gap is visible.
- [Long session context from 220 captions] → Batches are small; drafts are written to files as each batch finishes.
- [Places cost] → Dry run plus Ankit's approval before calls; call cap; daily quota.

## Migration Plan

No schema change. Per batch: draft, dry run, approval, match, review, cities, mark, load, verify with `saved_places_in`. Rollback for a batch: delete its posts' mentions (`DELETE FROM mentions WHERE post_id IN (...)`) and unmark its collections; places with no remaining mentions are harmless and can be deleted the same way.
