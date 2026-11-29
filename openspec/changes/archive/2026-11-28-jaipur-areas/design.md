# Design

## Context

Jaipur's 60 places came from the pilot page via `db/mentions/from_jaipur_pilot.py`, which mapped a yes/no `oldcity` flag to area "Old City" or nothing. Result: 37 places without an area and 23 with only "Old City". Other cities' areas were extracted from captions during the saved-places backlog work.

A read-only scan (2026-11-29) of the Jaipur captions against a list of about 60 Jaipur localities found:

- 16 places whose captions clearly name one specific locality: 8 Old City food spots in Chandpole, GC Dairy in Chaura Rasta, Memsaab and KAJA in Bapu Bazaar, Shree Shyam Club Kachori in Raja Park, Swaad in Vaishali Nagar, Tap the Roots in C-Scheme, The Boss on Tonk Road, Maa Ki Dhani in Mansarovar.
- 4 places from one list reel naming both C-Scheme and Bani Park (ambiguous).
- Itinerary reels name several areas at once (Amer, Nahargarh...), so caption hits on sights are noise; "Pink City" is a nickname for Jaipur, not an area.

## Goals / Non-Goals

**Goals:** a specific, reviewed area for as many Jaipur places as the sources honestly support; a reusable loader for other cities later.

**Non-goals:** coordinates or maps; changing other cities; any area taken from Google.

## Decisions

### Three passes, best source first

1. **Captions** (source `caption`): only when the place's own captions name exactly one specific locality. Multi-area list reels are left for later passes.
2. **Landmarks** (source `landmark`): the 18 sights from their well-known locations, each listed for Ankit to confirm or correct.
3. **Open map data** (source `overture`): remaining places looked up in Overture Maps; an area is accepted only from the address text and only if Ankit accepts it in review. If Overture gives nothing useful, the place stays without an area rather than getting a guess.

### Area labels

Old City places carry the quarter first and "Old City" second, for example "Chandpole, Old City", so friends see both the exact spot and that it's in the walled city. Elsewhere the neighbourhood name alone ("C-Scheme", "Raja Park"). "Old City" alone remains only where no finer source exists.

### File format

`db/areas/jaipur.json`: `{"city": "Jaipur", "areas": [{"place": "<name as stored>", "google_place_id": "<id>", "area": "...", "source": "caption|landmark|overture", "note": "..."}]}`. Matched by Google place ID (stable), with the name as a readable check. A `.draft.json` holds proposals until reviewed.

### Loader

`db/load_areas.py FILE [--dry-run]`: validates every entry (source present and one of the three; never Google), updates `places.area` by place ID within the city in one transaction, reports updated / unchanged / skipped counts. Same connection helper as the other loaders.

## Risks / Trade-offs

- Landmark areas come from general knowledge, not a dataset; mitigated by Ankit reviewing each one before load.
- Overture coverage for small Jaipur eateries may be thin; the plan accepts places staying without an area.
- Caption localities can name where a creator was, not where the shop is; only single-locality captions are used, and all are reviewed.

## Outcome (2026-11-29)

- Caption and landmark passes: 33 areas loaded (22 new, 11 "Old City" made specific).
- Overture pass (release 2026-11-18.0): branches were chosen by distance from the saved place's Google location, fetched with the location field only, kept in memory, never stored or printed (7 calls). Accepted: Banana Leaf (Malviya Nagar), Murli Paan Bhandar (Tonk Road), Thali and More and Sri Moturam Prasadam (C-Scheme; the reel named C-Scheme and Bani Park, and the matching Overture listing is on a C-Scheme street).
- Benneluru: Overture gives only Gautam Marg; Ankit confirmed Vaishali Nagar.
- Jaipur coverage: 23 to 50 of 60 places with an area. Left blank: places Overture lacks, Khandelwal Dhaba (street only: Pankaj Singhvi Marg), and Sambhar (no Overture place within 6 km).
