# place-details Specification

## Purpose

Records the practical details a saved reel gives about a place (what to try, tips, price and hours), reviewed before they are stored, and shows them on the trip site so friends and family know what to order and when to go.

## Requirements

### Requirement: Reel details are recorded per mention

The system SHALL let each mention (a saved post naming a place) carry optional details taken from that post: what to try, tips, price and hours. Each detail SHALL be short plain text: what to try and tips at most 200 characters, price at most 60 and hours at most 80. A detail that is empty SHALL be stored as absent. Details SHALL NOT be taken from Google place data.

#### Scenario: A reel's details are stored with its mention

- **WHEN** a reviewed file says the reel naming Britannia & Co. recommends "Berry pulao" with the tip "Closed Sundays, lunch only"
- **THEN** that mention stores try "Berry pulao" and tips "Closed Sundays, lunch only", and the place's other fields do not change

#### Scenario: An over-long detail is refused

- **WHEN** a reviewed file gives a tip longer than 200 characters
- **THEN** the file is refused and nothing is written

### Requirement: Reel details are reviewed before they are stored

The system SHALL store reel details only from a reviewed file. Building that file from the agent's export SHALL keep only places with high or medium confidence, SHALL drop places without a real name, and SHALL list every proposed name correction for review instead of applying it silently. The agent's free-text notes and the post captions SHALL NOT be stored.

#### Scenario: Low confidence details are left out

- **WHEN** the export lists a Jaipur cafe with confidence low
- **THEN** the reviewed file does not include it and nothing about it is stored

#### Scenario: A correction is shown for review

- **WHEN** the export corrects "Robert hotel" to "Rawat Mishthan Bhandar"
- **THEN** the review file shows both names and the correction is used only if Ankit keeps it

### Requirement: Adding details never removes a post's other mentions

The system SHALL keep every existing mention of a post when that post's details are loaded or new places are added to it, unless the reviewed file removes it on purpose.

#### Scenario: A post with three places gets details for one

- **WHEN** a reel already names three places and the reviewed file adds details to one of them
- **THEN** the reel still names the same three places afterwards, and only that one mention has new details

### Requirement: Places found in reels join only after matching

The system SHALL add a place found in a saved reel only after it has been reviewed and matched to a Google place ID within the capped matching batches, and SHALL store it as a mention of that reel. Places outside the published trip cities SHALL NOT be added by this path.

#### Scenario: A new reel place is added

- **WHEN** "Bhai Bhai Dabeli" from a saved Vadodara reel is reviewed, matched and loaded
- **THEN** it appears on the site under Vadodara with that reel's link and its details, as a saved place rather than a suggestion

#### Scenario: A place outside the trip stays out

- **WHEN** the export lists a dhaba in Kingman, Arizona
- **THEN** it is not added to the trip site

### Requirement: The trip site shows reel details

The trip site SHALL show a place's top things to try on its card, and SHALL show tips, price and hours in the place's detail view under "Good to know", labelled as coming from a reel. A place with no details SHALL look as it does today. All detail text SHALL be shown as plain text.

#### Scenario: A card shows what to try

- **WHEN** someone views Jaipur and Rawat Mishthan Bhandar has the detail try "Pyaaz kachori"
- **THEN** its card shows "Try: Pyaaz kachori"

#### Scenario: A place without details is unchanged

- **WHEN** a place has no reel details
- **THEN** its card and detail view show no Try line and no Good to know section

### Requirement: Search matches what to try

The trip site's search SHALL also match a place's things to try, so a dish name finds the places recommended for it.

#### Scenario: Searching for a dish

- **WHEN** someone searches "kachori" in Jaipur
- **THEN** places whose things to try mention kachori are listed, even if "kachori" is not in their name
