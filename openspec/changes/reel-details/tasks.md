## 1. Data model

- [x] 1.1 Write `db/004_place_details.sql` (four optional length-limited detail columns on `mentions`, empty stored as NULL, and the `place_details` roll-up view), apply it to a test schema, and verify existing mentions are unchanged and the length checks refuse an over-long value
- [x] 1.2 Teach `db/load_mentions.py` the four optional detail fields with the same limits, with tests showing old files load unchanged and an over-long tip refuses the whole file
- [x] 1.3 Add the `reel` source to `db/load_areas.py`, with a test
- [x] 1.4 After Ankit approves, apply `004_place_details.sql` to staging and verify the mention count is unchanged

## 2. Builder and review

- [x] 2.1 Copy the agent's file into the git-ignored `exports/` folder and confirm git does not see it
- [x] 2.2 Write `db/reel_details.py build` (details file, new-places draft, reel area files, review sheet in the scratchpad) with tests for: only high and medium confidence, unnamed places dropped, places outside the trip cities dropped, every current mention of a post kept in the output, corrections listed in the review sheet
- [x] 2.3 Run the builder, show Ankit the review summary (counts per city, sample Try lines, corrections, dropped places), and apply his edits

## 3. Phase 1: details on existing places

- [x] 3.1 Dry-run, then load `db/mentions/reels-details.json` and the reel area files on staging; verify no post lost a mention and report how many places gained details and areas
- [x] 3.2 Add the `d` details to `db/publish_site.py` and run it with `--dry-run`
- [x] 3.3 Add the Try line, the Good to know section with the "from a reel" note, and dish search to `site/app.js` and `site/index.html`; verify in a local preview on a phone-sized screen in light and dark, including a place with no details and a search for "kachori"
- [x] 3.4 After Ankit approves, publish (from a branch with every live feature) and check the live site

## 4. Phase 2: new places

- [x] 4.1 Run `db/match_places.py --dry-run` on `reels-new.draft.json` and tell Ankit the number of Google calls
- [x] 4.2 For each batch Ankit approves (at most 100 calls), match, review the proposed place IDs with him, write the reviewed mentions file and delete the review sheet
- [x] 4.3 Load the reviewed file on staging, verify no post lost a mention, then publish and check the new places show under their city with reel links and details

## 5. Wrap up

- [x] 5.1 Document the reel details flow in `infra/README.md` (how to rebuild from a new export, review, load, publish) and run `openspec validate reel-details --strict`
