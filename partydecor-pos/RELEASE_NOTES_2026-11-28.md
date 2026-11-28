# PartyDecor POS release notes — 2026-11-28

## Added
- Pre-checkout bill preview with customer, date, payment method, line items, quantities, unit prices, subtotal, discount and payable total.
- Print-preview action that clearly identifies the document as a preview and does not create a sale.
- Back-to-edit and confirm-sale actions. Stock is changed only by the existing sale API after confirmation.
- POS product/package search across item name, category and type.
- F3 focuses POS search; F9 opens the bill preview.
- Preview dialog keyboard handling for Escape, Tab and Shift+Tab, plus focus restoration.
- Discount validation before preview and checkout.

## QA performed
- Python backend integration smoke test: PASS.
- Tenant isolation checks: PASS.
- Checkout and stock deduction checks: PASS.
- Invalid negative discount API validation: PASS.
- Existing booking payment, purchase/stock ledger, staff, settings, invoice and CSV checks: PASS.
- Python compile check: PASS.
- JavaScript syntax check: PASS.
- Local Uvicorn health endpoint: HTTP 200.
- Home page and static JS/CSS assets: HTTP 200.
- Private-app SEO directives: `noindex, nofollow`; robots.txt and sitemap endpoints checked by smoke test.

## Not performed
- Browser-driven visual interaction test: Playwright browser binary was not available in the execution environment.
- Lighthouse / Core Web Vitals measurement.
- Live Google Cloud deployment or production security audit.

## SEO note
This is an authenticated private POS application. It intentionally blocks search indexing. If a public marketing website is added, create indexable landing/product pages separately rather than indexing private POS screens.
