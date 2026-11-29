# Design

## Context

- The site (`site/`) signs people in with Cognito (Google or emailed code, invite list only) and calls an HTTP API with a JWT authorizer. Today the API has `GET /votes` and `PUT /votes/me`, served by one inline Lambda (`infra/lambda/votes.py`) and a DynamoDB table keyed by `sub`.
- The Lambda role's permissions boundary `DhabaWorkloadBoundary` allows `dynamodb:Scan` and `dynamodb:PutItem` on `table/dhaba-*` (added for votes). It does not allow `Query` or `UpdateItem`.
- Suggestions are loaded from reviewed JSON files by `db/load_suggestions.py` into `suggestions` (with `reason`, `sources`, `suggested_by`), after `db/match_places.py` proposes Google place IDs. `db/publish_site.py` exports suggestions with the places.

## Goals / Non-Goals

**Goals:** invited people can submit a place in a minute from their phone; nothing goes live unreviewed; contributors get credit; reuse sign-in, the API, and the suggestions pipeline.

**Non-goals:** live editing of places by friends; friends approving or seeing each other's pending submissions; photo uploads; Instagram export imports (a later change).

## Decisions

### Storage: a separate submissions table

New table `${StackName}-submissions` (on demand, point-in-time recovery, `DeletionPolicy: Retain`), key `sub` (partition) + `id` (sort, a time-ordered id). Attributes: `name`, `city`, `kind`, `area`, `reason`, `link`, `first_name`, `status` (`pending`, `added`, `not_added`), `submitted_at`, and `reviewed_at`. Email is never stored. Alternative considered: a second item type in the votes table; rejected so votes stay one item per person and a mistake in one can't touch the other.

### API: a second small Lambda

`infra/lambda/submissions.py`, inlined by `infra/build.py` like the others (under the 4 KB limit), behind the existing JWT authorizer:

- `POST /submissions`: validates (trip cities: Mumbai, Vadodara, Jaipur, Delhi, Agra; name and reason 1 to 200 characters; https link up to 500; kind from the five types; area up to 80), counts the caller's pending items, and writes one item with `PutItem`. Identity and first name come from the token claims, never from the request body.
- `GET /submissions/me`: returns the caller's items, newest first.

Both use only `PutItem` and `Scan` (filtered by `sub`), so the existing boundary is enough and the deployer needs no new IAM policy. The table stays tiny (tens of items), so a filtered scan is cheap. The stage throttle (10 requests a second, burst 20) applies.

### Review: a script, not an admin page

`db/review_submissions.py`, run by Ankit (or Claude on his say-so) as `dhaba-deployer`:

- `list`: prints pending submissions (first name, city, place, reason, link).
- `draft --accept ID... --reject ID...`: writes `db/suggestions/friends-<date>.draft.json` in the existing suggestions format, with `suggested_by` = first name, `reason` = the friend's reason, `sources` = [link], status `draft`; marks rejected items `not_added`.
- `mark-added FILE`: after the draft is matched and loaded, marks the matching submissions `added`.

Then the usual path: `match_places.py` (needs Google quota), review, `load_suggestions.py`, `publish_site.py`. This keeps the place-ID-only rule and Ankit's control. Alternative considered: a review page in the site for Ankit; rejected for now (needs an admin role in Cognito and more code for one reviewer).

### Site

- A "+ Add a place" button in Explore (and on Our Picks when empty), shown only when signed in; signed-out people see "Sign in to add a place".
- A bottom sheet form with the fields above; the city defaults to the current city. After sending: a toast "Thanks! Ankit will review it" and the "Your suggestions" list updates.
- "Your suggestions" lists the person's submissions with a status chip.
- `publish_site.py` adds `suggested_by` to each suggestion (`sug.b`); cards show "Recommended by <name>" when it is a person, and "Suggested" when it is `claude`.
- The page's Content-Security-Policy already allows the API host; no change.

## Risks / Trade-offs

- **Free text from friends**: it's shown only after review, set with `textContent` in the page, and length-limited.
- **Google quota**: each accepted submission costs one Text Search at matching time; batches wait for quota like other drafts.
- **First name collisions** (two Ashishes): acceptable for a family group; the account id stays with the submission.
- **Filtered scans** grow linearly; fine at this size, revisit with a `Query` (and a boundary change) if it ever grows past a few thousand items.
