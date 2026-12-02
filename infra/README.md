# Trip site infrastructure

The shared trip page at **https://india26.an-kit.it.com**: friends browse the saved places and, once signed in, heart the ones they'd go to. Planned in the OpenSpec change `public-trip-site`.

Everything runs as the IAM user `dhaba-deployer` (AWS CLI profile `dhaba`). Never use the root account. IAM changes that the deployer cannot make itself are applied by Ankit as admin.

## What is where

```
 browser --> india26.an-kit.it.com  (Cloudflare DNS, DNS only) --> CloudFront + WAF (Free plan) --> private S3 bucket
         --> login.india26...       (Cloudflare DNS, DNS only) --> Cognito managed login --> Google / email code
         --> API Gateway (JWT check) --> votes Lambda --> DynamoDB votes table
```

| Stack | Region | Template | Holds |
|---|---|---|---|
| `dhaba-trip-cert-staging` | us-east-1 | `trip-cert.yaml` | One ACM certificate for `india26.an-kit.it.com` and `login.india26.an-kit.it.com` |
| `dhaba-trip-edge-staging` | us-east-1 | `trip-waf.yaml` | WAF firewall for the site and its CloudFront flat-rate **Free plan** subscription |
| `dhaba-trip-site-staging` | us-east-2 | `trip-site.yaml` | S3 bucket, CloudFront distribution, security headers |
| `dhaba-trip-auth-staging` | us-east-2 | `build/trip-auth.yaml` (built from `trip-auth.src.yaml`) | Cognito user pool, Google sign-in, invite list, votes API, Lambdas, votes table |

Other pieces:

- **DNS**: `an-kit.it.com` is registered at Namecheap, but its DNS is **Cloudflare**. Every record for AWS must be **DNS only (grey cloud)**. Keep the two `_...acm-validations.aws` records for good; ACM renews the certificate through them.
- **Google sign-in**: OAuth client `45893786232-ag4djnrpt...` in Google Cloud project `enduring-victor-508914-a3`. Its redirect URI must be `https://login.india26.an-kit.it.com/oauth2/idpresponse`. Its secret lives in Secrets Manager as `dhaba/trip/google-oauth` (keys `client_id`, `client_secret`) and reaches CloudFormation only through a dynamic reference. Never print it.
- **Deployer permissions**: managed policies `DhabaTripSite` (`iam/dhaba-trip-site-policy.json`) and `DhabaTripEdge` (`iam/dhaba-trip-edge-policy.json`), plus inline policy `DhabaTripDomain` (`iam/dhaba-trip-domain-policy.json`). Lambda roles use the permissions boundary `DhabaWorkloadBoundary`.
- **Privacy**: no family members' names in titles, domains, prefixes, descriptions or the Google app name. Search `site` and `infra` for them before publishing or creating any resource.

## Everyday tasks

All commands run from the project root.

### Publish the site (after changing the page or the places)

```bash
db/.venv/bin/python db/publish_site.py --dry-run
```

```bash
db/.venv/bin/python db/publish_site.py
```

The script exports only Mumbai, Vadodara, Jaipur and Delhi from staging (read-only), writes `site/config.json` from the stack outputs, refuses to publish if the page's Content-Security-Policy doesn't allow the API and sign-in hosts, uploads to S3 and refreshes CloudFront. Changes show within about a minute. Votes are never touched.

### See who is invited

```bash
aws ssm get-parameter --name /dhaba/trip/dhaba-trip-auth-staging/invite-list --profile dhaba --region us-east-2 --query Parameter.Value --output text
```

### Invite someone

Copy the current list from the command above, add the new email at the end (comma separated, no spaces), and write the **whole** list back. `put-parameter` replaces the list; it does not append.

```bash
aws ssm put-parameter --name /dhaba/trip/dhaba-trip-auth-staging/invite-list --type StringList --overwrite --profile dhaba --region us-east-2 --value "first@example.com,second@example.com"
```

It takes effect immediately; no deploy. Then read the list back to check. People not on the list who try to sign up see "This trip page is invite-only".

### Review places your friends suggested

Signed-in friends can tap **+ Add a place** on the site. Their suggestions wait in a review queue (DynamoDB table `dhaba-trip-auth-staging-submissions`) and never appear on the site until you add them. Each friend sees their own suggestions as waiting, added or not added.

1. See what's waiting:

   ```bash
   db/.venv/bin/python db/review_submissions.py list
   ```

2. Accept and reject by id. Accepted ones go into a suggestions draft credited to the friend; rejected ones are marked "not added":

   ```bash
   db/.venv/bin/python db/review_submissions.py draft --accept 1764400000000-ab12 --reject 1764400000001-cd34
   ```

3. Match, review and load the draft like any other suggestions file (`db/match_places.py`, then save it as `db/suggestions/friends-<date>.json` with each status decided, then `db/load_suggestions.py`). Google Text Search calls count against the daily quota.

4. Tell each friend's list the outcome, then publish:

   ```bash
   db/.venv/bin/python db/review_submissions.py mark-added db/suggestions/friends-2026-11-29.json
   ```

   ```bash
   db/.venv/bin/python db/publish_site.py
   ```

Added places show "Recommended by <first name>" with the friend's reason. Each person can have at most 10 suggestions waiting; the queue stores first names, never emails.

### Add details and places from a new reel export

When another agent watches the reels again and hands over an enriched export (dishes, tips, price, hours, area, confidence):

1. Copy it into the git-ignored `exports/` folder (it holds full captions, so never commit it).
2. Build from the **current** database (rebuild if anything was loaded since the last build, or older areas get overwritten):
   ```bash
   db/.venv/bin/python db/reel_details.py exports/enhanced-reels.json --sheet /path/outside/repo/reel-review.md
   ```
   This writes `db/mentions/reels-details.json` (Try, tips, price and hours for places already on the site), `db/mentions/reels-new.draft.json` (new places) and `db/areas/reels-<city>.json`, and refuses to write if any post would lose a mention. Read the review sheet, then delete it.
3. Load the details and areas, then publish:
   ```bash
   db/.venv/bin/python db/load_mentions.py db/mentions/reels-details.json
   db/.venv/bin/python db/load_areas.py db/areas/reels-mumbai.json   # and each other city file
   ```
4. New places: `db/match_places.py db/mentions/reels-new.draft.json --dry-run` gives the number of Google calls; match in batches of at most 100 with `--review /path/outside/repo/...`, pick the right result for each place (or leave it unmatched), write `db/mentions/reels-new.json`, load it, reload the reel area files, and delete the review sheets. For a place already in the database, copy its stored name, type and area into the file, because loading overwrites them.
5. Before publishing, run `publish_site.py --dry-run` and diff `site/places.json` against the live copy: only new places should appear, and no existing name or area should change.

## Deploying infrastructure changes

Always preview with a change set, read what it will change, then execute.

### Sign-in and votes stack

The Lambda code lives in `lambda/` and is inlined at build time. Run the tests and build first; never edit `build/trip-auth.yaml` by hand.

```bash
python3 -I -m pytest infra/lambda -q
```

```bash
python3 -I infra/build.py
```

```bash
aws cloudformation create-change-set --stack-name dhaba-trip-auth-staging --change-set-name my-change --template-body file://infra/build/trip-auth.yaml --capabilities CAPABILITY_NAMED_IAM CAPABILITY_IAM --parameters ParameterKey=SiteUrl,UsePreviousValue=true ParameterKey=DomainPrefix,UsePreviousValue=true ParameterKey=CustomLoginDomain,UsePreviousValue=true ParameterKey=LoginCertificateArn,UsePreviousValue=true ParameterKey=GoogleSecretName,UsePreviousValue=true --profile dhaba --region us-east-2
```

```bash
aws cloudformation describe-change-set --stack-name dhaba-trip-auth-staging --change-set-name my-change --query "Changes[].ResourceChange.[Action,LogicalResourceId,Replacement]" --output text --profile dhaba --region us-east-2
```

```bash
aws cloudformation execute-change-set --stack-name dhaba-trip-auth-staging --change-set-name my-change --profile dhaba --region us-east-2
```

If the preview says "didn't contain changes", the repo already matches what is deployed; delete it with `aws cloudformation delete-change-set --stack-name dhaba-trip-auth-staging --change-set-name my-change --profile dhaba --region us-east-2`.

The site stack works the same way with `infra/trip-site.yaml`, stack `dhaba-trip-site-staging`, and parameters `SiteDomain` and `CertificateArn` (both `UsePreviousValue=true`).

Things to know:

- **Votes table** has `DeletionPolicy: Retain` and point-in-time recovery. A `Replacement: True` on `VotesTable` in a change set means stop and rethink.
- **Changing the sign-in address**: a user pool holds one prefix domain and one custom domain. To change the prefix, update once with `DomainPrefix` empty, then again with the new prefix. A new custom domain needs its parent name to resolve first, its CNAME in Cloudflare (target in the `LoginCloudFrontTarget` output), the Google redirect URI updated, and the page's CSP updated before publishing.
- **Changing the site address**: needs a certificate covering it in us-east-1, the `SiteDomain` update, a matching `SiteUrl` on the auth stack (sign-in return address and API CORS), then a publish.

## Bots and the bill

The site distribution is on the **CloudFront flat-rate Free plan** ($0 a month): 1 million requests and 100 GB a month, and **no overage charges ever**. Past the allowance the site may get slower, never more expensive. Requests the firewall or DDoS protection blocks don't count toward the allowance. AWS emails at 50%, 80% and 100% of it.

The firewall (WAF web ACL `dhaba-trip-edge-staging-site`, included in the plan) has three rules: one address may make 500 requests in 5 minutes (a page load is about 30), AWS's bad-IP reputation list, and AWS's known-bad-input patterns. There is no VPN-blocking rule, so friends on VPNs get in.

Rules the Free plan imposes on the distribution (a change that breaks one makes the plan reject it):

- Price class must be **All** (PriceClass_200 was refused).
- Only **AWS managed** response headers policies; the site uses `Managed-SecurityHeadersPolicy`. The Content-Security-Policy lives in `site/index.html`.
- At most 5 WAF rules, 5 cache behaviors, no access logs, and the web ACL can't be removed or shared while subscribed.
- At most 3 Free plans per account; two are used (this site and another project's distribution).

Check the plan:

```bash
aws pricing-plan-manager list-subscriptions --profile dhaba --region us-east-1 --query "subscriptionSummaries[].[planTier,status,resourceArns[0]]" --output text
```

To leave the plan, set the edge stack's `SiteDistributionId` back to empty (Free plans cancel immediately), then remove `WebAclArn` from the site stack and delete the edge stack; otherwise the firewall bills about $9 a month on its own.

The votes API is not behind CloudFront and not on the plan; its throttle (10 requests a second, burst 20) and the sign-in check bound it.

## Costs

A small group (about 20 people) stays at roughly **US$0.50 a month**, and bot traffic to the site can't raise it (see above). These are estimates from the AWS free tiers and list prices; check the current pricing pages before relying on them.

| Piece | Expected cost |
|---|---|
| Secrets Manager (1 secret) | about $0.40 a month |
| Cognito Essentials | free up to the monthly active user free tier |
| CloudFront and WAF | $0, flat-rate Free plan, no overages |
| S3, DynamoDB on demand, Lambda | within the always-free tiers at this traffic |
| HTTP API | free tier for the first 12 months, then about $1 per million calls |
| CloudWatch logs | cents |
| ACM certificate, Cognito custom domain, Cloudflare DNS | free |

The staging Aurora database behind the places data is billed separately and is not part of the trip site.

## When something breaks

| Symptom | Likely cause | Check |
|---|---|---|
| Google says `redirect_uri_mismatch` | The OAuth client lacks the sign-in redirect URI, or the change hasn't reached Google yet (minutes to hours) | Google Cloud Credentials, client `45893786232-ag4djnrpt...` |
| "This trip page is invite-only" | Email not on the invite list | The invite-list command above |
| Hearts don't save | Signed out, or opened from an old address the API doesn't allow | Use https://india26.an-kit.it.com only |
| Site shows an old version | CloudFront cache | Re-run the publish, wait a minute |
| A stack fails with AccessDenied | The deployer lacks a permission | Read the exact action from the stack events; Ankit updates the policy as admin |
