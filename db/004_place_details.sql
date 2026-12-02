-- Migration 004: reel details per mention (openspec change reel-details).
-- Apply after 003_place_suggestions.sql:
--   python db/apply.py db/004_place_details.sql
-- Adds optional, short plain-text details a saved reel gives about a place it
-- names: what to try, tips, price and hours. Never from Google. Adds columns only;
-- no existing row changes.

ALTER TABLE mentions
  ADD COLUMN try_this TEXT CHECK (try_this IS NULL OR (btrim(try_this) <> '' AND char_length(try_this) <= 200)),
  ADD COLUMN tips     TEXT CHECK (tips     IS NULL OR (btrim(tips)     <> '' AND char_length(tips)     <= 200)),
  ADD COLUMN price    TEXT CHECK (price    IS NULL OR (btrim(price)    <> '' AND char_length(price)    <= 60)),
  ADD COLUMN hours    TEXT CHECK (hours    IS NULL OR (btrim(hours)    <> '' AND char_length(hours)    <= 80));

-- Per place: up to 3 things to try (most mentioned first), up to 2 tips, and the
-- price and hours from the newest post that gives them. Only matched/verify mentions.
CREATE VIEW place_details AS
WITH m AS (
  SELECT m.place_id, m.try_this, m.tips, m.price, m.hours, po.posted_at, po.id AS post_id
  FROM mentions m
  JOIN posts po ON po.id = m.post_id
  WHERE m.status IN ('matched','verify') AND m.place_id IS NOT NULL
    AND (m.try_this IS NOT NULL OR m.tips IS NOT NULL OR m.price IS NOT NULL OR m.hours IS NOT NULL)
)
SELECT p.place_id,
       coalesce((SELECT array_agg(t ORDER BY n DESC, t) FROM (
                   SELECT btrim(try_this) AS t, count(*) AS n FROM m WHERE m.place_id = p.place_id
                      AND try_this IS NOT NULL GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 3) x), '{}') AS try_this,
       coalesce((SELECT array_agg(t ORDER BY n DESC, t) FROM (
                   SELECT btrim(tips) AS t, count(*) AS n FROM m WHERE m.place_id = p.place_id
                      AND tips IS NOT NULL GROUP BY 1 ORDER BY 2 DESC, 1 LIMIT 2) x), '{}') AS tips,
       (SELECT price FROM m WHERE m.place_id = p.place_id AND price IS NOT NULL
         ORDER BY posted_at DESC NULLS LAST, post_id DESC LIMIT 1) AS price,
       (SELECT hours FROM m WHERE m.place_id = p.place_id AND hours IS NOT NULL
         ORDER BY posted_at DESC NULLS LAST, post_id DESC LIMIT 1) AS hours
FROM (SELECT DISTINCT place_id FROM m) p;
