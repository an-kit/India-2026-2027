-- Dhaba Finder schema (reconstructed; see openspec/changes/dhaba-data-model).
-- Apply before seed_columbus_chicago.sql. The seed file owns the `candidates` table.
-- Distances are stored in miles everywhere; km is a display concern.

-- Road network -------------------------------------------------------------

CREATE TABLE corridors (
  id       INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  code     TEXT NOT NULL UNIQUE,                       -- e.g. 'I-70', 'ON-401'
  country  TEXT NOT NULL CHECK (country IN ('US','CA'))
);

CREATE TABLE segments (
  id           INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  corridor_id  INT NOT NULL REFERENCES corridors(id),
  name         TEXT NOT NULL UNIQUE,
  start_label  TEXT NOT NULL,
  end_label    TEXT NOT NULL,
  start_mile   INT NOT NULL,                           -- exit-number range kept by the loader
  end_mile     INT NOT NULL,
  region       TEXT NOT NULL,                          -- state or province code
  CHECK (start_mile <= end_mile)
);

CREATE TABLE exits (
  id           INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  segment_id   INT NOT NULL REFERENCES segments(id),
  exit_number  TEXT NOT NULL,                          -- '52', '49B'
  mile_marker  INT NOT NULL,                           -- numeric part, for range and order
  lat          NUMERIC(9,6) NOT NULL,
  lng          NUMERIC(9,6) NOT NULL,
  UNIQUE (segment_id, exit_number)
);

CREATE TABLE trips (
  id    INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  name  TEXT NOT NULL UNIQUE
);

-- reversed = TRUE when the trip travels against increasing mile markers.
CREATE TABLE trip_segments (
  trip_id     INT NOT NULL REFERENCES trips(id) ON DELETE CASCADE,
  seq         INT NOT NULL,
  segment_id  INT NOT NULL REFERENCES segments(id),
  reversed    BOOLEAN NOT NULL DEFAULT FALSE,
  PRIMARY KEY (trip_id, seq)
);

-- Stop catalog -------------------------------------------------------------

-- Only google_place_id is kept from Google. No Google names, hours, ratings,
-- reviews, photos or coordinates are stored; those are fetched live on tap.
CREATE TABLE stops (
  id                INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  google_place_id   TEXT NOT NULL UNIQUE,
  nickname          TEXT,                              -- user-authored
  category          TEXT NOT NULL CHECK (category IN
                      ('dhaba_in_truck_stop','standalone_dhaba','highway_indian','counter')),
  country           TEXT NOT NULL CHECK (country IN ('US','CA')),
  truck_rv_parking  BOOLEAN NOT NULL DEFAULT FALSE,
  open_late         BOOLEAN NOT NULL DEFAULT FALSE,
  thali             BOOLEAN NOT NULL DEFAULT FALSE,
  veg_only          BOOLEAN NOT NULL DEFAULT FALSE,
  chai              BOOLEAN NOT NULL DEFAULT FALSE,
  languages         TEXT[] NOT NULL DEFAULT '{}',
  price_level       SMALLINT CHECK (price_level BETWEEN 1 AND 3),   -- NULL = unknown
  note              TEXT,                              -- user-authored
  created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE stop_exits (
  stop_id  INT NOT NULL REFERENCES stops(id) ON DELETE CASCADE,
  exit_id  INT NOT NULL REFERENCES exits(id) ON DELETE CASCADE,
  PRIMARY KEY (stop_id, exit_id)
);

CREATE TABLE verifications (
  id           INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  stop_id      INT NOT NULL REFERENCES stops(id) ON DELETE CASCADE,
  verified_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  result       TEXT NOT NULL CHECK (result IN ('open','closed')),
  note         TEXT
);
CREATE INDEX verifications_stop_idx ON verifications (stop_id, verified_at DESC);

-- Latest open confirmation per stop; NULL when never confirmed open.
CREATE VIEW stop_freshness AS
SELECT s.id AS stop_id,
       max(v.verified_at) FILTER (WHERE v.result = 'open') AS last_confirmed_open
FROM stops s
LEFT JOIN verifications v ON v.stop_id = s.id
GROUP BY s.id;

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
       s.nickname,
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
LEFT JOIN stop_freshness f ON f.stop_id = s.id;
