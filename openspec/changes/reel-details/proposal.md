# Proposal

## Why

The trip site tells people a place exists, but not what to order, when to go or what to watch out for. Ankit's other agent has now watched all 333 saved trip reels and written down, for each place shown, the dishes or things to try, tips, price, hours, area and a confidence level. It also found about 185 trip-city places that never made it onto the site. Using that file makes every card more useful on the day and fills the gaps.

## What Changes

- **"Try" and "Good to know" on place cards.** Each place's mentions get short reel details: what to try, tips, price and hours. Cards show a "Try: ..." line; opening a place shows a "Good to know" section with tips, price and hours, labelled as coming from a reel.
- **Search by dish.** Searching the site also matches what to try, so "kachori" or "matcha" finds the places that serve it.
- **New places from the reels.** High and medium confidence places in Mumbai, Vadodara and Jaipur that are not on the site yet (roughly 100 after dropping unnamed stalls and low confidence) go through the normal path: review, Google place ID matching in capped batches, load as mentions of the reel that shows them, publish. They appear as Ankit's saves with their reel links, not as suggestions.
- **Missing areas filled.** Places with no area get one from what their reel says or shows, through a reviewed area file.
- **Name fixes.** The agent's corrections (for example "Robert hotel" is Rawat Mishthan Bhandar) are applied in review, never automatically.
- Low confidence details, unnamed stalls, places outside the five trip cities and the agent's free-text notes are left out. Places outside the trip (for example the US highway dhabas) stay in the private export for the highway finder later.

## Capabilities

### New Capabilities

- `place-details`: practical details from saved reels (what to try, tips, price, hours) recorded per mention after review, rolled up per place, shown on the trip site and searchable.

### Modified Capabilities

- `saved-places`: area backfills may also come from what a place's own saved reel says or shows (source `reel`), still reviewed and never from Google.

## Impact

- Database: migration `db/004_place_details.sql` adds four optional, length-limited text columns to `mentions` and a per-place roll-up view. No data is removed.
- Scripts: a new `db/reel_details.py` turns the agent's file into reviewed files; `db/load_mentions.py` stores the new detail fields; `db/load_areas.py` accepts the `reel` source; `db/publish_site.py` exports the details.
- Site: `site/app.js` and `site/index.html` (Try line, Good to know section, search).
- Google: one Text Search per new place, in batches Ankit approves; only place IDs are stored, as today.
- Privacy: the agent's file (with full captions) stays in the git-ignored `exports/` folder. Only short details go into the database and the site.
- Cost: none beyond Google Text Search calls within the free monthly quota.
