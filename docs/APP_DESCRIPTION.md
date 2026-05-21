# Game Store — Application Description

## Overview

**Flask Game Store** is a web application for buying and selling digital games. Users register as buyers; they can apply to become sellers. Admins manage users, games, and seller requests. Purchases use an internal wallet; optional virtual-card payments integrate with a separate card sandbox service.

**Stack:** Python 3, Flask, SQLAlchemy, SQLite (default), Jinja2 + Bootstrap frontend.

---

## Entity Relationship Diagram (ERD)

Core tables and relationships (simplified to main entities):

```mermaid
erDiagram
    users ||--o{ games : "sells"
    users ||--o{ transactions : "buys"
    users ||--o{ transactions : "receives_sale"
    users ||--o| carts : "has"
    users ||--o{ wishlists : "saves"
    users ||--o{ keys : "owns"
    users ||--o{ seller_requests : "submits"

    games ||--o{ transactions : "sold_in"
    games ||--o{ keys : "licensed_by"
    games ||--o{ reviews : "rated_in"
    games ||--o{ game_comments : "discussed_in"
    games ||--o{ cart_items : "in_cart"

    carts ||--o{ cart_items : "contains"
    cart_items }o--|| games : "references"

    transactions ||--|| keys : "issues"
    transactions ||--o| refund_requests : "may_have"

    users {
        int id PK
        string username
        string email
        string password_hash
        string role
        float wallet_balance
        bool email_verified
    }

    games {
        int id PK
        string title
        float price
        int seller_id FK
        string file_path
        string status
    }

    transactions {
        int id PK
        int user_id FK
        int seller_id FK
        int game_id FK
        float amount
        float commission_amount
        string type
    }

    keys {
        int id PK
        int user_id FK
        int game_id FK
        string license_key
        int transaction_id FK
    }

    carts {
        int id PK
        int user_id FK
    }

    cart_items {
        int id PK
        int cart_id FK
        int game_id FK
    }

    seller_requests {
        int id PK
        int user_id FK
        string status
    }
```

### All database tables (15)

| Table | Purpose |
|-------|---------|
| `users` | Accounts (buyer, seller, admin) |
| `games` | Game listings |
| `transactions` | Purchases, sales, commissions |
| `keys` | License keys after purchase |
| `carts` / `cart_items` | Shopping cart |
| `wishlists` | Saved games |
| `reviews` | Star ratings |
| `game_comments` | Comments on games |
| `seller_requests` | Seller onboarding |
| `wallet_topups` | Wallet funding history |
| `user_virtual_cards` | Link to card service |
| `store_payment_logs` | Payment audit log |
| `refund_requests` | Refund workflow |
| `file_downloads` | Download tracking |
| `flagged_content` | Moderation reports |

---

## Dataflow Diagram

### 1. User registration and login

```mermaid
flowchart LR
    A[Browser] -->|POST /auth/register| B[Auth routes]
    B --> C[(users table)]
    B --> D[EmailService]
    D -->|token link| A
    A -->|GET /auth/verify-email/token| B
    B --> C
    A -->|POST /auth/login| B
    B -->|session| E[Flask-Login]
```

### 2. Game purchase (wallet)

```mermaid
flowchart TD
    U[Buyer] -->|POST /buyer/buy/game_id| R[Buyer routes]
    R --> G{Own game?}
    G -->|yes| L[Library redirect]
    G -->|no| W{Wallet >= price?}
    W -->|no| F[Flash insufficient balance]
    W -->|yes| T[Create Transaction]
    T --> K[Create Key license]
    T --> U2[Update buyer wallet]
    T --> S[Update seller wallet + commission]
    T --> DB[(SQLite DB)]
    U -->|GET /buyer/download/id| D[Send game file]
    D --> FD[file_downloads log]
```

### 3. Seller publishes a game

```mermaid
flowchart LR
    S[Seller] -->|POST /seller/add_game| SR[Seller routes]
    SR --> V[FileValidator]
    V --> UP[uploads/ folder]
    SR --> GM[(games table)]
    A[Admin] -->|approve listing| GM
```

### 4. Admin moderation

```mermaid
flowchart TD
    AD[Admin] -->|/admin/users| UManage[Block / activate users]
    AD -->|/admin/seller-requests| SR[Approve seller role]
    SR --> US[(users.role = seller)]
    AD -->|/admin/games| GManage[Disable games]
```

### 5. Optional virtual card payment

```mermaid
flowchart LR
    B[Buyer] -->|/payment/*| P[Payment routes]
    P -->|HMAC REST| CS[Card Service :4000]
    CS --> CDB[(card_service.db)]
    P --> ST[(store_payment_logs)]
```

---

## Role-based access

| Role | Primary routes |
|------|----------------|
| Guest | `/auth/*`, `/buyer/browse`, `/buyer/game/<id>` |
| Buyer | `/buyer/*`, `/cart/*`, `/payment/*` |
| Seller | `/seller/*` |
| Admin | `/admin/*` |

---

## Security notes (development)

- CSRF protection via Flask-WTF on forms
- Passwords hashed with Bcrypt
- File uploads validated by magic bytes and size limits
- Card service uses HMAC-signed API requests (sandbox only)

For production: set strong `SECRET_KEY`, use HTTPS, configure real SMTP, and do not use default API keys.
