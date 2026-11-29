# Tasks

## 1. Permissions (Ankit, as administrator)

- [x] 1.1 Produce the exact `DhabaDeployer` policy addition from design.md and the commands for Ankit to export the current policy, and verify Ankit has applied it by running read-only `describe`/`list` calls for CloudFormation, CloudFront, Cognito, API Gateway and DynamoDB as `dhaba-deployer` without AccessDenied

## 2. Google sign-in client (Ankit)

- [x] 2.1 Give Ankit step-by-step instructions to create the Google OAuth web client and consent screen and to store the client secret in Secrets Manager as `dhaba/trip/google-oauth` following the project's secret rules, and verify the secret exists with `describe-secret` only (never reading its value)

## 3. Infrastructure

- [x] 3.1 Write `infra/trip-auth.yaml` (user pool, Google provider, managed login domain, app client, pre sign-up Lambda, invite-list parameter, HTTP API, JWT authorizer, votes Lambda, DynamoDB table, log groups) and verify it passes `cfn-lint` and `aws cloudformation validate-template`
- [x] 3.2 Write `infra/trip-site.yaml` (bucket, origin access control, CloudFront distribution, response-headers policy) and verify it passes `cfn-lint` and `validate-template`
- [x] 3.3 Write the pre sign-up and votes Lambda code with unit tests for: unknown email refused, invited email allowed, PUT stores under the token's `sub` ignoring the body, invalid place ids rejected; verify the tests pass locally
- [ ] 3.4 After Ankit approves the itemised resource list and cost estimate, deploy both stacks to us-east-2 and verify their outputs (site URL, user pool id, app client id, API URL, managed login domain)

## 4. Site

- [ ] 4.1 Create `site/` from the artifact page, replacing the claude.ai calls with PKCE sign-in and the votes API, and verify the script parses and that browsing works with no sign-in in a local preview
- [ ] 4.2 Write `db/publish_site.py` (export trip cities, write `config.json` from stack outputs, upload with content types and cache headers, invalidate CloudFront), and verify a published file listing contains no city other than the four
- [ ] 4.3 Publish, add Ankit's email to the invite list, and verify end to end on a phone: browse signed out, sign in with Google, sign in with an email code, heart a place, see it from a second invited account, and confirm a non-invited Google account is refused

## 5. Documentation

- [ ] 5.1 Document deploy, publish, inviting people and costs in `infra/README.md`, and verify the publish and invite commands run as written

## Workflow follow-up

- Share the link in the WhatsApp group once 4.3 passes.
- Archive this change after the group has used it.
- Later change: WhatsApp sign-in via WhatsApp Business messaging, if wanted.
