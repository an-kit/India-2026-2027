-- Weekly housekeeping: Google allows caching Places data for up to 30 days,
-- so drop any candidate that was not promoted within that window.
DELETE FROM candidates
WHERE review <> 'promoted'
  AND fetched_at < now() - INTERVAL '30 days';
