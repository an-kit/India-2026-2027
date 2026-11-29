# Spec Delta

## MODIFIED Requirements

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
