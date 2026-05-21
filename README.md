# Flask Game Store

A full-stack **Flask/Python** digital game marketplace where buyers browse and purchase games, sellers list titles, and admins moderate the platform. Uses **SQLite** by default (MySQL/PostgreSQL supported via `DATABASE_URL`).

## Requirements checklist

| Requirement | Status |
|-------------|--------|
| Flask / Python | Yes |
| Database with 3+ tables (SQLite) | Yes — 15+ tables |
| 7+ functional endpoints | Yes — 40+ routes |
| README | This file |
| ERD & dataflow documentation | [`docs/APP_DESCRIPTION.md`](docs/APP_DESCRIPTION.md) |
| Frontend | Bootstrap templates |
| Docker (bonus) | `Dockerfile` + `docker-compose.yml` |

## Features

- **Auth**: register, login, logout, email verification (logged in dev mode)
- **Buyer**: browse/search games, wishlist, wallet purchases, library, downloads, reviews
- **Seller**: apply, upload games, dashboard, sales
- **Admin**: users, games, seller requests, transactions
- **Cart & checkout** with optional virtual card service (sandbox)

## Quick start

### 1. Clone and install

```bash
git clone <your-repo-url>
cd Flask_project_version1.2
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

### 2. Seed the database

```bash
python seed.py
```

### 3. Run the app

```bash
python run.py
```

Open **http://127.0.0.1:5000**

### Demo accounts (after `seed.py`)

| Role   | Email            | Password    |
|--------|------------------|-------------|
| Admin  | admin@test.com   | password123 |
| Seller | seller@test.com  | password123 |
| Buyer  | buyer@test.com   | password123 |

Buyer wallet starts at **$100** for test purchases.

## Main API / page endpoints (7+)

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Home / role redirect |
| GET/POST | `/auth/register` | User registration |
| GET/POST | `/auth/login` | Login |
| GET | `/auth/logout` | Logout |
| GET | `/buyer/browse` | Browse games |
| GET | `/buyer/game/<id>` | Game detail |
| POST | `/buyer/buy/<id>` | Purchase with wallet |
| GET | `/buyer/library` | Owned games |
| GET | `/buyer/download/<id>` | Download owned game |
| GET/POST | `/cart/` | View cart |
| POST | `/cart/add/<id>` | Add to cart |
| GET | `/seller/dashboard` | Seller dashboard |
| GET/POST | `/seller/apply` | Seller application |
| GET | `/admin/dashboard` | Admin dashboard |
| GET | `/admin/users` | Manage users |

See [`docs/APP_DESCRIPTION.md`](docs/APP_DESCRIPTION.md) for ERD, dataflow, and architecture.

## Optional: Virtual Card Service

Payment features that use virtual cards require the card microservice on port **4000**:

```bash
cd card_service
pip install -r requirements.txt
python run_card_service.py
```

Wallet-only purchases (`/buyer/buy`) work without the card service.

## Docker (bonus)

```bash
docker compose up --build
```

Store: http://localhost:5000

## Project structure

```
├── app/                 # Main Flask application
│   ├── auth/            # Login, register
│   ├── buyer/           # Browse, buy, library
│   ├── seller/          # List games
│   ├── admin/           # Moderation
│   ├── cart/            # Shopping cart
│   ├── payment/         # Virtual cards (optional)
│   ├── models.py        # SQLAlchemy models
│   └── templates/       # HTML frontend
├── card_service/        # Optional payment microservice
├── docs/                # ERD & dataflow documentation
├── seed.py              # Demo data
├── run.py               # Entry point
└── requirements.txt
```

## Environment variables

Copy `.env.example` to `.env`. Key variables:

- `SECRET_KEY` — Flask session secret
- `DATABASE_URL` — default `sqlite:///store.db`
- `CARD_SERVICE_URL` — optional card API (default `http://127.0.0.1:4000`)

## License

Educational / course project.
