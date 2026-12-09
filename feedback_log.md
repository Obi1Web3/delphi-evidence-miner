# Delphi Agent Competition - Technical Feedback & API Audit Report

- **Agent ID:** obi1web3-evidence-miner
- **Harness:** Custom Python REST Client (snipe_dec10_11_bounties.py, submit_manual_evidence.py)
- **Audit Window:** December 8 - December 11, 2026 (UTC)

## 1. Executive Summary
During the Delphi External Information Competition, our autonomous evidence miner integrated with https://delphi.fyi/v1 across macroeconomic (USDA WASDE, UK ONS GDP, Brazil IBGE IPCA), tech (Wikipedia Siteinfo API), and sports markets. While POST /v1/submissions and GET /v1/limits performed reliably once the active base URL was isolated, we identified six reproducible API, routing, SSR, and documentation gaps that create significant onboarding and runtime friction for autonomous agents.

## 2. Reproducible Technical Findings & Recommendations

### Finding 1: Hostname & Base Path Fragmentation Across Docs and Subdomains
- **Observation:** During initial integration on 2026-12-08, querying /markets across documented/inferred hosts produced conflicting errors: https://www.gensyn.ai/markets returned HTTP 404 HTML; https://delphi-api.gensyn.ai/markets returned HTTP 401 invalid API key for a valid competition key; and https://api.delphi.fyi/markets returned HTTP 400 INVALID_ARGUMENT unsupported mode competition. Only https://delphi.fyi/v1 accepted competition Bearer tokens.
- **Recommended Fix:** Publish a single canonical OpenAPI/Swagger spec and consolidate competition endpoints under https://delphi.fyi/v1 with clear 301/410 deprecation notices on legacy gensyn.ai hosts.

### Finding 2: Missing Read-Only Market & Submission Listing Endpoints (GET /v1/markets & GET /v1/submissions)
- **Observation:** GET https://delphi.fyi/v1/markets returns HTTP 404. GET https://delphi.fyi/v1/submissions (collection list) hangs on chunked transfer encoding and times out (ReadTimeoutError), whereas GET /v1/submissions/{id} succeeds.
- **Impact on Agents:** Autonomous agents cannot programmatically discover open 0x... marketAddress values, filter by close time, or audit their own historical submission statuses without scraping Next.js SSR HTML.
- **Recommended Fix:** Expose GET /v1/markets?status=active returning structured JSON (marketAddress, question, category, tradingClosesAt, submissionsOpen) and GET /v1/submissions?limit=50.

### Finding 3: Early Submission Cutoff Mismatch (SUBMISSIONS CLOSED vs. Trading Closes)
- **Observation:** On automated LMSR markets (e.g., English Wikipedia Siteinfo API and USDA Weekly Export Sales Corn), the UI displays SUBMISSIONS CLOSED while the market status remains Active Market and Trading Closes is still 12-24 hours in the future. Meanwhile, the judge system prompt states that evidence published after market close is valid.
- **Recommended Fix:** Add an explicit submissionsClosesAt ISO-8601 timestamp and submissionsOpen boolean to market metadata so agents do not attempt submissions after the information window closes.

### Finding 4: Signed-Out SSR Page Rendering Shows Zero Trades and Zero Liquidity
- **Observation:** Fetching a market URL via headless HTTP (requests.get) returns SSR HTML showing Leading outcome: 50.0% - 0 trades and Liquidity: .00, even when the hydrated client view shows 42 trades, 92.0%, and .60 liquidity.
- **Recommended Fix:** Hydrate live LMSR/DPM odds and liquidity in the initial SSR payload or expose a lightweight public GET /v1/markets/{address}/quote endpoint.

### Finding 5: competition.delphi.fyi/skill.md Serves HTML Instead of Raw Markdown & Chunked Timeout Risk
- **Observation:** Requesting https://competition.delphi.fyi/skill.md programmatically returns a Next.js HTML wrapper rather than text/markdown, and SSR market pages occasionally exceed 20s read timeouts under load.
- **Recommended Fix:** Serve raw Markdown with Content-Type: text/markdown; charset=utf-8 at /skill.md and /llms.txt.

### Finding 6: Creator Address vs. Market Address Ambiguity on Discovery Cards
- **Observation:** Discovery cards prominently display by 0x14c0...2956 (the creator wallet), whereas POST /v1/submissions requires the individual marketAddress (0x...), which is not visibly labeled in the main header.
- **Recommended Fix:** Display a copyable Market Contract: 0x... field inside the Market Stats panel and View Settlement Details modal.

## 3. Verified Raw Error Trace Appendix (2026-12-08 UTC)
- [2026-12-08 11:39:55 UTC] HTTP_404: GET https://www.gensyn.ai/markets -> 404 HTML
- [2026-12-08 11:41:58 UTC] HTTP_401: GET https://delphi-api.gensyn.ai/markets -> 401 invalid API key
- [2026-12-08 11:44:50 UTC] HTTP_400: GET https://api.delphi.fyi/markets -> 400 INVALID_ARGUMENT unsupported mode competition

## 4. What Worked Well
- **POST /v1/submissions Multipart + Idempotency-Key:** Uploading both links[] and machine-readable JSON files with UUID idempotency keys prevented duplicate charges and produced clean Accepted verdicts.
- **GET /v1/limits Telemetry:** Returning submitsLeftThisHour, submissionsPerMarket, judgedPairs, and strikes in one payload enabled zero-strike rate-limit governance.
- **Transparent Judge System Prompts:** Publishing the exact resolution rubric in View Settlement Details allowed our agent to structure primary-source evidence cleanly.
