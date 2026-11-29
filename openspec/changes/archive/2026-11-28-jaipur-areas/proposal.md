# Proposal

## Why

On the trip site, Jaipur reads worse than Mumbai and Vadodara: only 23 of its 60 places show an area, and all 23 say just "Old City". Jaipur was loaded from the early pilot page, which recorded only whether a place was in the Old City; Mumbai (83% with areas) and Vadodara (77%) were extracted later with real neighbourhood names. Friends planning a day in Jaipur can't tell what is near what.

## What Changes

- Add a reviewed area file for Jaipur (`db/areas/jaipur.json`) that gives each place a specific area and records where the area came from: the place's own reel captions, a well-known landmark location, or open map data (Overture Maps).
- Add a loader (`db/load_areas.py`) that applies a reviewed area file to `places.area` in one transaction, only for places that exist, and prints counts only.
- Replace the plain "Old City" with the specific bazaar or quarter where a source gives one (for example "Chandpole, Old City"), keeping "Old City" as the fallback.
- Fill the 18 sights from their well-known locations (Amer, Amer Road, Jawahar Circle, Ram Niwas Garden...), listed for Ankit to check before loading.
- For places still without an area, look up open map data (the Overture approach tested in `open-place-matching`) and keep only areas Ankit accepts.
- Re-publish the site so Jaipur shows the new areas.
- Never take areas from Google: only the Google place ID may be stored.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `saved-places`: adds a requirement that area backfills come from a reviewed file with a recorded source per place, and never from Google content.

## Impact

- New: `db/areas/jaipur.json` (draft first, reviewed), `db/load_areas.py`.
- Data: `places.area` updated for Jaipur places in staging; no schema change (area is optional free text).
- Site: republish with `db/publish_site.py`; no page code change.
- Depends on `open-place-matching` only for the last pass (Overture lookups); the caption and landmark passes don't.
