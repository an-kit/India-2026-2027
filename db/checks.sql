-- Constraint and view checks for the road-network, stop-catalog, saved-places and
-- place-suggestions and place-details specs.
-- Run AFTER dhaba_schema.sql, seed_columbus_chicago.sql, 002_saved_places.sql,
-- 003_place_suggestions.sql and 004_place_details.sql, always with rollback:
--   python db/apply.py --rollback db/checks.sql
-- Any failed check raises 'CHECK FAILED: ...' and aborts the run.

CREATE FUNCTION pg_temp.expect_reject(stmt text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  BEGIN
    EXECUTE stmt;
  EXCEPTION
    WHEN check_violation OR unique_violation OR not_null_violation
         OR foreign_key_violation THEN
      RETURN;
  END;
  RAISE EXCEPTION 'CHECK FAILED: expected rejection: %', stmt;
END $$;

CREATE FUNCTION pg_temp.expect(ok boolean, what text) RETURNS void
LANGUAGE plpgsql AS $$
BEGIN
  IF ok IS NOT TRUE THEN
    RAISE EXCEPTION 'CHECK FAILED: %', what;
  END IF;
END $$;

-- road-network: corridors ---------------------------------------------------
INSERT INTO corridors (code, country) VALUES ('CHK-1', 'US');
INSERT INTO corridors (code, country) VALUES ('CHK-1', 'US') ON CONFLICT (code) DO NOTHING;
SELECT pg_temp.expect((SELECT count(*) FROM corridors WHERE code = 'CHK-1') = 1,
                      'corridor re-insert must not duplicate');
SELECT pg_temp.expect_reject($q$INSERT INTO corridors (code, country) VALUES ('CHK-MX', 'MX')$q$);

-- road-network: segments ----------------------------------------------------
INSERT INTO segments (corridor_id, name, start_label, end_label, start_mile, end_mile, region)
VALUES ((SELECT id FROM corridors WHERE code = 'CHK-1'), 'CHK segment', 'A', 'B', 0, 94, 'OH');
SELECT pg_temp.expect_reject($q$
  INSERT INTO segments (corridor_id, name, start_label, end_label, start_mile, end_mile, region)
  VALUES ((SELECT id FROM corridors WHERE code = 'CHK-1'), 'CHK segment', 'A', 'B', 0, 94, 'OH')$q$);

-- road-network: exits -------------------------------------------------------
INSERT INTO exits (segment_id, exit_number, mile_marker, lat, lng) VALUES
  ((SELECT id FROM segments WHERE name = 'CHK segment'), '52',  52, 39.9, -83.5),
  ((SELECT id FROM segments WHERE name = 'CHK segment'), '49B', 49, 39.9, -83.6);
INSERT INTO exits (segment_id, exit_number, mile_marker, lat, lng)
VALUES ((SELECT id FROM segments WHERE name = 'CHK segment'), '52', 52, 39.9, -83.5)
ON CONFLICT (segment_id, exit_number) DO NOTHING;
SELECT pg_temp.expect((SELECT count(*) FROM exits e JOIN segments s ON s.id = e.segment_id
                       WHERE s.name = 'CHK segment') = 2, 'exit re-insert must not duplicate');
SELECT pg_temp.expect((SELECT mile_marker FROM exits WHERE exit_number = '49B'
                       AND segment_id = (SELECT id FROM segments WHERE name = 'CHK segment')) = 49,
                      'lettered exit keeps text, mile 49');
SELECT pg_temp.expect_reject($q$
  INSERT INTO exits (segment_id, exit_number, mile_marker, lat, lng)
  VALUES ((SELECT id FROM segments WHERE name = 'CHK segment'), '52', 52, 39.9, -83.5)$q$);

-- road-network: miles only --------------------------------------------------
SELECT pg_temp.expect((SELECT count(*) FROM information_schema.columns
                       WHERE table_schema = current_schema()
                         AND table_name IN ('segments', 'exits')
                         AND column_name ~ '(^|_)km($|_)') = 0,
                      'no km columns for road distance');

-- road-network: trips -------------------------------------------------------
INSERT INTO trips (name) VALUES ('CHK trip west'), ('CHK trip east');
INSERT INTO trips (name) VALUES ('CHK trip west') ON CONFLICT (name) DO NOTHING;
SELECT pg_temp.expect((SELECT count(*) FROM trips WHERE name = 'CHK trip west') = 1,
                      'trip re-insert must not duplicate');
INSERT INTO trip_segments (trip_id, seq, segment_id, reversed) VALUES
  ((SELECT id FROM trips WHERE name = 'CHK trip west'), 1,
   (SELECT id FROM segments WHERE name = 'CHK segment'), TRUE),
  ((SELECT id FROM trips WHERE name = 'CHK trip east'), 1,
   (SELECT id FROM segments WHERE name = 'CHK segment'), FALSE);
SELECT pg_temp.expect_reject($q$
  INSERT INTO trip_segments (trip_id, seq, segment_id, reversed)
  VALUES ((SELECT id FROM trips WHERE name = 'CHK trip west'), 1,
          (SELECT id FROM segments WHERE name = 'CHK segment'), TRUE)$q$);

-- Seeded trip: westbound Ohio I-70 is reversed (skipped if seed not loaded).
SELECT pg_temp.expect(
  NOT EXISTS (SELECT 1 FROM trips WHERE name = 'Columbus → Chicago via I-70/I-65')
  OR (SELECT ts.reversed FROM trip_segments ts
        JOIN trips t ON t.id = ts.trip_id JOIN segments s ON s.id = ts.segment_id
       WHERE t.name = 'Columbus → Chicago via I-70/I-65'
         AND s.name = 'I-70 Ohio: Indiana line–Columbus'),
  'seeded westbound I-70 Ohio segment must be reversed');

-- Places used by the stop-catalog and saved-places checks --------------------
INSERT INTO cities (name, country, aliases) VALUES
  ('CHK City', 'US', '{CHK Alias}'),
  ('CHK Canada City', 'CA', '{}'),
  ('CHK Jaipur', 'IN', '{}');
INSERT INTO places (google_place_id, name, type, city_id)
SELECT v.pid, v.name, 'food', c.id
FROM (VALUES ('chk_place_a', 'CHK Dhaba A', 'CHK City'),
             ('chk_place_b', 'CHK Dhaba B', 'CHK City'),
             ('chk_place_ca', 'CHK Dhaba CA', 'CHK Canada City'),
             ('chk_place_saved', 'CHK Kachori', 'CHK Jaipur')) AS v(pid, name, city)
JOIN cities c ON c.name = v.city;

-- stop-catalog: stops are the highway profile of a place --------------------
INSERT INTO stops (place_id, category, price_level)
SELECT id, v.category, 2 FROM places
JOIN (VALUES ('chk_place_a', 'standalone_dhaba'), ('chk_place_ca', 'highway_indian')) AS v(pid, category)
  ON v.pid = places.google_place_id;
SELECT pg_temp.expect_reject($q$INSERT INTO stops (place_id, category)
                               SELECT id, 'counter' FROM places WHERE google_place_id = 'chk_place_a'$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO stops (place_id, category)
                               SELECT id, 'buffet' FROM places WHERE google_place_id = 'chk_place_b'$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO stops (place_id, category, price_level)
                               SELECT id, 'counter', 4 FROM places WHERE google_place_id = 'chk_place_b'$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO stops (place_id, category) VALUES (NULL, 'counter')$q$);
SELECT pg_temp.expect((SELECT count(*) FROM information_schema.columns
                       WHERE table_schema = current_schema() AND table_name IN ('stops', 'places')
                         AND column_name ~ '(rating|hour|review|photo|display_name|address|currency)') = 0,
                      'stops and places must not hold Google content or currency');
SELECT pg_temp.expect((SELECT count(*) FROM information_schema.columns
                       WHERE table_schema = current_schema() AND table_name = 'stops'
                         AND column_name ~ '(^lat|^lng|google_place_id|country)') = 0,
                      'stops take coordinates, place ID and country from the place');
SELECT pg_temp.expect((SELECT count(DISTINCT c.country) FROM stops s
                       JOIN places p ON p.id = s.place_id JOIN cities c ON c.id = p.city_id
                       WHERE p.google_place_id IN ('chk_place_a', 'chk_place_ca')) = 2
                      AND (SELECT count(*) FROM information_schema.columns
                           WHERE table_schema = current_schema() AND table_name = 'stops'
                             AND column_name = 'price_level') = 1,
                      'US and Canadian stops share the 1 to 3 price level');

-- stop-catalog: stop_exits and trip_stops -----------------------------------
INSERT INTO stop_exits (stop_id, exit_id)
SELECT s.id, e.id
FROM stops s JOIN places p ON p.id = s.place_id,
     exits e JOIN segments g ON g.id = e.segment_id
WHERE p.google_place_id = 'chk_place_a' AND g.name = 'CHK segment';
SELECT pg_temp.expect_reject($q$
  INSERT INTO stop_exits (stop_id, exit_id)
  SELECT s.id, e.id
  FROM stops s JOIN places p ON p.id = s.place_id,
       exits e JOIN segments g ON g.id = e.segment_id
  WHERE p.google_place_id = 'chk_place_a' AND g.name = 'CHK segment' AND e.exit_number = '52'$q$);

SELECT pg_temp.expect((SELECT mile_marker FROM trip_stops
                       WHERE trip_name = 'CHK trip west' AND travel_order = 1) = 52,
                      'reversed segment lists higher mile first');
SELECT pg_temp.expect((SELECT mile_marker FROM trip_stops
                       WHERE trip_name = 'CHK trip east' AND travel_order = 1) = 49,
                      'forward segment lists lower mile first');
SELECT pg_temp.expect((SELECT count(DISTINCT trip_id) FROM trip_stops ts
                       JOIN places p ON p.id = ts.place_id WHERE p.google_place_id = 'chk_place_a') = 2
                      AND (SELECT count(*) FROM stops s JOIN places p ON p.id = s.place_id
                           WHERE p.google_place_id = 'chk_place_a') = 1,
                      'one stop row serves two trips');

-- stop-catalog: verifications and freshness (on the place) -------------------
SELECT pg_temp.expect((SELECT bool_and(last_confirmed_open IS NULL) FROM trip_stops ts
                       JOIN places p ON p.id = ts.place_id WHERE p.google_place_id = 'chk_place_a'),
                      'never verified means empty last_confirmed_open');
INSERT INTO verifications (place_id, verified_at, result)
SELECT id, v.at, v.result FROM places,
  (VALUES (TIMESTAMPTZ '2026-01-01', 'open'), (TIMESTAMPTZ '2026-02-01', 'open'),
          (TIMESTAMPTZ '2026-03-01', 'closed')) AS v(at, result)
WHERE google_place_id = 'chk_place_a';
SELECT pg_temp.expect((SELECT bool_and(last_confirmed_open = TIMESTAMPTZ '2026-02-01') FROM trip_stops ts
                       JOIN places p ON p.id = ts.place_id WHERE p.google_place_id = 'chk_place_a'),
                      'latest open confirmation wins for the stop');
SELECT pg_temp.expect_reject($q$INSERT INTO verifications (place_id, result)
                               SELECT id, 'maybe' FROM places WHERE google_place_id = 'chk_place_a'$q$);
INSERT INTO verifications (place_id, verified_at, result)
SELECT id, TIMESTAMPTZ '2026-04-01', 'open' FROM places WHERE google_place_id = 'chk_place_saved';
SELECT pg_temp.expect((SELECT last_confirmed_open FROM place_freshness f JOIN places p ON p.id = f.place_id
                       WHERE p.google_place_id = 'chk_place_saved') = TIMESTAMPTZ '2026-04-01',
                      'saved place without a stop can be verified');


-- stop-catalog: candidates queue and purge ----------------------------------
INSERT INTO candidates (google_place_id, exit_id, query, fetched_at, review)
SELECT c.pid, (SELECT e.id FROM exits e JOIN segments s ON s.id = e.segment_id
               WHERE s.name = 'CHK segment' AND e.exit_number = '52'),
       'Punjabi dhaba', now() - c.age, c.review
FROM (VALUES ('chk_c_stale', INTERVAL '31 days', 'pending'),
             ('chk_c_promoted', INTERVAL '90 days', 'promoted'),
             ('chk_c_fresh', INTERVAL '1 day', 'pending')) AS c(pid, age, review);
INSERT INTO candidates (google_place_id, exit_id, query)
SELECT 'chk_c_stale', id, 'Indian restaurant' FROM exits LIMIT 1
ON CONFLICT (google_place_id) DO NOTHING;
SELECT pg_temp.expect_reject($q$INSERT INTO candidates (google_place_id, exit_id, query, review)
                               SELECT 'chk_c_bad', id, 'x', 'maybe' FROM exits LIMIT 1$q$);

DELETE FROM candidates WHERE review <> 'promoted' AND fetched_at < now() - INTERVAL '30 days';

SELECT pg_temp.expect(NOT EXISTS (SELECT 1 FROM candidates WHERE google_place_id = 'chk_c_stale'),
                      'stale pending candidate purged');
SELECT pg_temp.expect(EXISTS (SELECT 1 FROM candidates WHERE google_place_id = 'chk_c_promoted'),
                      'promoted candidate kept');
SELECT pg_temp.expect(EXISTS (SELECT 1 FROM candidates WHERE google_place_id = 'chk_c_fresh'),
                      'fresh candidate kept');

-- saved-places: places --------------------------------------------------------
SELECT pg_temp.expect_reject($q$INSERT INTO places (google_place_id, name, type, city_id)
                               SELECT 'chk_place_a', 'Dup', 'food', id FROM cities WHERE name = 'CHK City'$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO places (google_place_id, name, type, city_id)
                               SELECT 'chk_place_hotel', 'Hotel', 'hotel', id FROM cities WHERE name = 'CHK City'$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO places (google_place_id, name, type, city_id)
                               VALUES ('chk_place_nocity', 'No city', 'food', NULL)$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO places (google_place_id, name, type, city_id, lat, lng)
                               SELECT 'chk_place_nofetch', 'X', 'food', id, 26.9, 75.8
                               FROM cities WHERE name = 'CHK City'$q$);
INSERT INTO places (google_place_id, name, type, city_id, area)
SELECT 'chk_place_oldcity', 'CHK Old City Shop', 'shopping', id, 'Old City'
FROM cities WHERE name = 'CHK Jaipur';

-- saved-places: coordinate cache purge (same statement as purge_place_coords.sql)
INSERT INTO places (google_place_id, name, type, city_id, lat, lng, coords_fetched_at)
SELECT v.pid, v.pid, 'sight', c.id, 26.9, 75.8, now() - v.age
FROM (VALUES ('chk_coords_old', INTERVAL '31 days'), ('chk_coords_new', INTERVAL '5 days')) AS v(pid, age),
     cities c WHERE c.name = 'CHK Jaipur';
UPDATE places SET lat = NULL, lng = NULL, coords_fetched_at = NULL
WHERE coords_fetched_at < now() - INTERVAL '30 days';
SELECT pg_temp.expect((SELECT lat IS NULL AND lng IS NULL AND coords_fetched_at IS NULL
                       FROM places WHERE google_place_id = 'chk_coords_old'),
                      'coordinates older than 30 days cleared, place kept');
SELECT pg_temp.expect((SELECT lat IS NOT NULL FROM places WHERE google_place_id = 'chk_coords_new'),
                      'coordinates 5 days old kept');

-- saved-places: cities --------------------------------------------------------
SELECT pg_temp.expect_reject($q$INSERT INTO cities (name, country) VALUES ('chk city', 'US')$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO cities (name, country) VALUES ('CHK Bad', 'in')$q$);
SELECT pg_temp.expect((SELECT name FROM find_city('chk alias')) = 'CHK City',
                      'alias lookup ignores case');
SELECT pg_temp.expect((SELECT count(*) FROM find_city('CHK City', 'CA')) = 0,
                      'country filter applies');

-- saved-places: collections and posts -----------------------------------------
INSERT INTO collections (source, name) VALUES ('instagram', 'CHK Travel'), ('instagram', 'CHK Jaipir'),
                                              ('instagram', 'CHK Exercises');
SELECT pg_temp.expect_reject($q$INSERT INTO collections (source, name) VALUES ('instagram', 'CHK Travel ')$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO collections (source, name) VALUES ('instagram', 'CHK  Travel')$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO collections (source, name) VALUES ('instagram', 'CHK Travel')$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO collections (source, name) VALUES ('tiktok', 'CHK Other')$q$);
SELECT pg_temp.expect((SELECT bool_and(NOT extract) FROM collections WHERE name LIKE 'CHK %'),
                      'collections default to not marked for extraction');

INSERT INTO posts (source, media_id, url, creator, post_type) VALUES
  ('instagram', 'chk_m1', 'https://www.instagram.com/reel/CHK1/', 'creator_one', 'reel'),
  ('instagram', 'chk_m2', 'https://www.instagram.com/reel/CHK2/', 'creator_two', 'reel'),
  ('instagram', 'chk_m3', 'https://www.instagram.com/p/CHK3/', 'creator_three', 'post');
SELECT pg_temp.expect_reject($q$INSERT INTO posts (source, media_id, url)
                               VALUES ('instagram', 'chk_m1', 'https://www.instagram.com/reel/CHK1/')$q$);
INSERT INTO post_collections (post_id, collection_id)
SELECT p.id, c.id FROM posts p, collections c
WHERE p.media_id = 'chk_m1' AND c.name IN ('CHK Travel', 'CHK Jaipir');
SELECT pg_temp.expect_reject($q$INSERT INTO post_collections (post_id, collection_id)
                               SELECT p.id, c.id FROM posts p, collections c
                               WHERE p.media_id = 'chk_m1' AND c.name = 'CHK Travel'$q$);
SELECT pg_temp.expect((SELECT count(*) FROM posts WHERE media_id = 'chk_m1') = 1
                      AND (SELECT count(*) FROM post_collections pc JOIN posts p ON p.id = pc.post_id
                           WHERE p.media_id = 'chk_m1') = 2,
                      'post saved in two collections is one post with two links');

-- saved-places: mentions --------------------------------------------------------
INSERT INTO mentions (post_id, place_id, status, known_for)
SELECT po.id, pl.id, 'matched', v.known_for
FROM (VALUES ('chk_m1', 'chk_place_saved', 'dal kachori'),
             ('chk_m2', 'chk_place_saved', 'mawa kachori'),
             ('chk_m2', 'chk_place_a', 'paratha')) AS v(media, pid, known_for)
JOIN posts po ON po.media_id = v.media JOIN places pl ON pl.google_place_id = v.pid;
INSERT INTO mentions (post_id, status, name_as_written)
SELECT id, 'unmatched', n FROM posts, (VALUES ('Goga Halwai'), ('Narsingh Kachori')) AS v(n)
WHERE media_id = 'chk_m1';
INSERT INTO mentions (post_id, status, hint)
SELECT id, 'noplace', 'Famous tapri in Jaipur' FROM posts WHERE media_id = 'chk_m3';
SELECT pg_temp.expect_reject($q$INSERT INTO mentions (post_id, status)
                               SELECT id, 'matched' FROM posts WHERE media_id = 'chk_m3'$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO mentions (post_id, status)
                               SELECT id, 'unmatched' FROM posts WHERE media_id = 'chk_m3'$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO mentions (post_id, place_id, status, name_as_written)
                               SELECT po.id, pl.id, 'unmatched', 'X' FROM posts po, places pl
                               WHERE po.media_id = 'chk_m3' AND pl.google_place_id = 'chk_place_b'$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO mentions (post_id, place_id, status)
                               SELECT po.id, pl.id, 'noplace' FROM posts po, places pl
                               WHERE po.media_id = 'chk_m3' AND pl.google_place_id = 'chk_place_b'$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO mentions (post_id, place_id, status)
                               SELECT po.id, pl.id, 'verify' FROM posts po, places pl
                               WHERE po.media_id = 'chk_m1' AND pl.google_place_id = 'chk_place_saved'$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO mentions (post_id, status) SELECT id, 'maybe' FROM posts
                               WHERE media_id = 'chk_m3'$q$);

-- saved-places: known-for rollup and listing by city --------------------------
SELECT pg_temp.expect((SELECT known_for = '{dal kachori,mawa kachori}' AND post_count = 2
                       FROM place_known_for k JOIN places p ON p.id = k.place_id
                       WHERE p.google_place_id = 'chk_place_saved'),
                      'two creators, two dishes, post count 2');
SELECT pg_temp.expect((SELECT count(*) FROM saved_places_in('chk jaipur')) = 1
                      AND (SELECT jsonb_array_length(posts) FROM saved_places_in('CHK Jaipur')) = 2,
                      'saved places in a city list each place once with its posts');
SELECT pg_temp.expect((SELECT array_agg(name ORDER BY name) FROM saved_places_in('CHK Alias'))
                        = '{CHK Dhaba A}',
                      'highway stop named by a post is listed; stop-only and unnamed places are not');
SELECT pg_temp.expect((SELECT count(*) FROM saved_places_in('CHK Canada City')) = 0,
                      'highway-only stop excluded from saved places');
SELECT pg_temp.expect((SELECT count(*) FROM places WHERE google_place_id = 'chk_place_a') = 1,
                      'saved place that is also a highway stop is one place row');


-- place-suggestions ----------------------------------------------------------
SELECT pg_temp.expect_reject($q$INSERT INTO suggestions (place_id, reason, sources, match_status)
                               SELECT id, 'x', '{}', 'matched' FROM places WHERE google_place_id = 'chk_place_b'$q$);
INSERT INTO suggestions (place_id, reason, sources, match_status)
SELECT id, v.reason, '{https://example.com/chk}', 'matched'
FROM places, (VALUES ('chk_place_b', 'Good dhaba'), ('chk_place_saved', 'Famous kachori')) AS v(pid, reason)
WHERE google_place_id = v.pid;
SELECT pg_temp.expect_reject($q$INSERT INTO suggestions (place_id, reason, sources, match_status)
                               SELECT id, 'again', '{https://example.com/x}', 'matched'
                               FROM places WHERE google_place_id = 'chk_place_b'$q$);
SELECT pg_temp.expect_reject($q$INSERT INTO suggestions (place_id, reason, sources, match_status)
                               SELECT id, 'x', '{https://example.com/x}', 'maybe'
                               FROM places WHERE google_place_id = 'chk_coords_new'$q$);
SELECT pg_temp.expect((SELECT saved FROM suggested_places_in('chk jaipur')
                       WHERE name = 'CHK Kachori') IS TRUE,
                      'suggested place the user saved is flagged saved');
SELECT pg_temp.expect((SELECT saved FROM suggested_places_in('CHK Alias')
                       WHERE name = 'CHK Dhaba B') IS FALSE,
                      'suggested-only place is not flagged saved');
SELECT pg_temp.expect(NOT EXISTS (SELECT 1 FROM saved_places_in('CHK City') WHERE name = 'CHK Dhaba B'),
                      'suggested-only place is not listed as saved');
UPDATE suggestions SET status = 'dismissed'
WHERE place_id = (SELECT id FROM places WHERE google_place_id = 'chk_place_b');
SELECT pg_temp.expect(NOT EXISTS (SELECT 1 FROM suggested_places_in('CHK City') WHERE name = 'CHK Dhaba B'),
                      'dismissed suggestion is hidden');

-- place-details: reel details per mention (004) -------------------------------
UPDATE mentions SET try_this = 'Dal kachori', tips = 'Queue before 9 am', price = 'Rs 30'
WHERE place_id = (SELECT id FROM places WHERE google_place_id = 'chk_place_saved')
  AND post_id = (SELECT id FROM posts WHERE media_id = 'chk_m1');
UPDATE mentions SET try_this = 'Mawa kachori', hours = '7 am to 10 pm'
WHERE place_id = (SELECT id FROM places WHERE google_place_id = 'chk_place_saved')
  AND post_id = (SELECT id FROM posts WHERE media_id = 'chk_m2');
SELECT pg_temp.expect_reject($q$UPDATE mentions SET tips = repeat('x', 201)
                               WHERE post_id = (SELECT id FROM posts WHERE media_id = 'chk_m1')$q$);
SELECT pg_temp.expect_reject($q$UPDATE mentions SET price = repeat('x', 61)
                               WHERE post_id = (SELECT id FROM posts WHERE media_id = 'chk_m1')$q$);
SELECT pg_temp.expect_reject($q$UPDATE mentions SET hours = '  '
                               WHERE post_id = (SELECT id FROM posts WHERE media_id = 'chk_m1')$q$);
SELECT pg_temp.expect((SELECT cardinality(d.try_this) = 2 AND d.tips = '{Queue before 9 am}'
                              AND d.price = 'Rs 30' AND d.hours = '7 am to 10 pm'
                       FROM place_details d JOIN places p ON p.id = d.place_id
                       WHERE p.google_place_id = 'chk_place_saved'),
                      'place_details rolls up try, tips, price and hours');
SELECT pg_temp.expect(NOT EXISTS (SELECT 1 FROM place_details d JOIN places p ON p.id = d.place_id
                                  WHERE p.google_place_id = 'chk_place_a'),
                      'a place without details is not in place_details');

DO $$ BEGIN RAISE NOTICE 'all checks passed'; END $$;
