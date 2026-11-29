-- Migration 003: place suggestions (openspec change place-suggestions).
-- Apply after 002_saved_places.sql:
--   python db/apply.py db/003_place_suggestions.sql
-- Places suggested from research, kept apart from the user's saves.

CREATE TABLE suggestions (
  id            INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  place_id      INT NOT NULL UNIQUE REFERENCES places(id) ON DELETE CASCADE,
  reason        TEXT NOT NULL CHECK (btrim(reason) <> ''),
  sources       TEXT[] NOT NULL CHECK (cardinality(sources) >= 1),   -- where it was recommended
  suggested_by  TEXT NOT NULL DEFAULT 'claude',
  status        TEXT NOT NULL DEFAULT 'suggested' CHECK (status IN ('suggested','dismissed')),
  match_status  TEXT NOT NULL CHECK (match_status IN ('matched','verify')),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Active suggestions in a city (name or alias), flagging places the user also saved.
-- saved_places_in is unchanged, so a suggestion never counts as a save.
CREATE FUNCTION suggested_places_in(city_name TEXT, city_country TEXT DEFAULT NULL)
RETURNS TABLE (place_id INT, name TEXT, type TEXT, area TEXT, city TEXT, country CHAR(2),
               reason TEXT, sources TEXT[], match_status TEXT, saved BOOLEAN)
LANGUAGE sql STABLE AS $$
  SELECT p.id, p.name, p.type, p.area, c.name, c.country,
         s.reason, s.sources, s.match_status,
         EXISTS (SELECT 1 FROM mentions m
                  WHERE m.place_id = p.id AND m.status IN ('matched','verify'))
  FROM find_city(city_name, city_country) c
  JOIN places p      ON p.city_id = c.id
  JOIN suggestions s ON s.place_id = p.id
  WHERE s.status = 'suggested'
  ORDER BY p.type, p.name
$$;
