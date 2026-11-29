-- Weekly housekeeping: Google allows caching place coordinates for up to 30 days.
-- Clear coordinates fetched longer ago than that; the place itself is kept and
-- its coordinates are fetched again when the app next needs a pin.
UPDATE places
SET lat = NULL, lng = NULL, coords_fetched_at = NULL
WHERE coords_fetched_at < now() - INTERVAL '30 days';
