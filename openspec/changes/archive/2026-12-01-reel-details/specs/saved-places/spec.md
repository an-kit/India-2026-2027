## MODIFIED Requirements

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
