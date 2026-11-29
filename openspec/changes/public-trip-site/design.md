# Design

## Context

See proposal.md. The current page is a claude.ai artifact (`https://claude.ai/artifact/6LTjutTbe5rDnGSozHoVdW`): `index.html`, `places.json` (157 places in the trip cities), `credits.json` and 35 Wikimedia Commons photos under `img/`, about 2.7 MB. It uses `window.claude.use("db")` and `use("user")` for hearts; those calls are replaced here. Staging (us-east-2) has Aurora `dhaba-staging` reached with IAM auth by `dhaba-deployer`, who cannot read its own IAM policy (`iam:ListPolicies` was denied on 2026-11-28). The handoff records the policy as scoped to `dhaba-*` S3, Lambda, RDS, logs, `/dhaba/*` SSM, tagged security groups and its own budget, with a deny on Ankit's five existing CloudFront distributions.

## Goals / Non-Goals

**Goals:** one WhatsApp-friendly HTTPS link; invited people sign in with Google or an email code and vote; near-zero cost; everything as CloudFormation.

**Non-Goals:** WhatsApp or SMS sign-in, custom domain, production environment, offline mode, reusing artifact hearts.

## Decisions

- **Two CloudFormation stacks**, both tagged `project=dhaba`:
  - `dhaba-trip-site-staging` in us-east-2: private S3 bucket `dhaba-trip-site-staging` (block public access, SSE-S3, TLS-only bucket policy), CloudFront distribution with origin access control, default certificate, HTTPS redirect, a response-headers policy (HSTS, `X-Content-Type-Options`, `frame-ancestors 'none'`, a Content-Security-Policy allowing only self, Google Fonts, the API and the Cognito domain), and `index.html` cache short while `img/` caches long.
  - `dhaba-trip-auth-staging` in us-east-2: Cognito user pool on the Essentials plan with email as username, passwordless `EMAIL_OTP` as an allowed first factor and no password sign-up, a Google identity provider (scopes `openid email profile`, attributes `email`, `name`, `picture`), a Cognito prefix domain for managed login, a public app client (no secret, code grant with PKCE, callback and sign-out URLs = the CloudFront address), a pre sign-up Lambda that allows only emails in the SSM parameter `/dhaba/trip/invite-list` (StringList, read at each sign-up, so adding a person needs no redeploy), an HTTP API with a JWT authorizer (issuer = user pool, audience = app client), a votes Lambda (Python 3.12, `dhaba-trip-votes-staging`, IAM role with the existing `DhabaWorkloadBoundary`), a DynamoDB on-demand table `dhaba-trip-votes-staging` (partition key `sub`), and log groups with 14-day retention.
  Alternative considered: Amplify Gen2. Rejected: adds a framework and build pipeline for a one-page site; CloudFormation matches the project rule.
- **Email codes** use Cognito's default email sender at first. Its daily sending limit is low (verify the current number in the Cognito quotas page before launch); about 20 people signing in a few times is expected to fit. Moving to SES is a later step if it does not.
- **Google client secret** is created by Ankit in Google Cloud and stored by Ankit as a Secrets Manager secret `dhaba/trip/google-oauth` following the project's secret rules (the agent never reads it). The auth template reads it with a `{{resolve:secretsmanager:...}}` dynamic reference.
- **Votes API:** `GET /votes` returns `[{sub, name, places}]` for everyone (signed-in only, since the route is behind the authorizer); `PUT /votes/me` with `{places: [ids]}` writes the caller's own item using `sub` and `name` from the validated token, never from the body; place ids are integers, at most 500, deduplicated. CORS allows only the CloudFront origin.
- **Page:** `site/index.html` is the artifact page with the `window.claude` calls replaced by a small module: sign-in button, PKCE login redirect to managed login, token exchange, tokens kept in `sessionStorage` (low-value data; refresh token rotation on, access token lifetime 60 minutes), `GET /votes` after sign-in, `PUT /votes/me` on each heart. Not signed in: hearts show a "Sign in to vote" prompt; browsing works fully. `site/config.json` holds only public ids and URLs, written from the stack outputs at publish time.
- **Publish:** `db/publish_site.py` exports trip-city places (same query as the artifact export, filtered to the trip cities), writes `places.json`, syncs `site/` and the photos to the bucket with content types and cache headers, and creates a CloudFront invalidation for `/index.html`, `/places.json` and `/config.json`. Photos and credits are copied from the artifact build into `site/img/` and `site/credits.json`.
- **IAM additions** (applied by Ankit as administrator to `DhabaDeployer`, after he exports and checks the current policy): `cloudformation:*` on stacks `dhaba-*`; CloudFront create/update/get/tag/invalidate distributions, origin access controls and response-headers policies, scoped to resources tagged `project=dhaba` where the service supports it, keeping the existing deny; `cognito-idp:*` on user pools tagged `project=dhaba` plus `CreateUserPool`/`TagResource` with a request tag condition; `apigateway:*` on APIs tagged `project=dhaba`; `dynamodb:*` on `table/dhaba-*`; `secretsmanager:DescribeSecret` on `dhaba/*` (no `GetSecretValue`; CloudFormation resolves the reference); `iam:CreateRole`/`PutRolePolicy`/`PassRole` only for `dhaba-*` roles with the `DhabaWorkloadBoundary` boundary (likely already present). The exact JSON is produced in task 1.1 for review.

## Risks / Trade-offs

- [Google sign-in shows "unverified app" to users] → Keep the OAuth consent screen in "testing" with the invitees added as test users, or publish it with only basic scopes (`openid email profile` usually need no verification); decide with Ankit in task 2.1.
- [Anyone with the link sees saved places] → Accepted by Ankit; captions are never published; voter names need sign-in.
- [Default Cognito email limit] → Most people will use Google; switch to SES if codes stop arriving.
- [Cost surprises] → Everything is on-demand; the existing account budget alert stays; a `dhaba-trip` cost tag is used.
- [Two places to change the page (artifact and site)] → After launch the site is the source of truth; the artifact stays as an internal copy.

## Migration Plan

1. Ankit extends IAM and creates the Google client and secret.
2. Deploy `dhaba-trip-auth-staging`, then `dhaba-trip-site-staging` (the CloudFront address is needed for callback URLs; the auth stack is updated with it after the site stack exists).
3. Publish the site, add the first invitees, test, share the link.
Rollback: delete both stacks (the bucket is emptied first); nothing else in the account depends on them.

## Open Questions

- Keep the Google consent screen in testing mode (each invitee also added in Google Cloud) or publish it. Decided in task 2.1; does not change the templates.

## Decision: custom domain on an-kit.it.com

- The site is served at `https://india26.an-kit.it.com` and sign-in at `https://login.india26.an-kit.it.com`, so no AWS or Cognito host name, and no personal name, shows in the address bar or on Google's sign-in screen.
- DNS stays at Cloudflare (the domain is registered at Namecheap; its nameservers are Cloudflare's). Records are DNS only (grey cloud) so ACM validation and CloudFront TLS work; no Route 53 hosted zone, so no monthly cost.
- One ACM public certificate in us-east-1 covers both names (CloudFront and Cognito custom domains require us-east-1). It lives in its own stack, `dhaba-trip-cert-staging`, because the other stacks are in us-east-2.
- A user pool can hold a prefix domain and a custom domain at once, so the custom sign-in domain is added beside `india-trip-2026` with no sign-in downtime; the prefix stays as a fallback.
- Cognito needs the parent `india26.an-kit.it.com` to resolve to an address, so the site CNAME must exist before the custom sign-in domain is created.
- Creating a Cognito custom domain needs `cloudfront:UpdateDistribution` on `*` (Cognito configures an AWS-managed distribution with the caller's permissions); this is the one broad grant, kept in its own small policy.

## Decision: browsing stays open

- Anyone with the link can browse the trip cities' places; signing in (invite list only) is needed to heart places and to see who picked what. Confirmed by Ankit on 2026-11-28.
- The invite check runs at account creation only. Removing an email from the list does not lock out an account already created; disable it with `aws cognito-idp admin-disable-user` if needed.


## Decision: CloudFront flat-rate Free plan against bot traffic

- On pay-as-you-go, a bot repeatedly downloading the photos could pass the always-free 1 TB and bill per GB; budgets only alert. The flat-rate Free plan ($0) never bills overages, and requests blocked by WAF or DDoS protection don't count toward its 1M requests / 100 GB allowance.
- The plan requires a dedicated WAF web ACL (CLOUDFRONT scope, us-east-1, at most 5 rules). Rules: a per-IP rate limit (500 requests per 5 minutes, about 15 full page loads), AWS IP reputation list, AWS known bad inputs. No anonymous-IP rule, so friends on VPNs are not blocked.
- The web ACL lives in its own us-east-1 stack, `dhaba-trip-edge-staging`. Outside a plan it bills about $9 a month, so it is attached and the subscription created in the same session; if the account is ineligible it is removed.
- The subscription is created with `aws pricing-plan-manager create-subscription` unless a CloudFormation resource type for it is confirmed in the account; it is recorded in `infra/README.md` either way.
- The votes API is not behind CloudFront and is not covered; its stage throttle (10 requests a second, burst 20) bounds it.
- Outcome (2026-11-28): the Free plan rejected the distribution twice ("not eligible for this subscription tier", no reason given). It was accepted after switching to the AWS managed SecurityHeadersPolicy (the Free tier allows no custom response header policies) and PriceClass_All. Both stay required while on the plan.

## Decision: Agra joins the trip cities (2026-11-29)

- Ankit added Agra to the published cities. Its 13 researched suggestions (Taj Mahal, Agra Fort, Mehtab Bagh, Panchhi Petha and others) were already loaded; publishing now includes them.
- The city banner uses a Wikimedia Commons photo of the Taj Mahal (CC BY-SA 4.0, credited in the page); the city colour is a deep purple, distinct from the other four.
- The add-a-place form (change friend-place-submissions) still accepts only the first four cities until its API's city list is updated and redeployed.
