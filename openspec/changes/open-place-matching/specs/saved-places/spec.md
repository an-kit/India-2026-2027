# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: Places are identified by Google place ID`
- TO: `### Requirement: Places are identified by provider references`

- FROM: `### Requirement: Only coordinates may be cached from Google`
- TO: `### Requirement: Provider data is kept according to its licence`

- FROM: `### Requirement: Matching saved names to Google places is capped and keeps only place IDs`
- TO: `### Requirement: Matching tries open data first and uses Google only as a capped fallback`

## MODIFIED Requirements

### Requirement: Places are identified by provider references
The system SHALL store each real-world place once under its own ID, with one or more provider references (a provider such as overture or google, and that provider's ID). A provider reference SHALL belong to at most one place, and the same place row SHALL serve saved places, suggestions and highway stops.

#### Scenario: Duplicate place is rejected
- **WHEN** a reference with a provider and ID that already belongs to a place is added to another place
- **THEN** the write is rejected as a duplicate

#### Scenario: Place known to two providers
- **WHEN** a place has both an Overture reference and a Google reference
- **THEN** one place row exists with two references

#### Scenario: Saved place that is also a highway stop
- **WHEN** a reel names a dhaba that is already a highway stop
- **THEN** the mention links to the existing place and no second place row is created

### Requirement: Provider data is kept according to its licence
The system SHALL NOT store Google hours, ratings, reviews, photos, addresses or display names. Coordinates SHALL record which provider they came from; Google-sourced coordinates SHALL be cleared 30 days after they were fetched, and coordinates from open-data providers SHALL be kept.

#### Scenario: Stale coordinates cleared
- **WHEN** the purge runs and a place's Google-sourced coordinates were fetched 31 days ago
- **THEN** its coordinates are cleared and the place itself is kept

#### Scenario: Open-data coordinates kept
- **WHEN** the purge runs and a place's Overture-sourced coordinates were fetched 90 days ago
- **THEN** its coordinates are kept

#### Scenario: Coordinates without a fetch time are rejected
- **WHEN** a place is stored with a latitude and longitude but no coordinate provider or fetch time
- **THEN** the write is rejected

#### Scenario: No Google detail columns
- **WHEN** the schema is inspected
- **THEN** places has no columns for Google hours, ratings, reviews, photos, address or display name

### Requirement: Matching tries open data first and uses Google only as a capped fallback
The matching tool SHALL look each draft place up in Overture first, without calling Google, and SHALL send to Google only places without a confident Overture candidate. It SHALL report the planned Google calls before making any, SHALL stop at a call cap, SHALL keep partial results if Google refuses a call, and SHALL write only provider IDs into the mentions or suggestions file. Google names and addresses shown for review SHALL NOT be written to the repository or the database.

#### Scenario: Confident Overture match needs no Google call
- **WHEN** a draft place has a confident Overture candidate
- **THEN** it is proposed with its Overture ID and is not counted in the planned Google calls

#### Scenario: Dry run makes no calls
- **WHEN** the matching tool runs in dry-run mode on a draft where 40 places lack a confident Overture candidate
- **THEN** it reports 40 planned Google calls and calls Google zero times

#### Scenario: Call cap stops the run
- **WHEN** a run is capped at 10 Google calls and 40 places need Google
- **THEN** it stops after 10 calls and leaves the other 30 places without a Google proposal

#### Scenario: Only the place ID is kept
- **WHEN** a match is accepted into a mentions file
- **THEN** the file holds the provider and ID with our own name, type, city and area, and no Google display name or address

## ADDED Requirements

### Requirement: A confident match needs name, category and area to agree
The matching tool SHALL treat an Overture candidate as confident only when its name closely matches, its category fits the draft place's type, and it lies inside the city's search area. Other candidates SHALL be shown for review but not proposed as confident.

#### Scenario: Similar name, wrong kind of place
- **WHEN** a draft food place "Shree Rameshwaram Idli" in Vadodara best matches "Shree Ram Medical", a pharmacy
- **THEN** the candidate is not confident and the place goes to the Google fallback or review

#### Scenario: Same name in another city
- **WHEN** a candidate with the right name lies outside the city's search area
- **THEN** it is not confident

### Requirement: Cities have a search area
The system SHALL record a bounding box for each city used for matching, and the matching tool SHALL refuse to look up a city that has none.

#### Scenario: City without an area
- **WHEN** a draft names a city with no bounding box
- **THEN** the matching tool reports the city and makes no lookups for it

### Requirement: Existing places can gain open references
The system SHALL provide a backfill that adds an Overture reference, and its coordinates, to existing places that have a confident Overture match, and SHALL list the places it could not match for review without changing them.

#### Scenario: Backfill adds a reference
- **WHEN** the backfill runs and a saved place has a confident Overture match
- **THEN** the place gains an Overture reference and Overture-sourced coordinates, and keeps its Google reference

#### Scenario: Backfill is safe to rerun
- **WHEN** the backfill runs a second time
- **THEN** no duplicate references are created
