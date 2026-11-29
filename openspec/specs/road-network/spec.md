# road-network Specification

## Purpose

Models highways as reusable road segments with real exits, and trips as ordered lists of segments with a travel direction, so stops are stored once and shared across trips.

## Requirements

### Requirement: Corridors are unique per code
The system SHALL store each highway corridor once, identified by a unique code and a country of US or CA.

#### Scenario: Re-running the seed does not duplicate corridors
- **WHEN** the Columbus to Chicago seed inserts corridor `I-70` and it already exists
- **THEN** no second row is created and the insert does not fail

#### Scenario: Unsupported country is rejected
- **WHEN** a corridor is inserted with a country other than US or CA
- **THEN** the insert is rejected

### Requirement: Segments belong to one corridor and have a unique name
The system SHALL store each segment with its corridor, a unique name, start and end labels, an integer start and end mile, and a region code.

#### Scenario: Seed can look up a segment by name
- **WHEN** the seed resolves a segment by its name
- **THEN** exactly one segment is returned

#### Scenario: Mile range is the exit-number range
- **WHEN** a segment is stored with start mile 0 and end mile 94
- **THEN** exits whose mile marker is outside 0 to 94 are not loaded for it by the exit loader

### Requirement: Exits are unique within a segment
The system SHALL store each exit with its segment, exit number as text, integer mile marker, and latitude and longitude, and SHALL allow only one exit per segment and exit number.

#### Scenario: Re-loading exits is idempotent
- **WHEN** the exit loader inserts exit `52` for a segment that already has exit `52`
- **THEN** the existing row is kept and no error is raised

#### Scenario: Lettered exits keep their text
- **WHEN** an exit number such as `49B` is stored
- **THEN** it is kept as text and its mile marker is stored as 49

### Requirement: Distances are stored in miles
The system SHALL store all road distances and mile markers in miles regardless of country, and SHALL leave unit conversion to the display layer.

#### Scenario: Canadian corridor stored in miles
- **WHEN** a Canadian segment is stored
- **THEN** its mile fields hold miles and no kilometer column exists for road distance

### Requirement: Trips are ordered, directional lists of segments
The system SHALL store each trip with a unique name and an ordered list of segments, each with a sequence number and a reversed flag that is true when the trip travels against increasing mile markers.

#### Scenario: Westbound I-70 is reversed
- **WHEN** the Columbus to Chicago trip links the Ohio I-70 segment
- **THEN** the link has reversed set to true

#### Scenario: A segment appears once per position
- **WHEN** two segments are linked to the same trip with the same sequence number
- **THEN** the second insert is rejected

#### Scenario: Trip name is unique
- **WHEN** the seed inserts a trip whose name already exists
- **THEN** no second trip is created and the insert does not fail
