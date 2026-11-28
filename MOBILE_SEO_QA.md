# Mobile / SEO / QA release notes

## Responsive manual review matrix

| Viewport | Expected checks |
|---|---|
| 360 × 800 | Drawer opens/closes; no page-level horizontal scroll; cards/forms fit |
| 390 × 844 | POS cart stacks below products; buttons remain easy to tap |
| 768 × 1024 | Tablet navigation and two-column dashboard remain usable |
| 1024 × 768 | Sidebar, search and POS bill do not overlap |
| 1440 × 900 | Full desktop layout retains the purple PartyDecor design |

## Keyboard review

1. Use Tab from the login email field through password and sign-in.
2. Tab to Create a new business account and open the dialog.
3. Confirm focus enters the dialog, Tab stays inside it, Escape closes it, and focus returns to the opener.
4. Sign in, tab through the sidebar and activate each page.
5. On the POS page, Tab to category and product buttons; press Enter or Space to add a product.
6. Open a booking/product dialog and repeat the focus/escape test.
7. Check visible focus indicators on every interactive control.

## Zoom and motion

- Test browser zoom at 200% and 400%; content must remain readable and controls reachable.
- Enable the operating system/browser reduced-motion preference and confirm transitions are minimized.
- Test with a screen reader if available; verify form labels and dialog title announcements.

## SEO and privacy

- POS application intentionally uses `noindex, nofollow`.
- `robots.txt` disallows crawling of the private app.
- Sitemap is empty because there are no public/indexable routes in this single-page POS.
- Canonical domain is pending; no fake domain is embedded.
- No structured data is emitted because public business/product facts have not been verified.
- The current frontend has no raster images. Add meaningful `alt` text and explicit width/height or aspect ratio if real images are introduced.

## POS bill preview checks

1. Add one or more products and packages to the cart.
2. Change quantities and enter a discount within the subtotal.
3. Select a customer name and payment method.
4. Select **Preview Bill** (or press F9).
5. Confirm the preview shows customer, date, payment method, item names, quantities, unit prices, subtotal, discount and total.
6. Select **Back to edit** and confirm the cart and stock are unchanged.
7. Select **Print preview** and confirm the print view labels itself as a preview.
8. Reopen the preview and select **Confirm sale**; confirm an invoice is created and stock decreases only once.
9. Try a negative discount or a discount greater than the subtotal; checkout must be blocked.
10. Test Escape, Tab and Shift+Tab in the preview dialog, including on a narrow mobile viewport.

## Automated checks

Run from the project root:

```powershell
python tests/smoke_test.py
node --check frontend/app.js
python -m compileall -q backend
```

Browser checks should be repeated against the deployed HTTPS service after every release. No Lighthouse score or real-user Core Web Vitals claim is made by this project.
