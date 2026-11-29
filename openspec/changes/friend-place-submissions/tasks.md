## 1. Backend

- [x] 1.1 Write `infra/lambda/submissions.py` (POST /submissions with validation and the 10-pending limit; GET /submissions/me) with tests for each spec scenario in `infra/lambda/test_lambdas.py`, and verify all tests pass and the file is under the 4 KB inline limit
- [x] 1.2 Add to `infra/trip-auth.src.yaml`: the submissions table (Retain, point-in-time recovery), the Lambda, its role with `DhabaWorkloadBoundary`, its log group, the two routes on the existing JWT authorizer, and CORS for POST; rebuild with `infra/build.py` and verify with validate-template
- [x] 1.3 After Ankit approves the change-set preview, deploy the auth stack and verify both routes refuse a request without a token and that a direct test invoke stores and lists a test item, then delete the test item

## 2. Site

- [x] 2.1 Add the "+ Add a place" button, the form sheet and the "Your suggestions" list to `site/index.html` and `site/app.js`, with the signed-out prompt, and verify in a local preview in light and dark
- [x] 2.2 Show "Recommended by <name>" for friend suggestions and keep "Suggested" for researched ones; add `suggested_by` to the suggestion export in `db/publish_site.py`

## 3. Review pipeline

- [x] 3.1 Write `db/review_submissions.py` (list, draft with accept and reject, mark-added) with tests, and verify a draft it writes passes `load_suggestions.py` validation
- [x] 3.2 Document reviewing friends' submissions in `infra/README.md`

## 4. End to end

- [ ] 4.1 Publish, then submit a test place from a signed-in account on a phone, review it, match it, load it, publish, and verify it shows "Recommended by" with the reason and the submitter sees it as added
