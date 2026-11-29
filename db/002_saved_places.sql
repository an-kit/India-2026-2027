-- Migration 002: shared places, cities and saved posts (openspec change saved-places-model).
-- Apply after dhaba_schema.sql and seed_columbus_chicago.sql:
--   python db/apply.py db/002_saved_places.sql
-- Highway stops become a profile of a place. The old stop tables are dropped and
-- recreated, so this aborts if they hold any rows.

DO $$
BEGIN
  IF EXISTS (SELECT 1 FROM stops) OR EXISTS (SELECT 1 FROM verifications) THEN
    RAISE EXCEPTION '002_saved_places: stops or verifications has rows; refusing to drop them';
  END IF;
END $$;

DROP VIEW trip_stops;
DROP VIEW stop_freshness;
DROP TABLE verifications;
DROP TABLE stop_exits;
DROP TABLE stops;

-- Cities ----------------------------------------------------------------------
CREATE TABLE cities (
  id       INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name     TEXT NOT NULL CHECK (btrim(name) <> ''),
  country  CHAR(2) NOT NULL CHECK (country ~ '^[A-Z]{2}$'),   -- ISO 3166-1 alpha-2
  aliases  TEXT[] NOT NULL DEFAULT '{}'                        -- 'Baroda' for Vadodara
);
CREATE UNIQUE INDEX cities_country_name_uq ON cities (country, lower(name));

-- Cities whose name or any alias matches, ignoring case. Aliases are not unique
-- across cities, so pass a country when that matters.
CREATE FUNCTION find_city(city_name TEXT, city_country TEXT DEFAULT NULL)
RETURNS SETOF cities
LANGUAGE sql STABLE AS $$
  SELECT c.* FROM cities c
  WHERE (lower(c.name) = lower(btrim(city_name))
         OR lower(btrim(city_name)) = ANY (SELECT lower(a) FROM unnest(c.aliases) a))
    AND (city_country IS NULL OR c.country = upper(city_country))
  ORDER BY c.id
$$;

-- Places (shared by saved places and highway stops) ---------------------------
-- From Google only the place ID is permanent; lat/lng are a cache of at most
-- 30 days (see purge_place_coords.sql). name is the name as saved, not Google's.
CREATE TABLE places (
  id                 INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  google_place_id    TEXT NOT NULL UNIQUE,
  name               TEXT NOT NULL CHECK (btrim(name) <> ''),
  type               TEXT NOT NULL CHECK (type IN ('food','cafe','sight','shopping','experience')),
  city_id            INT NOT NULL REFERENCES cities(id),
  area               TEXT,                               -- free text, e.g. 'Old City'
  nickname           TEXT,                               -- user-authored
  note               TEXT,                               -- user-authored
  lat                NUMERIC(9,6),
  lng                NUMERIC(9,6),
  coords_fetched_at  TIMESTAMPTZ,
  created_at         TIMESTAMPTZ NOT NULL DEFAULT now(),
  CONSTRAINT places_coords_together CHECK (
    (lat IS NULL AND lng IS NULL AND coords_fetched_at IS NULL)
    OR (lat IS NOT NULL AND lng IS NOT NULL AND coords_fetched_at IS NOT NULL))
);
CREATE INDEX places_city_idx ON places (city_id);

-- Highway profile of a place --------------------------------------------------
CREATE TABLE stops (
  id                INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  place_id          INT NOT NULL UNIQUE REFERENCES places(id) ON DELETE CASCADE,
  category          TEXT NOT NULL CHECK (category IN
                      ('dhaba_in_truck_stop','standalone_dhaba','highway_indian','counter')),
  truck_rv_parking  BOOLEAN NOT NULL DEFAULT FALSE,
  open_late         BOOLEAN NOT NULL DEFAULT FALSE,
  thali             BOOLEAN NOT NULL DEFAULT FALSE,
  veg_only          BOOLEAN NOT NULL DEFAULT FALSE,
  chai              BOOLEAN NOT NULL DEFAULT FALSE,
  languages         TEXT[] NOT NULL DEFAULT '{}',
  price_level       SMALLINT CHECK (price_level BETWEEN 1 AND 3),   -- NULL = unknown
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE stop_exits (
  stop_id  INT NOT NULL REFERENCES stops(id) ON DELETE CASCADE,
  exit_id  INT NOT NULL REFERENCES exits(id) ON DELETE CASCADE,
  PRIMARY KEY (stop_id, exit_id)
);

-- Open/closed checks belong to the place, so saved places can be verified too.
CREATE TABLE verifications (
  id           INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  place_id     INT NOT NULL REFERENCES places(id) ON DELETE CASCADE,
  verified_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  result       TEXT NOT NULL CHECK (result IN ('open','closed')),
  note         TEXT
);
CREATE INDEX verifications_place_idx ON verifications (place_id, verified_at DESC);

-- Latest open confirmation per place; NULL when never confirmed open.
CREATE VIEW place_freshness AS
SELECT p.id AS place_id,
       max(v.verified_at) FILTER (WHERE v.result = 'open') AS last_confirmed_open
FROM places p
LEFT JOIN verifications v ON v.place_id = p.id
GROUP BY p.id;

-- Each trip's stops in travel order. Order by trip_id, travel_order.
CREATE VIEW trip_stops AS
SELECT t.id   AS trip_id,
       t.name AS trip_name,
       ts.seq,
       ts.reversed,
       e.id   AS exit_id,
       e.exit_number,
       e.mile_marker,
       s.id   AS stop_id,
       p.id   AS place_id,
       p.nickname,
       s.category,
       f.last_confirmed_open,
       row_number() OVER (
         PARTITION BY t.id
         ORDER BY ts.seq,
                  CASE WHEN ts.reversed THEN -e.mile_marker ELSE e.mile_marker END,
                  e.exit_number,
                  s.id
       ) AS travel_order
FROM trips t
JOIN trip_segments ts ON ts.trip_id = t.id
JOIN exits e          ON e.segment_id = ts.segment_id
JOIN stop_exits se    ON se.exit_id = e.id
JOIN stops s          ON s.id = se.stop_id
JOIN places p         ON p.id = s.place_id
LEFT JOIN place_freshness f ON f.place_id = p.id;

-- What was saved --------------------------------------------------------------
CREATE TABLE collections (
  id       INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source   TEXT NOT NULL CHECK (source IN ('instagram','facebook')),
  name     TEXT NOT NULL,
  extract  BOOLEAN NOT NULL DEFAULT FALSE,               -- marked for place extraction
  -- Stored already normalised: trimmed, internal whitespace collapsed.
  CONSTRAINT collections_name_normalised CHECK (
    name <> '' AND name = btrim(regexp_replace(name, '\s+', ' ', 'g'))),
  UNIQUE (source, name)
);

CREATE TABLE posts (
  id           INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  source       TEXT NOT NULL CHECK (source IN ('instagram','facebook')),
  media_id     TEXT NOT NULL,
  url          TEXT NOT NULL,
  creator      TEXT,
  post_type    TEXT,
  caption      TEXT,
  posted_at    TIMESTAMPTZ,
  imported_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE (source, media_id)
);

CREATE TABLE post_collections (
  post_id        INT NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  collection_id  INT NOT NULL REFERENCES collections(id) ON DELETE CASCADE,
  PRIMARY KEY (post_id, collection_id)
);

-- A place a post names. matched/verify link a place; unmatched keeps the name
-- as written; noplace keeps only a caption hint.
CREATE TABLE mentions (
  id               INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  post_id          INT NOT NULL REFERENCES posts(id) ON DELETE CASCADE,
  place_id         INT REFERENCES places(id) ON DELETE CASCADE,
  status           TEXT NOT NULL CHECK (status IN ('matched','verify','unmatched','noplace')),
  name_as_written  TEXT,
  known_for        TEXT,
  hint             TEXT,
  CONSTRAINT mentions_status_shape CHECK (
    (status IN ('matched','verify') AND place_id IS NOT NULL)
    OR (status = 'unmatched' AND place_id IS NULL AND btrim(coalesce(name_as_written, '')) <> '')
    OR (status = 'noplace' AND place_id IS NULL)),
  UNIQUE (post_id, place_id)            -- NULLs are distinct: many unmatched per post is fine
);
CREATE INDEX mentions_place_idx ON mentions (place_id);

-- Per place: distinct known-for values and how many posts name it.
CREATE VIEW place_known_for AS
SELECT m.place_id,
       coalesce(array_agg(DISTINCT btrim(m.known_for) ORDER BY btrim(m.known_for))
                  FILTER (WHERE btrim(coalesce(m.known_for, '')) <> ''),
                '{}') AS known_for,
       count(DISTINCT m.post_id) AS post_count
FROM mentions m
WHERE m.status IN ('matched','verify')
GROUP BY m.place_id;

-- Saved places in a city (name or alias). Highway-only places are excluded
-- because they have no matched or verify mention.
CREATE FUNCTION saved_places_in(city_name TEXT, city_country TEXT DEFAULT NULL)
RETURNS TABLE (place_id INT, name TEXT, type TEXT, area TEXT, city TEXT, country CHAR(2),
               known_for TEXT[], post_count BIGINT, posts JSONB)
LANGUAGE sql STABLE AS $$
  SELECT p.id, p.name, p.type, p.area, c.name, c.country,
         k.known_for, k.post_count,
         (SELECT jsonb_agg(jsonb_build_object('url', po.url, 'creator', po.creator)
                           ORDER BY po.posted_at DESC NULLS LAST, po.id)
            FROM posts po
           WHERE po.id IN (SELECT m.post_id FROM mentions m
                            WHERE m.place_id = p.id AND m.status IN ('matched','verify')))
  FROM find_city(city_name, city_country) c
  JOIN places p          ON p.city_id = c.id
  JOIN place_known_for k ON k.place_id = p.id
  ORDER BY k.post_count DESC, p.name
$$;
