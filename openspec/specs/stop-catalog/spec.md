# stop-catalog Specification

## Purpose

Holds the curated list of dhabas and highway Indian restaurants with the attributes Google lacks, links each stop to exits once, tracks when each was last confirmed open, and keeps Google Places candidates only temporarily.

## Requirements

### Requirement: Stops are identified by Google place ID
The system SHALL store each stop as the highway profile of exactly one place from the shared place catalog, SHALL allow at most one stop per place, and SHALL take the stop's Google place ID, nickname, note and country from that place and its city. Google content follows the place rule: only coordinates cached for at most 30 days, nothing else.

#### Scenario: Duplicate place is rejected
- **WHEN** a second stop is inserted for a place that already has a stop
- **THEN** the insert is rejected as a duplicate

#### Scenario: Live details are not persisted
- **WHEN** the schema is inspected
- **THEN** neither stops nor places have columns for Google hours, ratings, reviews or photos

#### Scenario: Stop without a place is rejected
- **WHEN** a stop is inserted with no place
- **THEN** the insert is rejected

### Requirement: Stops carry a category label
The system SHALL label each stop with exactly one category: dhaba in truck stop, standalone dhaba, highway Indian, or counter.

#### Scenario: Unknown category is rejected
- **WHEN** a stop is inserted with a category outside the four allowed values
- **THEN** the insert is rejected

### Requirement: Stops record attributes Google lacks
The system SHALL record for each stop whether it has truck or RV parking, is open late, serves thali, is vegetarian only, serves chai, the languages spoken, and a price level of 1, 2 or 3.

#### Scenario: Price level out of range
- **WHEN** a stop is inserted with price level 4
- **THEN** the insert is rejected

#### Scenario: Price level is not a currency amount
- **WHEN** a Canadian stop and a US stop are stored
- **THEN** both use the same 1 to 3 price level with no currency column

### Requirement: Stops link to exits once and are reused across trips
The system SHALL link a stop to one or more exits through a join, and SHALL NOT duplicate a stop row per trip or per direction.

#### Scenario: Same stop appears in two trips
- **WHEN** an exit used by both the Chicago and New Jersey trips has a linked stop
- **THEN** one stop row serves both trips

#### Scenario: Duplicate link rejected
- **WHEN** the same stop is linked to the same exit twice
- **THEN** the second link is rejected

### Requirement: Trip stops are derived, not stored
The system SHALL provide a read-only `trip_stops` view listing each trip's stops in travel order using the trip's segment sequence and reversed flag.

#### Scenario: Westbound order
- **WHEN** a trip links a segment with reversed true
- **THEN** its stops appear in decreasing mile-marker order within that segment

### Requirement: Freshness is tracked by verifications
The system SHALL record each verification of a place with a timestamp and a result of open or closed, and SHALL expose the latest open confirmation as the last confirmed open time of the place and of its stop.

#### Scenario: Latest confirmation wins
- **WHEN** a stop's place has verifications on two dates
- **THEN** the later date is reported as the stop's last confirmed open

#### Scenario: Never verified
- **WHEN** a stop's place has no verifications
- **THEN** its last confirmed open time is empty

#### Scenario: Saved place verified
- **WHEN** a saved place that is not a highway stop is confirmed open
- **THEN** the verification is recorded against the place

### Requirement: Places candidates are a temporary review queue
The system SHALL keep Google Places search results in a `candidates` table keyed by Google place ID, linked to an exit, with a review state of pending, promoted or rejected, and SHALL purge candidates that are not promoted and are older than 30 days.

#### Scenario: Re-seen place is not duplicated
- **WHEN** a search returns a place already in candidates
- **THEN** the existing row is kept and no error is raised

#### Scenario: Stale candidate purged
- **WHEN** the weekly purge runs and a pending candidate was fetched 31 days ago
- **THEN** it is deleted

#### Scenario: Promoted candidate kept
- **WHEN** the weekly purge runs and a promoted candidate was fetched 90 days ago
- **THEN** it is not deleted
