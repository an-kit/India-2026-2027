# Spec Delta

## ADDED Requirements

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
