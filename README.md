# Flask Game Store

A Flask/Python digital marketplace where **sellers** upload downloadable games and **buyers** browse, pay, and download them. Payments use an in-app **wallet** plus a separate **Virtual Card Service** (fictional sandbox) that simulates card issuance and charges.

## Tech Stack

| Layer | Technology |
|-------|------------|
| Language | Python 3 |
| Framework | Flask |
| ORM | Flask-SQLAlchemy |
| Auth | Flask-Login, Flask-Bcrypt |
| Forms / CSRF | Flask-WTF |
| Database | SQLite (default); PostgreSQL/MySQL via `DATABASE_URL` |
| Card API | REST + HMAC (requests) |

## Project Structure

```
Flask_project_Final/
├── run.py                 # Main store entry (port 9999)
├── seed.py                # Reset DB + demo users/games
├── app/                   # Main game store
│   ├── auth/              # Register, login, email verification
│   ├── buyer/             # Browse, library, downloads, reviews
│   ├── seller/            # Game CRUD, seller application
│   ├── admin/             # Users, requests, refunds, moderation
│   ├── cart/              # Shopping cart
│   ├── payment/           # Virtual cards, checkout, wallet top-up
│   ├── models.py          # Store database models
│   └── templates/         # Jinja2 UI
├── card_service/          # Virtual card microservice (port 4000)
│   └── run_card_service.py
├── docs/
│   └── APP_DESCRIPTION.pptx  # ERD & dataflow (submission doc)
└── .env.example           # Environment variable template
```

## Requirements Checklist (Course / Rubric)

| Requirement | Status |
|-------------|--------|
| Language: Flask / Python | Yes |
| Database with ≥ 3 tables (SQLite or MySQL) | Yes — 17 tables in main store (`instance/store.db`) |
| ≥ 7 functional endpoints | Yes — 50+ routes on main store; 8 API routes on card service |

See **`docs/APP_DESCRIPTION.pptx`** for the **ERD**, **dataflow diagrams**, and app description (open in PowerPoint, Keynote, or Google Slides).

## Quick Start

### 1. Environment

```bash
cp .env.example .env
# Edit .env if needed (API keys must match between store and card service)
```

### 2. Install dependencies

**Main store** (from project root):

```bash
pip install Flask Flask-SQLAlchemy Flask-Login Flask-Bcrypt Flask-WTF python-dotenv requests
```

**Card service** (optional, for virtual cards):

```bash
pip install -r card_service/requirements.txt
```

### 3. Seed the database (recommended)

```bash
python seed.py
```

Creates demo users, two sample games, and placeholder zip files in `uploads/games/`.

### 4. Run both services

**Terminal 1 — Card service** (port 4000):

```bash
cd card_service
python run_card_service.py
```

**Terminal 2 — Main store** (port 9999):

```bash
python run.py
```

Open: **http://127.0.0.1:9999**

## Demo Accounts

After running `seed.py`:

| Role | Email | Password | Notes |
|------|-------|----------|-------|
| Site owner / Admin | moCrow@test.com | 12345678 | Receives 10% platform commission |
| Admin | admin@test.com | password123 | |
| Seller | seller@test.com | password123 | Owns demo games |
| Buyer | buyer@test.com | password123 | Wallet balance: $100.00 |

## Main URL Prefixes

| Prefix | Module | Examples |
|--------|--------|----------|
| `/auth` | Authentication | `/auth/login`, `/auth/register` |
| `/buyer` | Buyer | `/buyer/browse`, `/buyer/library` |
| `/seller` | Seller | `/seller/dashboard`, `/seller/games` |
| `/admin` | Admin | `/admin/dashboard`, `/admin/refunds` |
| `/cart` | Cart | `/cart/`, `/cart/add/<game_id>` |
| `/payment` | Payments | `/payment/dashboard`, `/payment/checkout` |

## Key Features

- **Roles:** buyer, seller, admin (with application workflows for seller/admin promotion)
- **Commerce:** browse games, cart, direct wallet purchase, checkout with virtual card validation
- **Wallet:** 10% commission to site owner; seller receives 90%
- **Library:** license keys and secure game file downloads
- **Moderation:** admin approval for seller/admin requests, refund handling, game status
- **Virtual cards:** separate microservice with HMAC-signed API (sandbox only)

## Configuration

Important variables in `.env` (see `.env.example`):

- `SECRET_KEY` — Flask session secret (main store)
- `DATABASE_URL` — e.g. `sqlite:///store.db`
- `CARD_SERVICE_URL` — default `http://127.0.0.1:4000`
- `CARD_SERVICE_API_KEY` / `CARD_SERVICE_HMAC_SECRET` — must match card service settings
- `SITE_OWNER_EMAIL` — wallet that receives platform commission
- `PLATFORM_COMMISSION` — default `0.10` (10%)

## Documentation

- **Application Description** — `docs/APP_DESCRIPTION.pptx` (ERD + dataflow for submission)
- **Complete Code Reference** — `docs/PROJECT_CODE_REFERENCE.pptx` (~4,900 slides: every Python line, env, Docker, models, exam prep)
- Regenerate code deck: `python3 scripts/generate_code_reference_pptx.py`

## Docker

Build and run both services:

```bash
cd /Users/ios/Desktop/Flask_project_Final
docker compose build
docker compose up -d
docker compose exec store python seed.py
```

- Store: http://127.0.0.1:9999  
- Card service: http://127.0.0.1:4000  

Stop: `docker compose down`

## GitHub

Push this project to a new public repo (requires [GitHub CLI](https://cli.github.com/) login once):

```bash
gh auth login
gh repo create Flask-Game-Store --public --source=. --remote=origin --push
```

Or create an empty repo on GitHub, then:

```bash
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
git push -u origin master
```

## License / Disclaimer

Virtual card and payment features are **fictional demos for education only**. Do not use this code for real payment processing.
