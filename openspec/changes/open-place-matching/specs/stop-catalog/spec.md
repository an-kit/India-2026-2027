# Spec Delta

## RENAMED Requirements

- FROM: `### Requirement: Stops are identified by Google place ID`
- TO: `### Requirement: Stops are the highway profile of a place`

## MODIFIED Requirements

### Requirement: Stops are the highway profile of a place
The system SHALL store each stop as the highway profile of exactly one place from the shared place catalog, SHALL allow at most one stop per place, and SHALL take the stop's provider references, nickname, note and country from that place and its city. Provider data follows the place rule: Google content is limited to IDs and coordinates kept at most 30 days.

#### Scenario: Duplicate place is rejected
- **WHEN** a second stop is inserted for a place that already has a stop
- **THEN** the insert is rejected as a duplicate

#### Scenario: Live details are not persisted
- **WHEN** the schema is inspected
- **THEN** neither stops nor places have columns for Google hours, ratings, reviews or photos

#### Scenario: Stop without a place is rejected
- **WHEN** a stop is inserted with no place
- **THEN** the insert is rejected
