# Spec Delta

## Purpose

Keeps places suggested from research, not saved by the user, apart from the user's own saves, with why each was suggested and where the recommendation came from, so trip planning can show both without mixing them up.

## ADDED Requirements

### Requirement: Suggestions point to shared places and record why
The system SHALL store each suggestion as a link to one place from the shared place catalog, with a short reason, at least one source URL, who suggested it, and when. A place SHALL have at most one suggestion.

#### Scenario: Suggestion without a source is rejected
- **WHEN** a suggestion is stored with no source URL
- **THEN** the write is rejected

#### Scenario: Same place suggested twice
- **WHEN** a second suggestion is stored for a place that already has one
- **THEN** the write is rejected

### Requirement: Suggestions can be dismissed
The system SHALL give each suggestion a status of suggested or dismissed, defaulting to suggested, and dismissed suggestions SHALL NOT be listed.

#### Scenario: Dismissed suggestion hidden
- **WHEN** a suggestion in Agra is marked dismissed
- **THEN** the Agra suggestions listing no longer returns it

### Requirement: Suggestions never count as saves
The saved places listing SHALL NOT return a place only because it is suggested.

#### Scenario: Suggested-only place not listed as saved
- **WHEN** a Delhi place has a suggestion and no saved post names it
- **THEN** it does not appear in the saved places listing for Delhi

### Requirement: Suggestions are listed by city with a saved flag
The system SHALL provide a read-only listing of a city's active suggestions, found by city name or alias, giving each place's name, type, area, reason, sources, and whether the user has also saved it.

#### Scenario: Suggested place the user already saved
- **WHEN** a Mumbai place is both suggested and named by a saved post
- **THEN** the Mumbai suggestions listing returns it with the saved flag set

### Requirement: Suggestion files load only after review and through the place rules
The suggestions loader SHALL accept only matched or verify suggestions with a Google place ID, SHALL require every city to exist already, SHALL keep only place IDs from Google, and SHALL stop without writing if any entry breaks these rules.

#### Scenario: Unknown city stops the load
- **WHEN** a suggestions file names a city that does not exist
- **THEN** nothing is written and the city is reported

#### Scenario: Reload is safe
- **WHEN** the same suggestions file is loaded twice
- **THEN** the counts of places and suggestions are unchanged after the second load
