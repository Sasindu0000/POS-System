# PartyDecor POS — Multi-tenant birthday decoration POS

A FastAPI + vanilla JavaScript + SQLAlchemy application for birthday decoration shops. It includes a tenant-isolated business workspace, checkout, stock control, event bookings, booking deposits, suppliers, purchases, staff accounts, reports, invoice printing and Docker / Google Cloud Run deployment configuration.

> This is an upgraded MVP / pilot starter, not a certified accounting, tax, payment-gateway or production-audited SaaS. Complete the production checklist before onboarding paying customers.

## 1. Main modules

- Dashboard: daily sales, today's bookings, upcoming events, low-stock count and recent sales.
- POS: searchable product/package grid, category filters, editable cart quantities, customer name, discount validation, payment method and checkout.
- Bill preview: review customer, date, payment method, line items, quantities, unit prices, subtotal, discount and total before confirming; print a preview or return to edit without changing stock.
- Products & packages: add, edit and archive products/packages.
- Event bookings: customer, date/time, venue, package, total, booking status and notes.
- Booking payments: record additional deposits/balance payments and see the outstanding amount.
- Inventory: stock adjustments, minimum-stock warnings and stock movement ledger.
- Purchases: record supplier purchases; received quantities automatically increase stock.
- Customers and suppliers: create and list business contacts.
- Reports: sales summary, outstanding booking balances, recent transactions and CSV export.
- Invoices: printable A4/browser invoice with store details and footer.
- Settings: business profile, currency label, invoice footer, staff accounts and audit log.
- Multi-tenancy: each user belongs to one tenant; data queries are scoped to the authenticated tenant.
- Roles: owner, manager and cashier. Owner-only staff/audit functions; manager/owner store settings.

## 2. Local setup — Windows 10/11

Install:
- Python 3.11 or 3.12
- VS Code (optional)
- Git (optional)

Extract the ZIP. The easiest option is to double-click `start-windows.bat`; it creates the virtual environment, installs dependencies and starts the server. Alternatively, open the folder in VS Code and use PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8080
```

If PowerShell blocks activation, use:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Open:
- POS web application: http://127.0.0.1:8080
- API documentation: http://127.0.0.1:8080/docs
- Health check: http://127.0.0.1:8080/api/health

### Demo login (local development only)

- Email: `admin@partydecor.lk`
- Password: `Party@123`

Local development seeds example products, customers and bookings by default. To disable sample data:
```powershell
$env:SEED_DEMO_DATA="false"
```

For a new business, use **Create a new business account** on the login screen. Choose a unique email and a password of at least 12 characters.

## 3. Run with Docker Compose

Install Docker Desktop and start it. From the project folder:

```powershell
Copy-Item .env.example .env
```

Edit `.env` and set a long random `APP_SECRET`. Then run:

```powershell
docker compose up --build -d
docker compose logs -f pos
```

Open http://localhost:8080.

Stop:
```powershell
docker compose down
```

Stop and DELETE the local database volume (destructive — all local POS data is lost):
```powershell
docker compose down -v
```

## 4. Google Cloud deployment — Cloud Run + Cloud SQL PostgreSQL

Recommended first commercial deployment:
- Cloud Run: runs the Docker application and serves the web UI/API over HTTPS.
- Cloud SQL for PostgreSQL: persistent production database.
- Artifact Registry: stores the container image.
- Secret Manager: stores database password and application signing secret.
- Cloud Build: builds the Docker image.
- Cloud Logging/Monitoring: logs and service health.

Choose one region for both Cloud Run and Cloud SQL. `asia-south1` (Mumbai) is the configured example; verify current product availability and pricing in your Google Cloud console before creating resources.

### 4.1 Create / select a Google Cloud project

1. Open https://console.cloud.google.com/
2. Create a project or select your project.
3. Ensure billing is enabled. Trial credits may cover eligible usage, but services can incur charges after credits expire or are exhausted.
4. Install Google Cloud CLI: https://cloud.google.com/sdk/docs/install
5. Open a new terminal and run:

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
gcloud config set run/region asia-south1
```

### 4.2 Enable required APIs

```bash
gcloud services enable run.googleapis.com \
  cloudbuild.googleapis.com \
  artifactregistry.googleapis.com \
  sqladmin.googleapis.com \
  secretmanager.googleapis.com
```

### 4.3 Create Artifact Registry

```bash
gcloud artifacts repositories create partydecor \
  --repository-format=docker \
  --location=asia-south1 \
  --description="PartyDecor POS container images"
```

If the repository already exists, do not create it again.

### 4.4 Create Cloud SQL PostgreSQL

Create a PostgreSQL instance in the same region as Cloud Run. For a pilot, choose an appropriately small supported configuration; for real customer data, enable automated backups, point-in-time recovery where available, and deletion protection.

Example CLI (review machine size, availability, pricing and flags in your project before running):
```bash
gcloud sql instances create partydecor-db \
  --database-version=POSTGRES_16 \
  --region=asia-south1 \
  --tier=db-custom-1-3840 \
  --storage-type=SSD \
  --storage-size=10 \
  --backup-start-time=18:00 \
  --availability-type=zonal \
  --deletion-protection
```

Create the database:
```bash
gcloud sql databases create birthday_pos --instance=partydecor-db
```

Create a database user and set a strong unique password:
```bash
gcloud sql users create partypos \
  --instance=partydecor-db \
  --password='REPLACE_WITH_A_STRONG_DATABASE_PASSWORD'
```

Do not put a real database password in Git, source code, screenshots or chat messages.

Get the Cloud SQL connection name:
```bash
gcloud sql instances describe partydecor-db \
  --format='value(connectionName)'
```

It will look like `PROJECT_ID:asia-south1:partydecor-db`.

### 4.5 Create Secret Manager secrets

Generate a long random app secret locally. Example using Python:
```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Create secrets (the commands prompt for values if you omit `--data-file` only when using supported interactive flows; safest is to put values in protected local files and use `--data-file`):
```bash
gcloud secrets create partydecor-app-secret --replication-policy=automatic
```

Add secret versions from protected local files:
```bash
gcloud secrets versions add partydecor-app-secret --data-file=./app-secret.txt
```

Restrict access to this file and delete it from the workstation when no longer needed.

### 4.6 Build and push the container

From the project root:
```bash
gcloud builds submit --config cloudbuild.yaml \
  --substitutions=_REGION=asia-south1
```

The image is:
`asia-south1-docker.pkg.dev/PROJECT_ID/partydecor/pos:COMMIT_SHA`

### 4.7 Create a Cloud Run service account and grant access

```bash
gcloud iam service-accounts create partydecor-runner \
  --display-name="PartyDecor Cloud Run service"
```

Grant Cloud SQL connection permission:
```bash
gcloud projects add-iam-policy-binding YOUR_PROJECT_ID \
  --member="serviceAccount:partydecor-runner@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/cloudsql.client"
```

Grant access to the two secrets:
```bash
gcloud secrets add-iam-policy-binding partydecor-app-secret \
  --member="serviceAccount:partydecor-runner@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"

gcloud secrets add-iam-policy-binding partydecor-db-password \
  --member="serviceAccount:partydecor-runner@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

### 4.8 Create the database URL secret and deploy

Use a Secret Manager secret for the complete database URL so the password is not placed in shell history or Cloud Run plain-text environment variables.

The URL format for Cloud SQL over its Unix socket is:

```text
postgresql+psycopg://partypos:URL_ENCODED_DB_PASSWORD@/birthday_pos?host=/cloudsql/PROJECT_ID:asia-south1:partydecor-db
```

If the password contains reserved URL characters, URL-encode it. Create this complete URL in a protected local file named `database-url.txt`; do not commit that file.

```bash
gcloud secrets create partydecor-database-url --replication-policy=automatic
gcloud secrets versions add partydecor-database-url --data-file=./database-url.txt

gcloud secrets add-iam-policy-binding partydecor-database-url \
  --member="serviceAccount:partydecor-runner@YOUR_PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

Deploy the image. Replace all uppercase placeholders with your real values:

```bash
gcloud run deploy partydecor-pos \
  --image=asia-south1-docker.pkg.dev/YOUR_PROJECT_ID/partydecor/pos:COMMIT_SHA \
  --region=asia-south1 \
  --platform=managed \
  --service-account=partydecor-runner@YOUR_PROJECT_ID.iam.gserviceaccount.com \
  --add-cloudsql-instances=YOUR_PROJECT_ID:asia-south1:partydecor-db \
  --set-env-vars=APP_ENV=production,SEED_DEMO_DATA=false \
  --set-secrets=APP_SECRET=partydecor-app-secret:latest,DATABASE_URL=partydecor-database-url:latest \
  --min=0 \
  --max=3 \
  --memory=1Gi \
  --cpu=1 \
  --timeout=300 \
  --allow-unauthenticated
```

The application refuses to start in production if `APP_SECRET` is still the development default or shorter than 32 characters. The first production user should register through the login screen; no default demo owner account is seeded in production.

After deployment:
```bash
gcloud run services describe partydecor-pos --region=asia-south1
```
Open the HTTPS service URL shown by Cloud Run. Test registration, login, tenant isolation, a checkout, a booking payment, and a CSV export before inviting a business.

### 4.9 Domain and HTTPS

1. In Cloud Run, open the service and choose custom domains / domain mappings (availability may vary by region/account).
2. Verify domain ownership.
3. Add the DNS records Google provides.
4. Wait for certificate provisioning.
5. Test HTTPS, login, logout and invoice printing.

## 5. Database and tenant model

Core tables:
- `tenants`, `users`
- `products`, `customers`, `bookings`
- `sales`, `sale_items`
- `stock_movements`
- `booking_payments`
- `suppliers`, `purchases`, `purchase_lines`
- `store_settings`, `audit_logs`

Every business record has a `tenant_id` or belongs through a tenant-owned parent. API routes scope reads and writes to the authenticated user's tenant. Integration tests create a second tenant and verify that it cannot see the first tenant's products/customers.

## 6. Backup and restore

For local Docker PostgreSQL:
```bash
docker compose exec -T db pg_dump -U partypos birthday_pos > partydecor-backup.sql
```
Restore into a stopped/empty target database:
```bash
cat partydecor-backup.sql | docker compose exec -T db psql -U partypos birthday_pos
```

For Cloud SQL, configure automated backups and test restoration to a separate instance before relying on the backup policy. A backup that has never been restored is not a verified recovery plan.

## 7. Run automated tests

Install dependencies, then:
```powershell
python tests/smoke_test.py
```

The test suite covers:
- Health endpoint and login
- Tenant session and cross-tenant data isolation
- Product listing and checkout
- Automatic stock deduction
- Purchase receipt and stock ledger
- Booking payment and balance calculation
- Supplier management
- Store settings and staff creation
- Invoice detail and CSV export
- Dashboard, inventory and reports

JavaScript syntax check (if Node.js is installed):
```bash
node --check frontend/app.js
```

## 8. Production-readiness checklist before selling

Do not treat a successful local test as a complete security/compliance audit. Before taking real customer data or payments:

- Add Alembic database migrations and test upgrades from every released schema.
- Replace the custom token scheme with a reviewed OAuth2/JWT or secure server-side session implementation; use secure, HttpOnly cookies where appropriate.
- Add login rate limiting, password reset, email verification, MFA for owners and session revocation.
- Enforce role permissions consistently on every write endpoint.
- Add automated backups, restore drills, monitoring, alerting and error reporting.
- Add proper tax configuration and invoice numbering rules for the target jurisdiction.
- Add payment-gateway integration only after provider onboarding and webhook signature verification.
- Add receipt printer testing (58mm / 80mm ESC/POS), barcode scanner testing and offline/network failure handling.
- Add concurrency tests for stock and checkout; use PostgreSQL transaction/locking tests.
- Review privacy notices, data retention, customer consent and applicable Sri Lankan business/tax requirements.
- Run an independent penetration test and tenant-isolation review before multi-customer commercial launch.

## 9. Project structure

```text
partydecor-pos/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   └── main.py
│   ├── create_tenant.py
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── app.js
│   └── style.css
├── tests/
│   └── smoke_test.py
├── Dockerfile
├── docker-compose.yml
├── cloudbuild.yaml
├── setup-and-run.ps1
├── start-windows.bat
├── .env.example
├── .dockerignore
└── README.md
```

## 10. Default deployment settings

- Python: 3.11
- Web server: Uvicorn
- Backend: FastAPI
- ORM: SQLAlchemy 2
- Local database: SQLite
- Production database: PostgreSQL / Cloud SQL
- Container: Docker
- Hosting: Google Cloud Run
- Suggested first region: `asia-south1` (Mumbai), subject to latency, availability and pricing checks.


## 11. Mobile, tablet, accessibility and technical SEO

The interface has been hardened for narrow phones, tablets and desktop:
- Phone navigation uses a slide-in drawer with a scrim, close-on-navigation and Escape-key support.
- Product tiles are native keyboard-operable buttons; dialogs receive focus, trap Tab navigation, close with Escape and restore focus.
- Visible keyboard focus rings, labelled search/login fields, active navigation semantics and live status announcements are included.
- Touch controls have larger hit areas; form text is 16px on mobile to avoid unwanted browser zoom.
- Tables scroll within their own containers instead of forcing the whole page wider.
- Responsive layouts collapse the POS bill, dashboard columns and forms at smaller widths.
- `prefers-reduced-motion` is respected.
- The page supports browser zoom; do not add `maximum-scale=1` or `user-scalable=no`.

### Important SEO decision

This application is an authenticated business POS, not a public marketing website. Its sign-in and tenant workspaces should **not** be indexed by search engines. Therefore:
- Page title, meta description and Open Graph / Twitter share metadata are present.
- `noindex, nofollow` is set intentionally.
- `/robots.txt` disallows crawling of the private application.
- `/sitemap.xml` is intentionally empty until public pages exist.
- A canonical URL is **pending** because no production domain was supplied.
- No Product, LocalBusiness, Event or other structured data is added: the current app is not a public product catalogue and has no verified public business identity.
- The current interface has no photographic hero/product images, so image conversion, responsive image sources and lazy loading are not applicable yet. The chart and decoration symbols are inline SVG/emoji, not remote images.

For SEO, create a separate public landing website (for example `/` on the marketing domain) with pricing, feature pages, contact details and genuinely public product/service information. Keep the POS app on a separate subdomain such as `app.example.com`. Only then configure canonical URLs, indexable sitemap entries, and accurate Organization / SoftwareApplication structured data.

### Production domain configuration (pending)

No production domain was provided. Do not publish placeholder canonical URLs. Once you own a domain:
1. Decide the public marketing domain and the private POS app subdomain.
2. Configure the Cloud Run domain mapping and DNS records shown by Google.
3. Enable HTTPS and wait until the managed certificate is active.
4. Update the public marketing site's canonical, sitemap and robots directives to the verified HTTPS domain.
5. Keep the POS app `noindex` unless there is a deliberate, reviewed reason to make a page public.

### Performance notes

The app uses a small vanilla JavaScript frontend, no frontend framework and no third-party analytics/tag manager. The application script is deferred. There are currently no external product photographs or hero image to optimize. No Lighthouse/Core Web Vitals score is claimed: run Lighthouse against the deployed URL on a real mobile connection before launch.

## 12. QA checks for this release

Run:
```powershell
python tests/smoke_test.py
node --check frontend/app.js
```

The browser-level responsive walkthrough is also described in `MOBILE_SEO_QA.md`. Test representative widths including 360px, 390px, 768px, 1024px and 1440px. Check the full POS flow and every modal at 200% browser zoom.

## 13. Deployment, updates and rollback

For Cloud Run, deploy immutable image tags (the Cloud Build config uses the commit SHA). Do not overwrite a `latest` tag as your only release reference.

After deploying a new revision:
1. Open the Cloud Run service URL over HTTPS.
2. Register or sign in with a test business.
3. Verify POS checkout, booking creation/payment, inventory purchase, reports and invoice print.
4. Check mobile and desktop layouts.
5. Inspect Cloud Run logs and `/api/health`.

To roll back to a previous Cloud Run revision:
```bash
gcloud run revisions list --service=partydecor-pos --region=asia-south1
gcloud run services update-traffic partydecor-pos \
  --region=asia-south1 \
  --to-revisions=PREVIOUS_REVISION_NAME=100
```

Database schema changes need a separate backup and migration plan. Rolling back application code does not automatically roll back database changes. Take and verify a Cloud SQL backup before any schema migration. Never run `docker compose down -v` on a data volume you need to keep.

## 5. Netlify frontend + separate FastAPI backend (GitHub deployment)

Netlify serves the static frontend only. It does **not** run this Python FastAPI application as a conventional long-running server. Deploy the API separately (the included `render.yaml` is a Render Blueprint starter) and use a managed PostgreSQL database for persistent production data.

### 5.1 Netlify

This repository contains the project under `partydecor-pos/`. In Netlify choose **Add new project → Import an existing project → GitHub**, select the repository, and use:

- Base directory: `partydecor-pos`
- Build command: leave blank
- Publish directory: `frontend`

The root `netlify.toml` contains these settings and rewrites `/assets/*` to the corresponding published frontend files. The SPA fallback serves `index.html` for app routes.

### 5.2 Deploy the API

Deploy the `partydecor-pos` folder as a Docker web service on a Python/Docker-capable host. The included `render.yaml` is a starter blueprint. Provision a managed PostgreSQL database and set these backend environment variables:

- `APP_ENV=production`
- `APP_SECRET`: generate a unique secret with at least 32 characters
- `DATABASE_URL`: PostgreSQL SQLAlchemy URL, using the provider's **internal** connection URL where available
- `SEED_DEMO_DATA=false`
- `CORS_ORIGINS`: exact Netlify site origin, e.g. `https://your-site.netlify.app` (comma-separated if using multiple trusted origins)

Do not use SQLite for production because local container files are not durable across redeployments/restarts. Do not put secrets in GitHub or frontend files.

### 5.3 Connect Netlify frontend to the API

After the backend is deployed and `/api/health` returns `{"status":"ok"...}`, edit `partydecor-pos/frontend/app-config.js` in GitHub and set:

```js
window.PARTYDECOR_API_BASE = "https://YOUR-BACKEND-HOST";
```

Use the backend origin only (no trailing slash and no `/api`). Commit the change. Netlify will redeploy automatically. Set `CORS_ORIGINS` on the backend to the exact Netlify origin.

### 5.4 Verify

- Open the Netlify site and check that the login screen loads.
- Open `https://YOUR-BACKEND-HOST/api/health` and confirm the health response.
- Test login, product listing, bill preview, checkout, bookings, and reports.
- Check browser developer tools → Console/Network for CORS errors or failed API requests.

A successful static Netlify deploy alone does not mean the complete POS is online: the API and persistent database must also be deployed and connected.
