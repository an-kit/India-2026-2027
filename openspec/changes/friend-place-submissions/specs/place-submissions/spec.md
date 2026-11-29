## ADDED Requirements

### Requirement: Invited people can submit a place

The system SHALL let a signed-in invited person submit a place with a city (one of the published trip cities), a place name, a reason (what's good there) and an https link, and optionally a kind of place (food, cafe, sight, shopping or experience) and an area. The system SHALL record the submitter's account and first name, and SHALL NOT record their email address with the submission. A person who is not signed in SHALL NOT be able to submit.

#### Scenario: A signed-in friend submits a place

- **WHEN** Hiral, signed in, submits "Laxmi Mishthan Bhandar", city Jaipur, reason "Best ghewar in town", link "https://www.instagram.com/reel/abc/"
- **THEN** the submission is stored with status pending, her account and first name, and the time it was submitted

#### Scenario: Someone not signed in tries to submit

- **WHEN** a request to submit arrives without a valid sign-in
- **THEN** it is refused and nothing is stored

### Requirement: Submissions are checked before they are stored

The system SHALL refuse a submission, storing nothing, when the city is not a published trip city, the place name or reason is empty or longer than 200 characters, the link is not an https address or is longer than 500 characters, the kind is not one of the allowed kinds, or the submitter already has 10 pending submissions.

#### Scenario: A city outside the trip is refused

- **WHEN** a friend submits a place in Surat
- **THEN** the submission is refused with a message naming the trip cities

#### Scenario: Too many pending submissions

- **WHEN** a friend with 10 pending submissions submits another
- **THEN** it is refused with a message that their earlier suggestions are still waiting for review

### Requirement: Submissions go live only after review

The system SHALL NOT show a submitted place on the site until Ankit has reviewed it, it has been matched to a Google place ID, and the site has been published. Reviewing SHALL mark each submission as added or not added.

#### Scenario: A pending submission is not on the site

- **WHEN** a friend has just submitted a place
- **THEN** the place does not appear in the published places until it is reviewed and loaded

#### Scenario: A reviewed submission is added

- **WHEN** Ankit accepts a submission and it is matched, loaded and published
- **THEN** the submission's status becomes added and the place appears on the site

### Requirement: People see their own submissions and status

The system SHALL let a signed-in person list their own submissions with each one's place name, city and status (pending, added or not added), and SHALL NOT let them list anyone else's submissions.

#### Scenario: A friend checks their submissions

- **WHEN** Ashish opens his submissions
- **THEN** he sees only the places he submitted, each with its status

### Requirement: Added places credit the person who recommended them

The system SHALL show a place added from a submission with "Recommended by" and the submitter's first name, and with their reason as its description. Places suggested by Ankit's own research SHALL keep the plain "Suggested" label.

#### Scenario: A friend's place on the site

- **WHEN** Hiral's "Laxmi Mishthan Bhandar" has been added
- **THEN** its card shows "Recommended by Hiral" and "Best ghewar in town"
