-- Seed: Columbus → Chicago (I-70 west to Indianapolis, I-65 north to Gary/Chicago)
-- Run after dhaba_schema.sql. Exits are NOT hand-entered here: seed_candidates.py
-- loads them from OpenStreetMap so exit numbers and pins are real.

-- Review queue for Places results. Temporary by design: Google allows caching
-- lat/lng for up to 30 days, so purge anything not promoted within that window.
CREATE TABLE IF NOT EXISTS candidates (
  google_place_id  TEXT PRIMARY KEY,
  exit_id          INT NOT NULL REFERENCES exits(id),
  query            TEXT NOT NULL,
  display_name     TEXT,
  lat              NUMERIC(9,6),
  lng              NUMERIC(9,6),
  types            TEXT[],
  straight_km      NUMERIC(5,1),            -- crow-flies distance to the exit
  fetched_at       TIMESTAMPTZ NOT NULL DEFAULT now(),
  review           TEXT NOT NULL DEFAULT 'pending'
                   CHECK (review IN ('pending','promoted','rejected'))
);
-- Housekeeping, run weekly:
-- DELETE FROM candidates WHERE review <> 'promoted' AND fetched_at < now() - INTERVAL '30 days';

INSERT INTO corridors (code, country) VALUES
  ('I-70', 'US'),
  ('I-65', 'US')
ON CONFLICT (code) DO NOTHING;

-- Mile ranges are the exit-number ranges the loader keeps (Ohio and Indiana
-- number exits by mile). Columbus end starts at the I-270 west-side interchange.
INSERT INTO segments (corridor_id, name, start_label, end_label, start_mile, end_mile, region) VALUES
  ((SELECT id FROM corridors WHERE code='I-70'), 'I-70 Ohio: Indiana line–Columbus',
     'Indiana line', 'Columbus (I-270 west)', 0, 94, 'OH'),
  ((SELECT id FROM corridors WHERE code='I-70'), 'I-70 Indiana: Indianapolis–Ohio line',
     'Indianapolis (I-65)', 'Ohio line', 83, 157, 'IN'),
  ((SELECT id FROM corridors WHERE code='I-65'), 'I-65 Indiana: Indianapolis–Gary',
     'Indianapolis (I-70)', 'Gary (I-90)', 111, 263, 'IN');

INSERT INTO trips (name) VALUES ('Columbus → Chicago via I-70/I-65')
ON CONFLICT (name) DO NOTHING;

-- Westbound on I-70 means mile markers decrease, so those segments are reversed.
INSERT INTO trip_segments (trip_id, seq, segment_id, reversed) VALUES
  ((SELECT id FROM trips WHERE name='Columbus → Chicago via I-70/I-65'), 1,
   (SELECT id FROM segments WHERE name='I-70 Ohio: Indiana line–Columbus'), TRUE),
  ((SELECT id FROM trips WHERE name='Columbus → Chicago via I-70/I-65'), 2,
   (SELECT id FROM segments WHERE name='I-70 Indiana: Indianapolis–Ohio line'), TRUE),
  ((SELECT id FROM trips WHERE name='Columbus → Chicago via I-70/I-65'), 3,
   (SELECT id FROM segments WHERE name='I-65 Indiana: Indianapolis–Gary'), FALSE);
