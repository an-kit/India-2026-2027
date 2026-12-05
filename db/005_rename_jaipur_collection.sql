-- The Instagram collection "Jaipir" was renamed "Jaipur" (export of 2026-12-05).
-- Rename it in place so its posts, links and extract flag carry over, before
-- importing the new export (the importer matches collections by name and would
-- otherwise create a second, unflagged "Jaipur" collection).
-- Safe to re-run: does nothing once "Jaipur" exists.
UPDATE collections SET name = 'Jaipur'
WHERE source = 'instagram' AND name = 'Jaipir'
  AND NOT EXISTS (SELECT 1 FROM collections WHERE source = 'instagram' AND name = 'Jaipur');
