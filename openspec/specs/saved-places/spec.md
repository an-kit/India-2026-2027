# saved-places Specification

## Purpose

Keeps what the user saved from social media (collections, posts and the places each post names) and resolves those saves to one shared catalog of real-world places grouped by city, so saved places can be found by city when a trip comes up.

## Requirements

### Requirement: Places are identified by Google place ID
The system SHALL store each real-world place once, keyed by a unique Google place ID, and SHALL use that same place row for both saved places and highway stops.

#### Scenario: Duplicate place is rejected
- **WHEN** a place is inserted with a Google place ID that already exists
- **THEN** the insert is rejected as a duplicate

#### Scenario: Saved place that is also a highway stop
- **WHEN** a reel names a dhaba that is already a highway stop
- **THEN** the mention links to the existing place and no second place row is created

### Requirement: Only coordinates may be cached from Google
The system SHALL NOT store Google hours, ratings, reviews, photos, addresses or display names. It MAY cache a place's latitude and longitude together with the time they were fetched, and SHALL clear cached coordinates older than 30 days.

#### Scenario: Stale coordinates cleared
- **WHEN** the purge runs and a place's coordinates were fetched 31 days ago
- **THEN** its latitude, longitude and fetch time are cleared and the place itself is kept

#### Scenario: Coordinates without a fetch time are rejected
- **WHEN** a place is stored with a latitude and longitude but no fetch time
- **THEN** the write is rejected

#### Scenario: No Google detail columns
- **WHEN** the schema is inspected
- **THEN** places has no columns for Google hours, ratings, reviews, photos, address or display name

### Requirement: Places carry our own descriptive fields
The system SHALL record for each place a name as saved, a type of food, cafe, sight, shopping or experience, an optional area within its city, and optional user-authored nickname and note.

#### Scenario: Unknown type is rejected
- **WHEN** a place is inserted with type "hotel"
- **THEN** the insert is rejected

#### Scenario: Area is free text
- **WHEN** a place in Jaipur's walled city is stored
- **THEN** its area can be recorded as "Old City" without a separate areas table

### Requirement: Every place belongs to a city
The system SHALL link every place to exactly one city, and each city SHALL have a name, a two-letter country code and a list of alternative names.

#### Scenario: Place without a city is rejected
- **WHEN** a place is inserted with no city
- **THEN** the insert is rejected

#### Scenario: India is a valid country
- **WHEN** the city Jaipur is stored with country IN
- **THEN** the insert succeeds

### Requirement: Cities are found by name or alias
The system SHALL find a city by its name or any of its aliases, ignoring case, and SHALL NOT allow two cities in the same country with the same name.

#### Scenario: Old name finds the city
- **WHEN** the city Vadodara has alias Baroda and a lookup asks for "baroda"
- **THEN** Vadodara is returned

#### Scenario: Duplicate city rejected
- **WHEN** a second city named "Jaipur" is inserted for country IN
- **THEN** the insert is rejected

### Requirement: Saved posts are stored once with their collections
The system SHALL store each saved post once, identified by its source and media ID, with its URL, creator, post type, caption and posted date, and SHALL link a post to every collection it was saved in.

#### Scenario: Post saved in two collections
- **WHEN** one post appears in both "Travel" and "Jaipir" in the export
- **THEN** one post row exists, linked to both collections

#### Scenario: Re-import does not duplicate
- **WHEN** the same export is imported twice
- **THEN** the counts of posts, collections and links are unchanged after the second import

### Requirement: All posts are kept, not only place-like ones
The importer SHALL store every post in the export, including posts in collections not marked for place extraction.

#### Scenario: Recipe collection imported
- **WHEN** the export has 250 posts in "Food to make at home"
- **THEN** all 250 are stored as posts even though that collection is not marked for extraction

### Requirement: Collection names are normalised
The system SHALL trim and collapse whitespace in collection names, SHALL treat names that differ only by that whitespace as one collection, and SHALL keep collection names unique per source.

#### Scenario: Trailing space merged
- **WHEN** the export has collections "Travel" and "Travel "
- **THEN** one collection named "Travel" holds the posts of both

### Requirement: Only marked collections feed place extraction
The system SHALL record for each collection whether it is marked for place extraction, defaulting to not marked, and the mentions loader SHALL reject mentions for posts that are in no marked collection.

#### Scenario: Unmarked collection rejected
- **WHEN** a mentions file names a post that is only in "Exercises"
- **THEN** the loader rejects that mention and reports the post

#### Scenario: Marking later needs no re-export
- **WHEN** "Kids travel" is marked for extraction after the import
- **THEN** its posts are already stored and can be given mentions without importing the export again

### Requirement: Mentions link posts to places with a status
The system SHALL record each place a post names as a mention with a status of matched, verify, unmatched or noplace. Matched and verify mentions SHALL link a place; unmatched mentions SHALL keep the name as written and no place; noplace mentions SHALL keep a caption hint and no place.

#### Scenario: Unmatched keeps the written name
- **WHEN** a post names "Goga Halwai" and no Google place is found
- **THEN** an unmatched mention stores "Goga Halwai" with no place

#### Scenario: Matched without a place is rejected
- **WHEN** a mention with status matched is stored with no place
- **THEN** the write is rejected

#### Scenario: Same place named twice in one post
- **WHEN** a post links the same place in two mentions
- **THEN** the second mention is rejected

### Requirement: Known-for is recorded per mention and rolled up per place
The system SHALL store what a place is known for on each mention, as said in that post, and SHALL provide a read-only per-place rollup listing the distinct known-for values and the number of posts naming the place.

#### Scenario: Two creators, two dishes
- **WHEN** one post says a shop is known for "dal kachori" and another says "mawa kachori"
- **THEN** the place's rollup lists both and a post count of 2

### Requirement: Saved places are listed by city
The system SHALL provide a read-only listing of saved places for a city, found by city name or alias, giving each place's name, type, area, known-for rollup and the posts that named it.

#### Scenario: Trip lookup
- **WHEN** the listing is asked for "Jaipur" after the Jaipur pilot data is loaded
- **THEN** every matched or verify place from the pilot is returned with its posts

#### Scenario: Highway-only places excluded
- **WHEN** a city has a highway stop that no saved post names
- **THEN** that stop does not appear in the city's saved places

### Requirement: Matching saved names to Google places is capped and keeps only place IDs
The matching tool SHALL report how many Google Places calls a draft file needs before making any, SHALL stop at a call cap, and SHALL write only Google place IDs into the mentions file. Google names and addresses shown to help review SHALL NOT be written to the repository or the database.

#### Scenario: Dry run makes no calls
- **WHEN** the matching tool runs in dry-run mode on a draft with 40 places
- **THEN** it reports 40 planned calls and calls Google zero times

#### Scenario: Call cap stops the run
- **WHEN** a run is capped at 10 calls and the draft has 40 places
- **THEN** it stops after 10 calls and leaves the other 30 places without a proposed match

#### Scenario: Only the place ID is kept
- **WHEN** a match is accepted into a mentions file
- **THEN** the file holds the Google place ID with our own name, type, city and area, and no Google display name or address

### Requirement: Area backfills are reviewed and sourced

The system SHALL fill or replace a place's area only from a reviewed area file, in which every entry names the place, the area, and the source of the area: the place's own saved post captions, what the place's own saved reel says or shows, a well-known landmark location, or open map data. The system SHALL NOT take an area from Google place details. Applying an area file SHALL change only the area of places that already exist, in one transaction, and SHALL report counts only.

#### Scenario: A reviewed area is applied

- **WHEN** a reviewed area file gives the place "Lalaji Chole Bhature" the area "Chandpole, Old City" with source caption
- **THEN** that place's area becomes "Chandpole, Old City" and no other field of the place changes

#### Scenario: An area from a place's own reel is applied

- **WHEN** a reviewed area file gives a place with no area the area "Johari Bazaar" with source reel
- **THEN** that place's area becomes "Johari Bazaar" and no other field of the place changes

#### Scenario: An unknown place is not created

- **WHEN** an area file names a place that does not exist in the city
- **THEN** no place is created, the entry is reported as skipped, and the other entries still apply

#### Scenario: An entry without a source is refused

- **WHEN** an area file contains an entry with no source
- **THEN** the file is refused and no area changes

#### Scenario: Google is never the source

- **WHEN** an area file gives Google as the source of an area
- **THEN** the file is refused and no area changes
