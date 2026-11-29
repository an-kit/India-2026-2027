# Handoff: Dhaba Finder (personal app) → Claude Code

## Goal
Personal app to find dhabas and highway-adjacent Indian restaurants along Ankit's own drives, starting from Columbus, OH. Curated layer on top of Google Maps: route/exit-based search, verified stops, labels (dhaba in truck stop / standalone dhaba / highway Indian / counter), attributes Google lacks (truck/RV parking, open late, thali, veg-only, chai, languages), and "last confirmed open" freshness.

## Decisions made
- Personal project. Covers all highway Indian food but labels each stop by category.
- Mobile-first PWA first; Capacitor wrap later only if needed.
- Data model is built on road segments, not whole trips. Stops are stored once and linked to exits.
- Google Places: only `google_place_id` is stored permanently. Live hours/ratings fetched on tap. Candidate rows purged after 30 days unless promoted.
- Country-aware from day one (US + Canada): miles stored, km displayed in Canada; price level 1–3 instead of currency.
- Trips Ankit drives: Columbus → Chicago (I-70 W → I-65 N via Indianapolis, assumed), Columbus → NJ (PA Turnpike, and I-70 → I-81 → I-78), Columbus → Toronto (Buffalo or Detroit crossing, not yet decided).
- Seeding order: Columbus → Chicago, then NJ via I-81/I-78, then Toronto.
- Target AWS shape: PWA on S3 + CloudFront, Lambda + API Gateway (HTTP API), Postgres, Places key in SSM under `/dhaba/`. Region us-east-2.

## Artifacts (in the project folder; do not re-derive)
- `dhaba_schema.sql` — full schema: corridors, segments, exits, stops, stop_exits, verifications, trips, trip_segments, `trip_stops` view.
- `seed_columbus_chicago.sql` — corridors/segments/trip for Columbus → Chicago, plus `candidates` review table.
- `seed_candidates.py` — `exits` step loads exits from OpenStreetMap (Overpass); `search` step queries Places (New) around each exit into `candidates`. Has `--dry-run` and `--max-calls` (default 300). Only syntax-checked so far; never run against live services.

## AWS state (done this session)
Created via the root-signed-in connection, with Ankit's explicit one-time approval, all tagged `project=dhaba`:
- IAM policy `DhabaWorkloadBoundary` — permissions boundary for any `dhaba-*` Lambda role.
- IAM policy `DhabaDeployer` — scoped to `dhaba-*` S3/Lambda/RDS/logs, `/dhaba/*` SSM, tagged security groups, its own budget; explicit Deny on Ankit's 5 existing CloudFront distributions (clawdyai.com, haridhamoh.org prod/staging, two unnamed); guards against editing its own user/policies or removing role boundaries.
- IAM user `dhaba-deployer` with `DhabaDeployer` attached, no access keys. Ankit set the console password and MFA himself.

## Blocker (start here)
`aws login --profile dhaba` as `dhaba-deployer` fails with a generic 400. Cause confirmed with IAM policy simulator: the user lacks `signin:AuthorizeOAuth2Access` and `signin:CreateOAuth2Token`.
Fix: attach AWS-managed policy `arn:aws:iam::aws:policy/SignInLocalDevelopmentAccess` to `dhaba-deployer`. Ankit either does it in the IAM console or explicitly approves the agent doing it. Then rerun `aws login --profile dhaba` (private browser window), and verify with `aws sts get-caller-identity --profile dhaba` that the ARN is `user/dhaba-deployer`, not root.

## Rules for the next session
- Do NOT create or modify resources while signed in as root. Root was used once, with approval, only for the IAM setup above.
- Any MCP `aws-mcp` entry must point at the `dhaba` profile via `AWS_MCP_PROXY_PROFILES`.
- Staging first with synthetic data; production needs separate explicit approval.
- Budget conflict to resolve before creating a database: account-wide budget is $25/month and other apps already run in the account. Options: RDS smallest instance (~$12–20/mo), Aurora Serverless v2 with scale-to-zero + Data API (no VPC plumbing for Lambda; the boundary already allows rds-data), or Postgres on Ankit's Ubuntu box. Get Ankit's choice and create a `dhaba-*` budget + alert first.
- Match existing bucket naming: `dhaba-<purpose>-staging` / `-production`.

## Next steps after the blocker
1. Ankit picks the database option; create budget + alert.
2. Propose staging build with itemized resources and monthly cost estimate; wait for approval.
3. Create the database, apply `dhaba_schema.sql` then `seed_columbus_chicago.sql`.
4. Run `seed_candidates.py exits`, check exit counts per segment look sane, then `search --dry-run`, then `search` once Ankit has a Places key restricted to Places API (New) stored in SSM.

## Suggested skills
- AWS Agent Toolkit skills (installed with the toolkit) for the deploy work.
- `implement-spec` once the staging build plan is approved.
- `diagnosing-bugs` if the login or seeding steps fail again.
