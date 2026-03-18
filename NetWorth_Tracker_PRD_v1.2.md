# NetWorth Tracker — Product Requirements Document

**Version:** 1.2 | **Owner:** Anirudh | **Status:** Draft | **Date:** March 2026
**Prepared for:** Antigravity Development Team

---

# 1. Executive Summary

NetWorth Tracker is a personal finance web application that gives users a single, unified view of total net worth — defined as total assets minus total liabilities. The app aggregates data across Indian equities, US equities, mutual funds, fixed deposits, EPF/PPF, gold, cryptocurrency, coin collections, emergency funds, and bank balances on the asset side; and home loans, car loans, student loans, personal loans, credit card outstanding, and other debt on the liability side.

Where APIs exist and are feasible, data syncs automatically. For assets without viable public APIs, the app provides an in-app Excel/CSV upload template — no dependency on Google Sheets or external links. All values are displayed in INR. USD-denominated assets convert daily via live forex rates.

The app is built first as a single-user tool with architecture designed to support multi-user onboarding without significant rework.

---

# 2. Goals & Success Metrics

## 2.1 Product Goals

- Deliver a single, accurate net worth figure: total assets minus total liabilities
- Automate data ingestion wherever APIs are feasible; fall back to in-app upload templates otherwise
- Provide insight beyond a number: allocation breakdown, historical growth, and per-asset XIRR
- Alert users to time-sensitive events: FD maturity, net worth milestones, stock/crypto price changes
- Support multi-user scale from day one at the data layer, even if Phase 1 is single-user

## 2.2 Success Metrics

| Metric | Target |
| --- | --- |
| Time to current net worth on login | < 5 seconds |
| Manual upload sessions required per month | ≤ 1 for non-API assets |
| Data freshness for automated assets | Within 24 hours |
| FD maturity alert lead time | 30 days in advance |
| Dashboard load time (P95) | < 2 seconds |
| Uptime | 99.5% monthly |

---

# 3. User Personas

## 3.1 Primary Persona — The Owner (Phase 1)

| Attribute | Detail |
| --- | --- |
| Profile | MBA student, ex-data scientist, financially active, based in Mumbai |
| Portfolio (Assets) | Zerodha equities, Coin MFs, Vested US stocks, 10–15 FDs across multiple banks, EPF, PPF, physical gold, Indian Mint silver coin collection, HDFC savings account, crypto |
| Portfolio (Liabilities) | Student loan (confirmed). Template also covers home, car, personal, credit card, other debt |
| Goal | One screen for net worth. Track growth. Never miss an FD maturity. Know exact liability exposure. |
| Pain today | Data across 5+ apps. No unified view. Currency conversion is manual. FD and loan tracking in spreadsheets. |

## 3.2 Secondary Persona — Friends (Phase 2)

| Attribute | Detail |
| --- | --- |
| Profile | Similar financial profile; referred by primary user |
| Goal | Same net worth tracking experience, independent account and data |
| Phase | Phase 2 — not in MVP scope, but DB schema must support it from day one |

---

# 4. Scope

## 4.1 In Scope — MVP (Phase 1)

- Dashboard: net worth = total assets - total liabilities, with category breakdown
- Asset tracking: Indian equities, MFs, US equities, FDs, EPF, PPF, gold, crypto, coin collection, emergency fund, bank balance
- Liability tracking: student loan, home loan, car loan, personal loan, credit card outstanding, other debt
- Automatic sync: Zerodha (equities + Coin MFs via Kite Connect API), gold price (MCX), forex (USD/INR), crypto (CoinGecko API)
- In-app Excel/CSV upload template for FDs, PPF, Vested US stocks, EPF, bank balance, loans, and other assets — no Google Sheets dependency
- Uploaded template data stored server-side; user re-uploads monthly or on change
- Historical net worth chart (from first upload date)
- Asset allocation breakdown by category (% donut chart)
- Per-asset and per-category XIRR / returns
- Alerts: FD maturity (30 days), net worth milestones, stock/crypto price drops, loan payment reminders
- Single-user auth: email/password + Google OAuth
- Responsive web: full functionality on mobile browser and desktop

## 4.2 Out of Scope — Phase 1

- Multi-user / friend accounts (architecture ready, UI deferred to Phase 2)
- Native mobile app (iOS / Android)
- Zerodha TOTP auto-login workarounds — user must authenticate via standard Kite OAuth flow
- Tax reporting or capital gains computation
- Portfolio rebalancing recommendations
- Real-time sub-minute price streaming
- EPFO API auto-sync (no reliable public API — upload template only)
- Vested API auto-sync (no public API confirmed — upload template only)
- Account Aggregator for bank balance (feasible but complex — deferred to Phase 2)
- Real estate or vehicle valuation
- Expense tracking / budgeting

---

# 5. Asset & Liability Data Model

**Net Worth = Total Assets - Total Liabilities. All values stored in INR internally.**

## 5.1 Assets

| Asset Category | Sub-types | Valuation Method | API Status | Fallback |
| --- | --- | --- | --- | --- |
| Indian Equities | Stocks (NSE/BSE) | Live price × qty | CONFIRMED | Kite CSV export |
| Mutual Funds | Equity, Debt, Hybrid | NAV × units (AMFI) | CONFIRMED | Kite CSV export |
| US Equities | Stocks, ETFs | Live price × qty × forex | NO PUBLIC API | In-app template |
| Fixed Deposits | Multi-bank, tenures | Principal + accrued interest | NO PUBLIC API | In-app template |
| EPF | Employer PF | Balance from EPFO | NO PUBLIC API | In-app template |
| PPF | Public PF | Balance + accrued interest | NO PUBLIC API | In-app template |
| Gold | Physical (grams) | Live MCX price × weight | CONFIRMED | Daily manual entry |
| Cryptocurrency | BTC, ETH, others | Live price × qty (INR via CoinGecko) | CONFIRMED | Manual entry |
| Coin Collection | Indian Mint silver coins | User-declared value per coin type | N/A — Manual | In-app template |
| Emergency Fund | Liquid savings | User-declared balance | NO PUBLIC API | In-app template |
| Bank Balance | HDFC savings | Current balance | POSSIBLE (Phase 2) | In-app template |

## 5.2 Liabilities

| Liability Category | Sub-types | Tracked Fields | API Status | Data Source |
| --- | --- | --- | --- | --- |
| Home Loan | Housing loan | Outstanding principal, EMI, rate, tenure remaining | NO PUBLIC API | In-app template |
| Car Loan | Vehicle loan | Outstanding principal, EMI, rate, tenure remaining | NO PUBLIC API | In-app template |
| Student Loan | Education loan | Outstanding principal, EMI, rate, tenure remaining | NO PUBLIC API | In-app template |
| Personal Loan | Unsecured loan | Outstanding principal, EMI, rate, tenure remaining | NO PUBLIC API | In-app template |
| Credit Card | HDFC, others | Current outstanding, credit limit, due date | NO PUBLIC API | In-app template |
| Other Debt | Any other liability | Outstanding amount, lender, notes | NO PUBLIC API | In-app template |

---

# 6. API Validation & Feasibility (Research-Verified)

The following table documents API validation research conducted before finalising integrations. CONFIRMED APIs are implementation-ready. NO PUBLIC API entries use upload templates unless Antigravity discovers a private arrangement.

| Integration | Status | Cost | Notes |
| --- | --- | --- | --- |
| Zerodha Kite Connect | CONFIRMED | Free tier + Rs 500/mo for live data | Full REST API for holdings, MF units, NAV. OAuth-based. Rate limit: 10 req/sec at API key level. Paid plan needed for live NSE/BSE quotes. |
| Zerodha Coin (MFs) | CONFIRMED | Part of Kite plan | MF holdings and NAV via same Kite Connect API. kite.mf_instruments() and kite.mf_orders() endpoints confirmed. |
| Vested Finance | NO PUBLIC API | N/A | No public developer API or SDK found. Fallback: in-app Excel template (ticker, quantity, avg buy price in USD). Live US prices fetched from Alpha Vantage or equivalent. |
| US Stock Prices (Alpha Vantage / Marketstack) | CONFIRMED | Free tier available | Multiple providers available for daily US equity price batch refresh. Free tiers sufficient for personal use. Antigravity to select preferred provider. |
| Gold Price (MCX / Metals API) | CONFIRMED | Free options exist | Multiple commodity/metals APIs available. CoinGecko also tracks tokenized gold (PAXG). Antigravity to select best INR gold price source. |
| Crypto (CoinGecko Demo API) | CONFIRMED | Free: 30 calls/min, 10k/mo. Paid from $129/mo | Free Demo API, no credit card required. Supports INR as direct vs_currency. Covers 18,000+ coins. Free tier sufficient for daily personal use. |
| Forex USD/INR (Frankfurter.app) | CONFIRMED | Free | Free, no API key required. Reliable for daily refresh. Open Exchange Rates is a paid fallback. |
| EPFO (EPF Balance) | NO PUBLIC API | N/A | No public developer API for member balance. Third-party EPFO APIs (Surepass, Wavenet, Signzy) are B2B employment verification tools only — not suitable for personal balance fetching. Fallback: in-app upload template. |
| Account Aggregator — HDFC (Finvu/Setu) | POSSIBLE (Phase 2) | Rs 20–30 per fetch (Finvu) | HDFC is confirmed live on AA network. Finvu is RBI-licensed. Requires user consent flow (OTP-based). Per-fetch cost viable for monthly syncs. Deferred to Phase 2 due to consent flow complexity. |

---

# 7. In-App Upload Templates

All manually maintained data uses in-app file upload — no Google Sheets or external links required. The app hosts downloadable Excel (.xlsx) templates. Users fill them in and upload via a dedicated Uploads page. Uploaded files are stored server-side and parsed on receipt.

## 7.1 Template Management UX

- A dedicated **Uploads** section lists all template categories
- Each category shows: template download button, last uploaded date, upload button, and validation status
- On upload, the file is validated instantly with clear row-level error messages (e.g. "FD row 3: maturity date missing")
- Successfully uploaded data replaces the previous snapshot for that category and updates the dashboard
- User can re-download a pre-filled template based on their last upload for easy monthly updates

## 7.2 Template Definitions

| Template | Fields / Columns |
| --- | --- |
| FDs | Bank Name \| Principal (INR) \| Interest Rate (%) \| Compounding (Simple / Quarterly / Monthly) \| Start Date \| Maturity Date \| Notes |
| PPF | Current Balance (INR) \| Annual Interest Rate (%) \| Last Updated Date |
| EPF | Current Balance (INR) \| Employee Contribution YTD \| Employer Contribution YTD \| Last Updated Date |
| Emergency Fund | Institution Name \| Current Balance (INR) \| Notes |
| Vested (US Stocks) | Ticker Symbol \| Quantity \| Avg Buy Price (USD) \| Notes |
| Bank Balance | Bank Name \| Account Type \| Balance (INR) \| As of Date |
| Coin Collection | Coin Name/Series \| Mint Year \| Metal (Silver/Gold/Other) \| Quantity \| Estimated Value per Coin (INR) \| Notes |
| Loans | Loan Type (Home/Car/Student/Personal/Other) \| Lender \| Outstanding Principal (INR) \| Interest Rate (%) \| EMI (INR) \| Remaining Tenure (months) \| Next Due Date \| Notes |
| Credit Cards | Card Name \| Issuer \| Outstanding Balance (INR) \| Credit Limit (INR) \| Payment Due Date |

> **Note:** Crypto holdings can also be entered directly via an in-app form as an alternative to upload, since these are typically a small number of entries.

---

# 8. Features & Requirements

**Priority legend: P0 = launch blocker | P1 = high-value MVP | P2 = nice-to-have in MVP**

## 8.1 Dashboard

| Feature | Description | Priority | Notes |
| --- | --- | --- | --- |
| Net Worth Hero | Large INR figure = total assets - total liabilities. Prominent above the fold on all screen sizes. | P0 | Indian number format (e.g. 1,23,45,678) |
| Assets / Liabilities Toggle | Show assets total, liabilities total, and net worth separately. Allow toggling between views. | P0 | |
| Last Updated Timestamp | Per-category data freshness timestamp. | P0 | |
| Allocation Donut | Interactive donut showing % per asset category. Separate donut for liabilities by type. | P0 | Click to filter below |
| Category Cards | Cards per asset/liability class with current value and change since last period. | P0 | Collapsible |
| Historical Growth Chart | Line chart of net worth over time. Monthly data points from first use. | P1 | |
| XIRR / Returns | Per-asset and per-category returns where purchase data is available. | P1 | |
| Refresh on Demand | Manual refresh button. Rate-limited to 3x per day. | P1 | |
| Dark Mode | Optional dark theme toggle. | P2 | |

## 8.2 Fixed Deposits

| Feature | Description | Priority | Notes |
| --- | --- | --- | --- |
| FD List View | Table: bank, principal, interest rate, compounding type, start/maturity date, current value. | P0 | Sortable columns |
| Accrued Interest Calc | Auto-calculate current value = principal + interest accrued to today. | P0 | Simple vs compound per FD |
| Maturity Alert | Alert 30 days before FD matures. Configurable in settings. | P0 | Email + in-app |
| FD Maturity Timeline | Visual timeline/calendar showing upcoming maturities. | P1 | |
| In-App FD Form | Form to add/edit FD directly inside app, as alternative to upload. | P1 | |

## 8.3 Liabilities

| Feature | Description | Priority | Notes |
| --- | --- | --- | --- |
| Liability Overview | Total liabilities broken down by type: home, car, student, personal loan, credit card. | P0 | Shown on dashboard |
| Loan Detail View | Outstanding principal, EMI, interest rate, months remaining, total interest remaining. | P0 | |
| Loan Amortisation View | Calculated schedule showing how principal reduces month by month. | P1 | Based on template data |
| Credit Card Due Alert | Alert N days before credit card payment due date. Configurable N. | P1 | Email + in-app |
| EMI Calendar | Monthly EMI obligations shown in a calendar view. | P2 | |

## 8.4 Cryptocurrency

| Feature | Description | Priority | Notes |
| --- | --- | --- | --- |
| Crypto Holdings | List of coins: ticker, quantity, current price (INR), current value, P&L vs buy price. | P0 | Via CoinGecko API |
| Daily Price Refresh | Prices updated once daily via CoinGecko Demo API. On-demand refresh available. | P0 | Free tier sufficient |
| Crypto Manual Entry | In-app form to add/edit crypto: coin name, ticker, quantity, avg buy price (INR). | P0 | No exchange API needed |
| Price Drop Alert | Alert if a crypto drops more than X% in a day. User-configured per coin. | P1 | Email + in-app |
| Crypto in Allocation | Crypto shown as its own slice in the asset allocation donut. | P0 | |

## 8.5 Upload Templates

| Feature | Description | Priority | Notes |
| --- | --- | --- | --- |
| Template Download | User can download blank Excel template for each asset/liability category. | P0 | Hosted in-app, no Sheets |
| File Upload | User uploads filled template. Accepted formats: .xlsx, .csv. Max 5MB. | P0 | |
| Upload Validation | Instant row-level error messages on upload. | P0 | |
| Pre-filled Re-download | User can re-download their last upload as a pre-filled template. | P1 | |
| Upload History | Log of all uploads per category with timestamps. | P1 | |

## 8.6 Alerts & Notifications

| Alert Type | Description | Priority | Channel |
| --- | --- | --- | --- |
| FD Maturity Alert | 30 days before any FD matures. | P0 | Email + in-app |
| Net Worth Milestone | When net worth crosses user-set amount (e.g. Rs 1Cr). | P1 | Email + in-app |
| Stock Drop Alert | Stock drops > X% in a day. Per-stock threshold. | P1 | Email + in-app |
| Crypto Drop Alert | Crypto drops > X% in a day. Per-coin threshold. | P1 | Email + in-app |
| Credit Card Due Alert | N days before payment due date. Configurable N. | P1 | Email + in-app |
| Sync Failure Alert | API fails to sync for > 24 hours. | P1 | Email only |
| Weekly Digest | Optional weekly email snapshot of net worth. | P2 | Email only |

## 8.7 Authentication & User Management

| Feature | Description | Priority | Notes |
| --- | --- | --- | --- |
| Email + Password Auth | Standard login with email verification. | P0 | Bcrypt passwords |
| Google OAuth | Sign in with Google. | P1 | |
| Session Management | Persistent sessions with secure token refresh. | P0 | JWT or secure cookie |
| User Profile | Name, email, notification preferences. | P0 | |
| Multi-user DB Schema | Schema supports multiple users from day one. | P0 | Even if UI is single-user |
| Friend Invite | Invite by email; friend creates own independent account. | P2 | Phase 2 |

---

# 9. Data Sync & Freshness

| Asset / Source | Sync Schedule |
| --- | --- |
| Indian equities (NSE/BSE) | Daily after market close at 3:45 PM IST via Kite Connect |
| Mutual Fund NAV | Daily after AMFI publishes NAV (~11 PM IST) |
| US equity prices | Daily after NYSE/NASDAQ close (~2 AM IST) via Alpha Vantage or equivalent |
| Crypto prices | Daily at 9 AM IST via CoinGecko Demo API |
| Gold price (MCX) | Daily at 9 AM IST via metals/commodity API |
| Forex USD/INR | Daily at 9 AM IST via Frankfurter.app |
| Uploaded templates (FDs, EPF, loans, etc.) | On user upload; recommended monthly. App shows last upload date. |
| On-demand refresh | User-triggered. Rate-limited to 3 pulls per day for API-backed assets. |

---

# 10. UX & Design Requirements

## 10.1 Layout Principles

- Net worth (assets minus liabilities) is the hero element — large, prominent, above the fold on all screen sizes
- Progressive disclosure: category-level summary first, individual assets on drill-down
- Liabilities clearly distinguished from assets — not buried in the UI
- Mobile-first responsive: full functionality on phone browser, enhanced on desktop
- Indian number formatting throughout: Rs 12,34,567 not Rs 1,234,567
- Last sync timestamp per category so users always know data freshness

## 10.2 Key Screens

| Screen | Content |
| --- | --- |
| Dashboard | Net worth hero (assets - liabilities), asset allocation donut, liability breakdown donut, category cards, historical chart |
| Asset Detail | Drill into one category (e.g. all FDs, all crypto) with individual rows |
| Liabilities | Loan list, outstanding amounts, next EMI due dates, credit card outstanding |
| FD Manager | FD list, accrued interest per FD, maturity timeline |
| Crypto | Coin holdings, daily P&L, allocation within portfolio |
| Uploads | Template downloads, upload interface, last upload dates, validation status per category |
| Alerts & Settings | Configure thresholds, notification preferences, alert history |
| Integrations | Zerodha connect/disconnect, sync status, last successful sync per integration |
| Profile | User info, email, password change |

## 10.3 Chart Requirements

- Historical net worth: line chart, x-axis = date, y-axis = INR value, monthly granularity
- Asset allocation: donut/pie with legend; clicking a segment navigates to asset detail
- Liability allocation: secondary donut showing % per liability type
- FD maturity timeline: horizontal bar or calendar view sorted by maturity date
- All charts must be touch-friendly on mobile — no hover-only interactions

---

# 11. Technical Considerations

## 11.1 Constraints

- Web app accessible from mobile browser and desktop — no native install required
- All financial data stored server-side; no sensitive data only in the browser
- Credentials for API integrations (Zerodha OAuth tokens) stored encrypted at rest
- Background job scheduler required for daily sync tasks
- No dependency on Google Sheets API — in-app upload replaces it entirely
- Upload file parsing (Excel .xlsx and CSV) must be handled server-side

## 11.2 Security Requirements

- HTTPS only
- API tokens and OAuth credentials encrypted at rest (AES-256 or equivalent)
- No financial data in plain text in application logs
- Session tokens expire after 30 days of inactivity
- OWASP Top 10 baseline compliance
- Uploaded files virus-scanned or restricted by size/type to prevent abuse

## 11.3 Kite Connect API — Key Details

| Field | Detail |
| --- | --- |
| Documentation | kite.trade/docs/connect/v3 |
| Auth | OAuth 2.0. User redirected to Kite login, returns request_token, exchanged for access_token. |
| Endpoints used | GET /portfolio/holdings, GET /portfolio/positions, GET /mf/holdings, GET /mf/instruments |
| Rate limit | 10 requests/second at the API key level (aggregated across all users). Daily batch sync with staggered calls stays well within limits. |
| Pricing | Personal plan: Free (no live quotes). Paid plan: Rs 500/month per API key — required for live NSE/BSE price quotes. |
| Token expiry | Access tokens expire every 24 hours by design. Cannot be bypassed. See Section 14.1 for UX recommendation. |
| Recommendation | Use Paid plan (Rs 500/mo) for live quotes. Daily EOD sync calls are infrequent enough to stay within rate limits even at 50–100 users. |

---

# 12. Phased Rollout

| Phase | Name | Scope |
| --- | --- | --- |
| Phase 1 | Single-user MVP | Dashboard, all asset + liability categories, Zerodha integration, in-app upload templates, FD tracking, crypto via CoinGecko, all alerts, responsive web, single-user auth |
| Phase 2 | Multi-user + Bank Sync | Friend invite and independent accounts, Account Aggregator (Finvu/Setu) for HDFC bank balance, admin view |
| Phase 3 | Intelligence Layer | XIRR auto-calculation across all assets, goal tracking (e.g. retire by X with Y corpus), tax summary, loan prepayment what-if calculator |

---

# 13. Open Questions

Items marked **RESOLVED** are closed. Items marked **OPEN** require a decision before or during Antigravity's technical discovery sprint.

| # | Status | Question | Finding / Next Step |
| --- | --- | --- | --- |
| 1 | RESOLVED | Does Zerodha Kite Connect support holdings and MF data? | Yes. Confirmed REST API. Paid plan (Rs 500/mo) needed for live quotes. Endpoints documented at kite.trade/docs. |
| 2 | RESOLVED | Does Vested Finance have a public API? | No. No public developer API or SDK found. In-app upload template is the only viable path. Separate US stock price API (Alpha Vantage) will power live pricing. |
| 3 | RESOLVED | Is EPFO accessible via developer API? | No public member-facing API exists. Third-party EPFO APIs are for B2B employment verification only — not suitable. Upload template required. |
| 4 | RESOLVED | Is Account Aggregator (AA) feasible for HDFC bank balance? | Yes — technically feasible. Finvu confirmed live with HDFC. Per-fetch cost (Rs 20–30) and consent flow complexity make it a Phase 2 item. Phase 1 uses upload template. |
| 5 | RESOLVED | Which API for crypto prices? | CoinGecko Demo API. Free, no credit card. Supports INR natively. 30 calls/min, 10k/mo — sufficient for daily personal use. |
| 6 | RESOLVED | Which API for forex USD/INR? | Frankfurter.app. Free, no API key required. Open Exchange Rates is a paid fallback. |
| 7 | RESOLVED | What loan types does the user hold? | Student loan (currently held). Template covers: Home, Car, Student, Personal, Credit Card, Other. User confirmed. |
| 8 | RESOLVED | Individual coins or single aggregate for coin collection? | Individual coin tracking confirmed. User holds Indian Mint silver coins from an existing Excel file. App uses its own standardised template; user migrates data once. Fields: coin name/series, mint year, metal, quantity, estimated value per coin. |
| 9 | OPEN | What email service provider for alerts? | Antigravity to recommend. Options: AWS SES (cheapest at scale), SendGrid (easiest to start), Resend (developer-friendly modern option). |
| 10 | OPEN | Zerodha daily token expiry — how should UX handle this? | User deferred to Antigravity. Kite access tokens expire every 24 hours (cannot be bypassed). Antigravity to recommend one of: (a) daily one-tap reconnect prompt, (b) sync-on-demand only with staleness banner, or (c) scheduled EOD sync with graceful token expiry handling. See Section 14.1. |

---

# 14. Additional Recommendations

The following are not requirements but are strongly recommended based on experience with similar products.

## 14.1 Kite Access Token — Daily Login Problem

Zerodha Kite access tokens expire every 24 hours by design. This means to get live holdings data, the user must re-authenticate with Zerodha once daily. Recommendation: design the UX to prompt the user to tap "Sync Zerodha" when the token expires, with clear messaging like "Last synced: Yesterday at 6 PM. Tap to refresh." This is standard practice in Indian fintech apps integrating Kite. Antigravity should evaluate all three UX options listed in Q10 and recommend the best fit.

## 14.2 Treat Uploaded Data as a Snapshot

Each upload should be a full snapshot replacement for that category — not a delta. This keeps parsing logic simple and avoids reconciliation bugs. Show the upload date prominently so the user always knows when their FD / loan data was last refreshed.

## 14.3 Build a Net Worth Snapshot History Table

Store a daily snapshot of total net worth in a history table (one row per day per user). This enables historical charting from day one without reconstructing net worth from individual asset movements, which is complex and error-prone.

## 14.4 Crypto Regulatory Note

India's crypto regulatory environment is evolving. The app must not facilitate any crypto trading or transfers — it only tracks declared holdings. Include a brief disclaimer in the crypto section noting this is a tracking tool only, not an investment platform. This reduces regulatory risk.

## 14.5 Consider a Simple Onboarding Flow

First-time users will be overwhelmed by 10+ asset categories and multiple integrations. Recommend a guided onboarding flow: a "What do you hold?" checklist, connect Zerodha first (highest data impact), then download and fill relevant upload templates. Users who complete onboarding in the first session are significantly more likely to return.

## 14.6 Plan for Kite Rate Limits at Scale

Kite's rate limit is 10 req/sec at the API key level across all users. For Phase 1 with a single user this is irrelevant. Once Phase 2 opens to friends, stagger all daily sync jobs (e.g. spread across 15 minutes after market close) rather than running them simultaneously. With 20–30 users this remains manageable on a single API key.

---

*End of Document — NetWorth Tracker PRD v1.2*
