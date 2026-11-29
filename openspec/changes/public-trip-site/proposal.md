# Proposal

## Why

The trip page "India Trip - 2026-2027" lives as a claude.ai artifact. Ankit's Claude organization cannot share it by public link, and even a public link would let only signed-in Claude users vote. Ankit wants to post one link in a family WhatsApp group so that friends and family can open it on any phone, sign in with Google (or an emailed code) and heart the places they want to visit.

## What Changes

- A public, HTTPS trip site on AWS: the page, photos, credits and place data in a private S3 bucket served through a new CloudFront distribution (default `*.cloudfront.net` address; a custom domain is out of scope).
- Sign-in with Amazon Cognito (Essentials plan, us-east-2): "Continue with Google" and a passwordless one-time code by email, through Cognito managed login with the authorization code grant and PKCE. No passwords.
- An invite list: only email addresses Ankit adds can create an account; anyone can browse without signing in.
- A small voting API: API Gateway HTTP API with a Cognito JWT authorizer, one Lambda function and an on-demand DynamoDB table `dhaba-trip-votes`. A person can change only their own picks; everyone signed in sees everyone's picks with names.
- The page is adapted from the artifact: same design and features, with the claude.ai sharing calls replaced by the site's own sign-in and API.
- A publish script that exports Mumbai, Vadodara, Jaipur, Delhi and Agra places from staging, uploads the site to S3 and refreshes CloudFront.
- All infrastructure as CloudFormation templates in `infra/`, tagged `project=dhaba`.

Out of scope: WhatsApp sign-in (needs a Meta WhatsApp Business account, a verified number and paid messages; a later change), SMS codes (India sender registration), Apple sign-in, a custom domain, moving existing artifact hearts.

## Capabilities

### New Capabilities
- `trip-site`: the public trip site, who can browse, who can sign in and vote, what data it publishes, and how it is kept up to date.

### Modified Capabilities
None.

## Impact

- New AWS resources in the account (staging only): S3 bucket, CloudFront distribution with origin access control, Cognito user pool with a Google provider and managed login domain, HTTP API, two Lambda functions (votes, pre sign-up check), DynamoDB table, SSM parameter for the invite list, Secrets Manager secret for the Google client secret, log groups. Expected cost well under US$1 a month at about 20 users (Cognito free tier of 10,000 monthly active users covers Google and email sign-in; CloudFront, Lambda, API Gateway and DynamoDB stay in or near their free tiers).
- IAM: the `dhaba-deployer` policy must be extended by Ankit (as administrator) for CloudFormation, CloudFront, Cognito, API Gateway, DynamoDB and Secrets Manager on `dhaba-*` resources; `dhaba-deployer` cannot read its own policy, so the current policy is checked by Ankit first.
- Google Cloud: Ankit creates one OAuth web client in the existing Google Cloud project.
- New repo folders: `infra/` (templates) and `site/` (the page source); `db/` gains a site export.
- Privacy: anyone with the link sees the places, the saved reels' creator handles and place names, but not captions; names of who voted for what are shown only to signed-in, invited people.
