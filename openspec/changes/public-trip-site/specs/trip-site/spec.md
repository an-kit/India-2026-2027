# Spec Delta

## Purpose

A public trip site that friends and family open from one shared link, browse without signing in, and vote on after signing in with Google or an emailed code, limited to people on an invite list.

## ADDED Requirements

### Requirement: Anyone with the link can browse
The site SHALL serve the trip page, its photos, credits and place data over HTTPS to anyone with the link, without signing in.

#### Scenario: Browse without an account
- **WHEN** someone opens the link on a phone without signing in
- **THEN** they can switch cities, search, filter by craving, use Quick Pick to look through places, and open Google Maps links

#### Scenario: Plain HTTP is upgraded
- **WHEN** the site is requested over plain HTTP
- **THEN** the visitor is redirected to HTTPS

### Requirement: Only the trip cities are published
The site SHALL publish place data only for Mumbai, Vadodara, Jaipur, Delhi and Agra, and no other city's places SHALL be present in any published file.

#### Scenario: Other cities absent
- **WHEN** every published file is searched for a place in Toronto or Surat
- **THEN** none is found

### Requirement: Signing in uses Google or an emailed code, never a password
The site SHALL offer sign-in with a Google account and with a one-time code sent by email, and SHALL NOT ask anyone to create a password.

#### Scenario: Google sign-in
- **WHEN** an invited person chooses "Continue with Google" and approves
- **THEN** they return to the trip page signed in, with their name shown

#### Scenario: Email code sign-in
- **WHEN** an invited person enters their email and the code they received
- **THEN** they return to the trip page signed in

### Requirement: Only invited people can create an account
The site SHALL let a person create an account only if their email address is on Ankit's invite list, for both Google and email-code sign-in.

#### Scenario: Not on the list
- **WHEN** someone whose email is not on the invite list tries to sign in with Google
- **THEN** sign-in is refused with a message to ask Ankit for an invite, and no account is created

#### Scenario: Added later
- **WHEN** Ankit adds an email to the invite list
- **THEN** that person can sign in without any redeploy

### Requirement: Voting requires sign-in and each person changes only their own picks
The voting API SHALL accept requests only with a valid sign-in token from the site's user pool, SHALL store one list of picked places per person, and SHALL let a person change only their own list.

#### Scenario: Not signed in
- **WHEN** a request to save picks arrives without a valid token
- **THEN** it is rejected and nothing is stored

#### Scenario: Cannot change someone else's picks
- **WHEN** a signed-in person sends picks
- **THEN** they are saved under that person's own identity from the token, whatever the request body claims

### Requirement: Signed-in people see everyone's picks with names
The site SHALL show signed-in, invited people each place's heart count and the names of who picked it, and SHALL NOT expose names to visitors who are not signed in.

#### Scenario: Group picks
- **WHEN** two invited people heart the same place
- **THEN** each of them sees a count of 2 and both names for that place

#### Scenario: Names hidden from visitors
- **WHEN** someone who is not signed in browses the site
- **THEN** no voter names are sent to their browser

### Requirement: Publishing refreshes the site from the database
The publish step SHALL export the trip cities' places and suggestions from staging, upload the page, photos and data, and refresh the CDN, keeping existing votes.

#### Scenario: Delhi suggestions added
- **WHEN** Delhi suggestions are loaded into staging and the site is republished
- **THEN** Delhi shows its places on the site and every earlier vote is still there

### Requirement: No secrets in the repository or the page
The Google client secret SHALL be kept in AWS Secrets Manager and read by the infrastructure at deploy time, and the page SHALL contain only public identifiers (user pool, app client and API addresses).

#### Scenario: Repository scan
- **WHEN** the repository and the published files are searched for the Google client secret
- **THEN** it is not found
