# ProspectPilot Security Patch

This is a targeted security-hardening patch for the source tree supplied in
`ProspectPilot_Final_Audit.zip`. It is not a claim that the complete service is
penetration-tested or production-certified.

## Included changes

- Replaced direct crawler requests with one centralized fetcher that resolves
  hostnames, rejects non-global DNS answers, pins TCP connections to validated
  IP addresses, preserves HTTPS hostname verification/SNI, manually validates
  redirects, rejects compressed/non-HTML responses, and caps page size.
- Removed the crawler's second direct `requests.get()` path. Link discovery now
  uses the already-fetched bounded homepage HTML.
- Added a per-user write lock for credit-ledger changes. The no-op user-row
  update serializes credit writes on SQLite as well as PostgreSQL.
- Refund ledger entries now require a matching original usage reference and
  prevent a second refund for the same usage. Added an Alembic migration for
  `credit_transactions.related_reference_key`.
- Payment crediting uses the same per-user write lock and refreshes payment
  state after acquiring it to reduce duplicate concurrent webhook processing.
- Added a shared rate limiter and rate limits to billing routes.
- Added production fail-closed checks for CORS, allowed hosts and shared rate
  limit storage; disabled OpenAPI docs in production.
- Added request body size limit, security response headers, DB-backed health
  check, and generic public error messages for analysis failures.
- Added dummy password verification for unknown login accounts.
- Added fixed system instructions for the LLM and a maximum prompt length.
- Frontend production builds now require `VITE_API_URL` over HTTPS. Added
  Netlify security headers and `rel="noopener noreferrer"` to external tabs.
- Replaced demonstration scripts that made live external calls with
  deterministic tests.

## Apply safely

1. Back up the existing project and take a Neon database backup/snapshot.
2. Extract this patch over the existing project root. Do not overwrite the
   existing `.env` file. This archive intentionally does not contain secrets.
3. Install updated Python dependencies:

   ```powershell
   pip install -r requirements.txt
   ```

4. Before migrating, inspect the live database revision:

   ```powershell
   alembic current
   ```

   The new migration expects the existing revision `d0b3ba3edffe`. If the live
   database reports another revision, no revision, or an error, STOP and
   reconcile the schema before running the migration. Do not use `stamp head`
   as a shortcut.

5. If the current revision is exactly `d0b3ba3edffe`, apply:

   ```powershell
   alembic upgrade head
   ```

6. Set these Render environment variables before deploying:

   - `APP_ENV=production`
   - `ALLOWED_HOSTS` to the exact Render API hostname (host only, no scheme)
   - `CORS_ORIGINS` to the exact HTTPS Netlify/custom frontend origin(s)
   - `RATE_LIMIT_STORAGE_URI` to a managed Redis URL (`rediss://...` where TLS is
     provided). Do not use `memory://` in production.
   - Keep `DATABASE_URL`, `SECRET_KEY`, `OPENAI_API_KEY`, and `OPENAI_MODEL`
     configured in the provider dashboard; never place secrets in source code.

7. Set Netlify `VITE_API_URL` to the exact HTTPS Render API URL and rebuild the
   frontend. The `_headers` CSP currently permits HTTPS connections generally;
   tighten `connect-src` to the exact API origin once the deployed API hostname
   is confirmed.

8. Run the full suite locally:

   ```powershell
   pytest -q
   ```

   Also run the frontend build and lint checks:

   ```powershell
   npm install
   npm run build
   npm run lint
   ```

## Verification performed while preparing this patch

- Python compile check: passed.
- Focused crawler, URL-security, credit-ledger and payment tests: 30 passed in
  an isolated test run.
- Lead-scoring smoke check: passed.
- Alembic graph: new head is `20261213_01`, descending from the already-applied
  `d0b3ba3edffe` revision.
- The full API test suite could not be executed in the patch-building
  environment because `slowapi` and `pwdlib` were not installed there; package
  installation was unavailable. Run the full suite in the project's venv.
- The frontend build was not run because `node_modules` was not included.

## Remaining items before production approval

- Verify Render's trusted proxy/client-IP behavior. Do not trust arbitrary
  `X-Forwarded-For` values. Rate-limit keys currently use the ASGI client IP.
- Restrict Netlify CSP `connect-src` to the exact backend origin.
- Review sessionStorage bearer-token exposure and plan a same-site secure
  HttpOnly cookie/CSRF design if the deployment architecture supports it.
- Run deployment-specific SSRF tests from the actual Render environment and
  confirm outbound firewall/network policy. Application IP pinning is a strong
  mitigation, but infrastructure egress restrictions provide defense in depth.
- Implement and test a real payment provider's signed webhook, event
  idempotency, provider-side payment lookup, refunds and recurring lifecycle
  before enabling any real charges. The current `provider="test"` checkout is
  still only a placeholder and does not charge customers.
- Perform dependency vulnerability scanning, secret scanning, and an external
  security assessment before handling real customer payments.
