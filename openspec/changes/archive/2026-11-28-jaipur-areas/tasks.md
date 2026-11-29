## 1. Draft and review

- [x] 1.1 Write `db/areas/jaipur.draft.json` with the caption pass (single-locality captions only) and the landmark pass for the 18 sights, each with its source, and verify every entry's Google place ID exists in Jaipur on staging
- [x] 1.2 Look up the places still without an area in Overture Maps and add only areas found in their address text, marked source `overture`; verify the count of places left without an area
- [x] 1.3 Ankit reviews the draft; save the accepted entries as `db/areas/jaipur.json`

## 2. Loader

- [x] 2.1 Write `db/load_areas.py` (validate sources, never Google; update `places.area` by place ID within the city in one transaction; counts only; `--dry-run`) with tests for the four spec scenarios, and verify the tests pass
- [x] 2.2 Dry-run against staging and verify the counts match the reviewed file

## 3. Apply and publish

- [x] 3.1 After Ankit approves, apply `db/areas/jaipur.json` to staging and verify Jaipur's area coverage and that no other city changed
- [x] 3.2 Publish the site with `db/publish_site.py` and verify Jaipur cards show the new areas on https://india26.an-kit.it.com
