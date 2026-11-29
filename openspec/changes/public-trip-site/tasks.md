# Tasks

## 1. Permissions (Ankit, as administrator)

- [x] 1.1 Produce the exact `DhabaDeployer` policy addition from design.md and the commands for Ankit to export the current policy, and verify Ankit has applied it by running read-only `describe`/`list` calls for CloudFormation, CloudFront, Cognito, API Gateway and DynamoDB as `dhaba-deployer` without AccessDenied

## 2. Google sign-in client (Ankit)

- [x] 2.1 Give Ankit step-by-step instructions to create the Google OAuth web client and consent screen and to store the client secret in Secrets Manager as `dhaba/trip/google-oauth` following the project's secret rules, and verify the secret exists with `describe-secret` only (never reading its value)

## 3. Infrastructure

- [x] 3.1 Write `infra/trip-auth.yaml` (user pool, Google provider, managed login domain, app client, pre sign-up Lambda, invite-list parameter, HTTP API, JWT authorizer, votes Lambda, DynamoDB table, log groups) and verify it passes `cfn-lint` and `aws cloudformation validate-template`
- [x] 3.2 Write `infra/trip-site.yaml` (bucket, origin access control, CloudFront distribution, response-headers policy) and verify it passes `cfn-lint` and `validate-template`
- [x] 3.3 Write the pre sign-up and votes Lambda code with unit tests for: unknown email refused, invited email allowed, PUT stores under the token's `sub` ignoring the body, invalid place ids rejected; verify the tests pass locally
- [x] 3.4 After Ankit approves the itemised resource list and cost estimate, deploy both stacks to us-east-2 and verify their outputs (site URL, user pool id, app client id, API URL, managed login domain)

## 4. Site

- [x] 4.1 Create `site/` from the artifact page, replacing the claude.ai calls with PKCE sign-in and the votes API, and verify the script parses and that browsing works with no sign-in in a local preview
- [x] 4.2 Write `db/publish_site.py` (export trip cities, write `config.json` from stack outputs, upload with content types and cache headers, invalidate CloudFront), and verify a published file listing contains no city other than the four
- [ ] 4.3 Publish, add Ankit's email to the invite list, and verify end to end on a phone: browse signed out, sign in with Google, sign in with an email code, heart a place, see it from a second invited account, and confirm a non-invited Google account is refused
- [x] 4.4 Keep personal names off everything friends see: page title and header, and the sign-in address (managed login prefix changed to `india-trip-2026` in two stack updates, Google redirect URI updated), and verify the live page, the sign-in screen and Google's consent screen show no names

## 6. Custom domain

- [x] 6.1 Add the `DhabaTripDomain` IAM policy (us-east-1 certificate stack, ACM, and CloudFront update for the Cognito-managed distribution) and verify the deployer can validate a us-east-1 template
- [x] 6.2 Deploy `infra/trip-cert.yaml` in us-east-1 for `india26.an-kit.it.com` and `login.india26.an-kit.it.com`; Ankit adds the DNS-only validation records and the `india26` CNAME in Cloudflare; verify the certificate is ISSUED
- [x] 6.3 Update the site stack with the alias and certificate, and verify https://india26.an-kit.it.com serves the page over TLS
- [ ] 6.4 Update the auth stack with SiteUrl `https://india26.an-kit.it.com` and the custom sign-in domain `login.india26.an-kit.it.com` (kept beside the prefix domain); Ankit adds its CNAME in Cloudflare and the new Google redirect URI; publish; verify Google and email-code sign-in end to end

## 7. Bot and bill protection

- [x] 7.1 Add the `DhabaTripEdge` managed IAM policy (WAF web ACL in us-east-1, flat-rate plan subscription, eligibility reads) and verify the deployer can read its account plan state
- [ ] 7.2 Deploy `infra/trip-waf.yaml` as `dhaba-trip-edge-staging` in us-east-1 and attach the web ACL to the site distribution; verify the site still loads and a burst from one address is blocked
- [x] 7.3 Subscribe the site distribution and web ACL to the CloudFront flat-rate Free plan and verify the subscription is ACTIVE; if the account is not eligible, detach and delete the web ACL so it does not bill
- [x] 7.4 Record the plan, its allowance and how to check or cancel it in `infra/README.md`

## 5. Documentation

- [x] 5.1 Document deploy, publish, inviting people and costs in `infra/README.md`, and verify the publish and invite commands run as written

## Workflow follow-up

- Share the link in the WhatsApp group once 4.3 passes.
- Archive this change after the group has used it.
- Later change: WhatsApp sign-in via WhatsApp Business messaging, if wanted.
