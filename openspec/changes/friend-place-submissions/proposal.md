# Proposal

## Why

The trip site shows only places from Ankit's own saved reels plus a few researched suggestions. The friends and family going on the trip have their own favourites, but today the only way to add one is to send Ankit a link and wait for him to pass it on. A simple "add a place" form on the site lets every invited person contribute, while Ankit keeps control of what goes live.

## What Changes

- Signed-in (invited) people see a **"+ Add a place"** button on the site. The form asks for the city (one of the four trip cities), the place name, what's good there, a link (Instagram, YouTube, Google Maps or any web page), and optionally the kind of place and area.
- Submissions go into a **review queue**, not straight onto the site. Each person can see their own submissions and whether each is pending, added or not added.
- Ankit reviews the queue with a script that turns accepted submissions into a suggestions draft. The existing pipeline then matches each one to a Google place ID, loads it and publishes it.
- Added places show **"Recommended by <first name>"** and the friend's reason on the site, instead of the plain "Suggested" tag.
- Limits keep it tidy: invited people only, short text fields, an https link, at most 10 pending submissions per person, and the API's existing throttle.

## Capabilities

### New Capabilities

- `place-submissions`: invited people submitting places for the trip, the review queue and its statuses, and crediting the person who recommended a place.

### Modified Capabilities

None. The trip site's own requirements live in the open `public-trip-site` change and stay unchanged; this adds a separate capability.

## Impact

- Infrastructure (auth stack): a new DynamoDB table for submissions, a small Lambda behind the existing JWT authorizer with `POST /submissions` and `GET /submissions/me`, and its log group and role (with the existing permissions boundary). No new IAM policy for the deployer.
- Site: the form and "your submissions" list in `site/index.html` and `site/app.js`; the "Recommended by" label.
- Data: suggestions created from submissions carry `suggested_by` set to the friend's first name; `db/publish_site.py` passes it to the page.
- New script: `db/review_submissions.py` (list pending, write a suggestions draft, mark added or not added).
- Cost: on-demand DynamoDB and Lambda at this volume stay within free tiers.
