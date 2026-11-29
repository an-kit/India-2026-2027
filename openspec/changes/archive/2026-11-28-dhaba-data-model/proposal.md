# Proposal

## Why

The original `dhaba_schema.sql` was lost (the handoff zip contained only `seed_columbus_chicago.sql` and `seed_candidates.py`). The Aurora staging cluster `dhaba-staging` is running and empty, and the seed files cannot run without the tables they reference. **This change is a reconstruction**, not new design: it must stay consistent with the two seed files and the decisions in `dhaba-handoff.md`, and it must be reviewed by the user before being applied to `dhaba-staging`.

## What Changes

- Define the road-network tables: `corridors`, `segments`, `exits`, `trips`, `trip_segments`.
- Define the curated-stop tables: `stops`, `stop_exits`, `verifications`, plus the `trip_stops` view.
- Adopt the `candidates` review table exactly as already written in `seed_columbus_chicago.sql` (30-day purge unless promoted).
- Store only `google_place_id` permanently from Google; live hours and ratings are fetched on tap and never stored.
- Country-aware from day one (US and Canada): distances stored in miles, displayed in km for Canada; price level 1 to 3 instead of currency.
- Column names, unique constraints and `ON CONFLICT` targets match what the seed SQL and `seed_candidates.py` use.

## Capabilities

### New Capabilities
- `road-network`: corridors, segments, exits and trips as reusable road segments linked into trips, with direction handling.
- `stop-catalog`: curated stops, their category labels and attributes, links to exits, verification freshness, the Places candidate review queue and its retention rule.

### Modified Capabilities
<!-- none: no existing specs -->

## Impact

- New SQL migration file `dhaba_schema.sql` (recreated) applied to the `dhaba-staging` Aurora PostgreSQL 17 cluster in us-east-2, followed by `seed_columbus_chicago.sql`.
- `seed_candidates.py` depends on the table and column names defined here. It also needs a connection change (IAM auth tokens instead of a `DATABASE_URL` password), which is out of scope for this change.
- Production is out of scope and needs separate explicit approval.
