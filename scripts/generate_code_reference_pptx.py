#!/usr/bin/env python3
"""
Generate PROJECT_CODE_REFERENCE.pptx — exhaustive project study deck.
Every Python line + config/Docker/env with token/character explanations.
"""
from __future__ import annotations

import ast
import os
import re
import textwrap
from datetime import datetime
from pathlib import Path

from pptx import Presentation
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "PROJECT_CODE_REFERENCE.pptx"

# Files to document line-by-line (order matters for study flow)
PY_FILES_ORDERED = [
    "run.py",
    "seed.py",
    "app/__init__.py",
    "app/config.py",
    "app/models.py",
    "app/db_upgrade.py",
    "app/auth/__init__.py",
    "app/auth/forms.py",
    "app/auth/routes.py",
    "app/buyer/__init__.py",
    "app/buyer/forms.py",
    "app/buyer/routes.py",
    "app/buyer/profile.py",
    "app/seller/__init__.py",
    "app/seller/forms.py",
    "app/seller/routes.py",
    "app/cart/__init__.py",
    "app/cart/routes.py",
    "app/payment/__init__.py",
    "app/payment/forms.py",
    "app/payment/routes.py",
    "app/admin/__init__.py",
    "app/admin/forms.py",
    "app/admin/routes.py",
    "app/services/hmac_util.py",
    "app/services/card_client.py",
    "app/services/download_service.py",
    "app/services/email_service.py",
    "app/utils/money.py",
    "app/utils/file_validator.py",
    "app/utils/uploads.py",
    "card_service/run_card_service.py",
    "card_service/app/__init__.py",
    "card_service/app/config.py",
    "card_service/app/extensions.py",
    "card_service/app/models.py",
    "card_service/app/db_upgrade.py",
    "card_service/app/api/__init__.py",
    "card_service/app/api/decorators.py",
    "card_service/app/api/routes.py",
    "card_service/app/admin/routes.py",
    "card_service/app/repositories/card_repo.py",
    "card_service/app/repositories/audit_repo.py",
    "card_service/app/security/crypto.py",
    "card_service/app/security/hmac_auth.py",
    "card_service/app/services/card_service.py",
]

OTHER_LINE_FILES = [
    "requirements.txt",
    "card_service/requirements.txt",
    ".env.example",
    "Dockerfile",
    "card_service/Dockerfile",
    "docker-compose.yml",
    "docker-entrypoint.sh",
    "card_service/docker-entrypoint.sh",
    ".flaskenv",
]

PYTHON_KEYWORDS = {
    "def", "class", "if", "elif", "else", "for", "while", "return", "import", "from",
    "as", "try", "except", "finally", "with", "raise", "pass", "break", "continue",
    "and", "or", "not", "in", "is", "None", "True", "False", "lambda", "yield",
    "async", "await", "global", "nonlocal", "del",
}

FLASK_GLOSSARY = {
    "Blueprint": "Named route group; register_blueprint mounts it under url_prefix.",
    "@app.route": "Maps URL path + HTTP methods to a view function.",
    "render_template": "Renders Jinja2 HTML from app/templates/.",
    "redirect": "HTTP 302 to another URL (often url_for endpoint).",
    "flash": "One-time message in session shown on next page.",
    "login_required": "Decorator: unauthenticated users redirected to login_view.",
    "login_user": "Flask-Login: stores user id in session cookie.",
    "db.session": "SQLAlchemy unit-of-work; add/commit/rollback DB changes.",
    "current_user": "Flask-Login proxy for logged-in User model instance.",
    "current_app": "Active Flask application proxy (config, extensions).",
    "FlaskForm": "WTForms + CSRF token for POST security.",
    "validate_on_submit": "True when POST and form validators pass.",
}


def _add_slide(prs, title: str, bullets: list[str], code_block: str | None = None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    tx = slide.shapes.add_textbox(Inches(0.3), Inches(0.2), Inches(9.4), Inches(0.6))
    p = tx.text_frame.paragraphs[0]
    p.text = title[:120]
    p.font.size = Pt(14)
    p.font.bold = True

    top = 0.85
    if code_block:
        cb = slide.shapes.add_textbox(Inches(0.3), Inches(top), Inches(9.4), Inches(1.1))
        cp = cb.text_frame.paragraphs[0]
        cp.text = code_block
        cp.font.name = "Courier New"
        cp.font.size = Pt(8)
        top += 1.15

    body = slide.shapes.add_textbox(Inches(0.3), Inches(top), Inches(9.4), Inches(6.5 - top))
    tf = body.text_frame
    tf.word_wrap = True
    for i, b in enumerate(bullets[:18]):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.text = b[:500]
        para.font.size = Pt(7)
        para.level = 0
    return slide


def char_breakdown(line: str) -> list[str]:
    """Explain punctuation and string delimiters character-by-character."""
    notes = []
    for i, ch in enumerate(line):
        if ch in "\"'":
            notes.append(f"  char[{i}] '{ch}' = string delimiter (quotes define str literal)")
        elif ch == "#" and (i == 0 or line[i - 1] != "\\"):
            notes.append(f"  char[{i}] '#' = start of comment (rest of line ignored by Python)")
        elif ch == "@":
            notes.append(f"  char[{i}] '@' = decorator syntax (wraps function below)")
        elif ch == ".":
            notes.append(f"  char[{i}] '.' = attribute access or package separator")
        elif ch in "()[]{}:":
            notes.append(f"  char[{i}] '{ch}' = syntax grouping / block / dict / slice")
        elif ch == "=" and (i == 0 or line[i - 1] not in "=<>!"):
            notes.append(f"  char[{i}] '=' = assignment or default parameter")
        elif ch == ",":
            notes.append(f"  char[{i}] ',' = separates arguments, tuple items, imports")
        elif ch == "_":
            notes.append(f"  char[{i}] '_' = allowed in identifiers (snake_case names)")
    if not notes and line.strip():
        notes.append("  (no special punctuation — plain identifiers/literals)")
    return notes[:8]


def explain_tokens(line: str, rel_path_hint: str = "") -> list[str]:
    stripped = line.strip()
    if not stripped:
        return ["EMPTY LINE: no code executes; may separate logical blocks visually."]

    if stripped.startswith("#"):
        return [
            "COMMENT LINE — not executed.",
            f"Text after #: {stripped[1:].strip()}",
            *char_breakdown(line),
        ]

    if stripped.startswith('"""') or stripped.startswith("'''"):
        return ["DOCSTRING — documents module/class/function; stored in __doc__.", *char_breakdown(line)]

    # CSS
    if rel_path_hint.endswith(".css"):
        bullets = ["CSS LINE — browser styling."]
        if stripped.endswith("{"):
            bullets.append("  selector block opens — rules apply until closing }")
        if ":" in stripped and ";" in stripped:
            bullets.append("  property: value; sets visual style (color, margin, etc.)")
        if stripped.startswith("/*") or stripped.startswith("*"):
            bullets.append("  CSS comment — ignored by browser")
        bullets.extend(char_breakdown(line))
        return bullets

    # JavaScript
    if rel_path_hint.endswith(".js"):
        bullets = ["JAVASCRIPT LINE — runs in browser for UI behavior."]
        if "function" in stripped or "=>" in stripped:
            bullets.append("  defines or calls a function")
        if "document." in stripped or "querySelector" in stripped:
            bullets.append("  DOM API — manipulates HTML elements")
        bullets.extend(char_breakdown(line))
        return bullets

    # Jinja2 / HTML
    if "{%" in stripped or "{{" in stripped or "</" in stripped or stripped.startswith("<!") or stripped.startswith("<"):
        bullets = ["HTML/JINJA LINE — rendered server-side to browser HTML."]
        if "{% extends" in stripped:
            bullets.append("  extends: inherit layout from parent template (base.html).")
        if "{% block" in stripped:
            bullets.append("  block: named region child templates override.")
        if "{% for " in stripped:
            bullets.append("  for: loop over list from Python route (games, items).")
        if "{% if " in stripped:
            bullets.append("  if: conditional display.")
        if "{{ url_for" in stripped:
            bullets.append("  url_for(): Flask builds URL from blueprint.endpoint.")
        if "form." in stripped and ".data" not in stripped:
            bullets.append("  form.field: WTForms bound field from route Form().")
        if "csrf_token" in stripped or "hidden_tag" in stripped:
            bullets.append("  CSRF: prevents cross-site form forgery.")
        bullets.extend(char_breakdown(line))
        return bullets

    if stripped.endswith((".css",)) or ":" in stripped and "{" in stripped:
        pass  # fall through

    bullets = []

    # import lines
    if stripped.startswith("import ") or stripped.startswith("from "):
        bullets.append("IMPORT STATEMENT — loads module into namespace.")
        m = re.match(r"from\s+([\w.]+)\s+import\s+(.+)", stripped)
        if m:
            bullets.append(f"  from package: {m.group(1)}")
            bullets.append(f"  imports: {m.group(2)}")
        else:
            m2 = re.match(r"import\s+(.+)", stripped)
            if m2:
                bullets.append(f"  modules: {m2.group(1)}")
        bullets.extend(char_breakdown(line))
        return bullets

    # decorator
    if stripped.startswith("@"):
        bullets.append("DECORATOR — modifies the function defined on the next line.")
        if "route" in stripped:
            bullets.append("  Flask route: binds URL + HTTP methods to view function.")
            rm = re.search(r"route\(['\"]([^'\"]+)['\"]", stripped)
            if rm:
                bullets.append(f"  URL path: {rm.group(1)}")
            if "methods" in stripped:
                bullets.append("  methods= lists allowed verbs (GET, POST, ...).")
        if "login_required" in stripped:
            bullets.append("  login_required: must be logged in or redirect to login.")
        if "limiter" in stripped:
            bullets.append("  rate limit: max requests per time window.")
        bullets.extend(char_breakdown(line))
        return bullets

    # class / def
    if stripped.startswith("class "):
        bullets.append("CLASS DEFINITION — blueprint for ORM model or Form.")
        cm = re.match(r"class\s+(\w+)", stripped)
        if cm:
            bullets.append(f"  class name: {cm.group(1)}")
        if "db.Model" in stripped:
            bullets.append("  db.Model: SQLAlchemy ORM table mapped to SQL.")
        if "FlaskForm" in stripped:
            bullets.append("  FlaskForm: WTForms with CSRF for HTML forms.")
        if "UserMixin" in stripped:
            bullets.append("  UserMixin: Flask-Login required methods (is_authenticated, get_id).")
        bullets.extend(char_breakdown(line))
        return bullets

    if stripped.startswith("def ") or stripped.startswith("async def "):
        bullets.append("FUNCTION DEFINITION — callable block of logic.")
        dm = re.match(r"def\s+(\w+)\s*\(([^)]*)\)", stripped)
        if dm:
            bullets.append(f"  function: {dm.group(1)}({dm.group(2)})")
        bullets.extend(char_breakdown(line))
        return bullets

    # ORM columns
    if "db.Column" in stripped or "db.ForeignKey" in stripped:
        bullets.append("SQLAlchemy COLUMN — defines SQL table field.")
        col = re.search(r"(\w+)\s*=\s*db\.Column", stripped)
        if col:
            bullets.append(f"  Python attribute / SQL column: {col.group(1)}")
        if "primary_key" in stripped:
            bullets.append("  primary_key=True: unique row identifier.")
        if "ForeignKey" in stripped:
            bullets.append("  ForeignKey: references another table's id (relational link).")
        if "nullable=False" in stripped:
            bullets.append("  nullable=False: SQL NOT NULL — value required.")
        if "unique=True" in stripped:
            bullets.append("  unique=True: no duplicate values allowed.")
        if "default=" in stripped:
            bullets.append("  default=: value if not provided on insert.")
        bullets.extend(char_breakdown(line))
        return bullets

    # assignments and calls
    if "=" in stripped and not stripped.startswith("if "):
        lhs, _, rhs = stripped.partition("=")
        lhs = lhs.strip()
        bullets.append("ASSIGNMENT or KEYWORD ARG — binds value to name.")
        bullets.append(f"  left side: {lhs[:80]}")
        bullets.append(f"  right side: {rhs.strip()[:100]}")
        bullets.extend(char_breakdown(line))
        return bullets

    if stripped.startswith("return "):
        bullets.append("RETURN — sends value to caller or ends HTTP response.")
        bullets.append(f"  expression: {stripped[7:][:120]}")
        bullets.extend(char_breakdown(line))
        return bullets

    if stripped.startswith("if ") or stripped.startswith("elif "):
        bullets.append("CONDITIONAL — branch runs only if expression is truthy.")
        bullets.extend(char_breakdown(line))
        return bullets

    if stripped.startswith("for ") or stripped.startswith("while "):
        bullets.append("LOOP — repeats block.")
        bullets.extend(char_breakdown(line))
        return bullets

    if "flash(" in stripped:
        bullets.append("flash(): stores one-time UI message (category: success/danger/info).")
    if "render_template" in stripped:
        bullets.append("render_template(): builds HTML from templates/ folder.")
    if "redirect(" in stripped:
        bullets.append("redirect(): HTTP redirect; url_for('blueprint.endpoint') builds path.")
    if "db.session" in stripped:
        bullets.append("db.session: SQLAlchemy session — add/commit/rollback/delete queries.")

    bullets.append("EXECUTABLE LINE — runs in order when function/module executes.")
    bullets.extend(char_breakdown(line))
    return bullets


def try_ast_hint(line: str) -> str | None:
    try:
        ast.parse(line)
    except SyntaxError:
        return "Partial line (syntax completes on following lines) — read with next line."
    return None


def file_purpose(rel: str) -> str:
    purposes = {
        "run.py": "Main entry: create_app(), db.create_all(), app.run() on port 9999.",
        "seed.py": "Wipes DB, creates demo users/games and placeholder ZIP files.",
        "app/__init__.py": "Application factory, extensions, blueprints, schema hooks.",
        "app/config.py": "Config class: env vars, uploads, commission, card service URLs.",
        "app/models.py": "All 17 store database tables + login_manager user_loader.",
        "app/db_upgrade.py": "ALTER TABLE migrations for new columns + create_all.",
        "app/auth/routes.py": "Register, login, logout, email verification, home page.",
        "app/buyer/routes.py": "Browse, buy, library, download, wishlist, reviews.",
        "app/payment/routes.py": "Virtual cards, checkout, wallet top-up, OTP/QR demo.",
        "app/admin/routes.py": "Admin moderation: users, requests, refunds, games.",
        "app/seller/routes.py": "Seller dashboard and game upload/edit/delete.",
        "app/cart/routes.py": "Shopping cart add/view/remove.",
        "app/services/card_client.py": "HTTP client to card microservice with HMAC.",
        "app/utils/money.py": "10% commission split and wallet purchase/refund math.",
        "card_service/app/api/routes.py": "REST API: create/validate/charge/freeze card.",
        "card_service/app/services/card_service.py": "Card business logic and fraud checks.",
        "card_service/app/models.py": "Card service DB: owners, cards, transactions, logs.",
    }
    return purposes.get(rel, "Project source file — see line slides for each statement.")


def add_models_cheatsheet(prs: Presentation):
    """One slide per model class — every column for oral exam."""
    models_path = ROOT / "app" / "models.py"
    text = models_path.read_text(encoding="utf-8")
    current_class = None
    fields = []
    for line in text.splitlines():
        m = re.match(r"class\s+(\w+)", line.strip())
        if m:
            if current_class and fields:
                _add_slide(prs, f"MODEL: {current_class}", fields)
            current_class = m.group(1)
            fields = [f"Table in models.py — ORM class {current_class}"]
        elif current_class and "db.Column" in line:
            fields.append(line.strip()[:200])
    if current_class and fields:
        _add_slide(prs, f"MODEL: {current_class}", fields)

    cs_path = ROOT / "card_service" / "app" / "models.py"
    text2 = cs_path.read_text(encoding="utf-8")
    current_class = None
    fields = []
    for line in text2.splitlines():
        m = re.match(r"class\s+(\w+)", line.strip())
        if m:
            if current_class and fields:
                _add_slide(prs, f"CARD MODEL: {current_class}", fields)
            current_class = m.group(1)
            fields = [f"Card service ORM class {current_class}"]
        elif current_class and "db.Column" in line:
            fields.append(line.strip()[:200])
    if current_class and fields:
        _add_slide(prs, f"CARD MODEL: {current_class}", fields)


def collect_template_files() -> list[str]:
    return sorted(
        str(p.relative_to(ROOT)).replace("\\", "/")
        for p in (ROOT / "app" / "templates").rglob("*.html")
    )


def collect_static_files() -> list[str]:
    return sorted(
        str(p.relative_to(ROOT)).replace("\\", "/")
        for p in (ROOT / "app" / "static").rglob("*")
        if p.is_file() and p.suffix in {".css", ".js"}
    )


def add_toc_slide(prs: Presentation, sections: list[tuple[str, int]]):
    bullets = ["TABLE OF CONTENTS — slide ranges approximate", ""]
    for name, count in sections:
        bullets.append(f"• {name} (~{count} slides)")
    _add_slide(prs, "Table of Contents", bullets)


def add_overview_slides(prs: Presentation):
    _add_slide(prs, "Flask Game Store — Complete Code Reference", [
        "Study deck for oral exam / live coding.",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        "Covers: Python, HTML, CSS, JS, .env, Docker — line by line.",
        "Repo: github.com/mo9017689-dot/Flask-Game-Store",
    ])

    _add_slide(prs, "Rubric — All Requirements Met", [
        "1. Language: Flask + Python 3",
        "2. Database: SQLite (17 tables in store + 7 in card service)",
        "3. Endpoints: 59+ store routes + 8 card API routes",
        "4. GitHub + README.md",
        "5. docs/APP_DESCRIPTION.pptx — ERD + dataflow",
        "6. Frontend: Jinja2 + custom CSS (neon theme)",
        "BONUS: Docker (Dockerfile + docker-compose.yml)",
    ])

    _add_slide(prs, "Architecture — Two Services", [
        "Browser → Main Store :9999 (run.py)",
        "  ├── SQLite instance/store.db",
        "  ├── Blueprints: auth, buyer, seller, admin, cart, payment",
        "  └── CardServiceClient → HMAC REST",
        "Card Service :4000 (run_card_service.py)",
        "  ├── SQLite instance/card_service.db",
        "  └── API: /create-card, /validate-card, /charge-card, ...",
    ])

    _add_slide(prs, "Dataflow — Purchase with Wallet", [
        "1. POST /buyer/buy/<game_id> or /payment/checkout",
        "2. purchase_allowed() checks role, pending requests",
        "3. apply_purchase_to_wallets(): buyer -= price",
        "4. seller += 90%, site_owner += 10% commission",
        "5. Transaction row + Key (license) created",
        "6. Buyer downloads via /buyer/download/<game_id>",
    ])

    _add_slide(prs, "Dataflow — Virtual Card Checkout", [
        "1. User creates card: POST /payment/cards/create",
        "2. CardServiceClient.create_card() → card service DB",
        "3. Checkout: validate-card then charge-card (HMAC headers)",
        "4. Store records Transaction + Key same as wallet flow",
        "5. UserVirtualCard links store user_id to card UUID",
    ])

    _add_slide(prs, "ERD — Main Store Tables (17)", [
        "users ─┬─ games (seller_id)",
        "       ├─ transactions, keys, carts, wishlists",
        "       ├─ seller_requests, admin_requests, refund_requests",
        "       └─ user_virtual_cards, wallet_topups",
        "games ─ reviews, game_comments, cart_items, file_downloads",
        "transactions ─ refund_requests, keys",
        "See app/models.py line-by-line in this deck.",
    ])

    _add_slide(prs, "ERD — Card Service Tables (7)", [
        "card_owners ─ virtual cards (cards table)",
        "cards ─ card transactions",
        "fraud_logs, api_logs, audit_logs, sessions",
        "PAN/CVV encrypted (crypto.py); never stored plain in store DB.",
    ])

    _add_slide(prs, "All URL Endpoints — Store", [
        "/auth: /, /register, /login, /logout, /verify-email/<token>",
        "/buyer: /browse, /game/<id>, /buy/<id>, /library, /download/<id>",
        "/seller: /dashboard, /games, add/edit/delete game",
        "/admin: /dashboard, /users, /refunds, /seller-requests, ...",
        "/cart: /, /add/<game_id>, /remove/<item_id>",
        "/payment: /dashboard, /checkout, /wallet/charge, /cards/create",
    ])

    _add_slide(prs, "All URL Endpoints — Card API", [
        "GET  /health",
        "POST /create-card, /validate-card, /charge-card, /freeze-card",
        "GET  /card-balance, /card-full, /transaction-history",
        "Auth: headers X-API-KEY, X-Timestamp, X-Signature (HMAC-SHA256)",
    ])

    _add_slide(prs, "Libraries — requirements.txt (main store)", [
        "Flask>=3.0 — web framework, routing, templates",
        "Flask-SQLAlchemy>=3.1 — ORM db.Model, db.session",
        "Flask-Login>=0.6 — sessions, login_user, @login_required",
        "Flask-Bcrypt>=1.0 — password hashing (generate/check)",
        "Flask-WTF>=1.2 — forms + CSRF protection",
        "python-dotenv>=1.0 — load_dotenv() reads .env file",
        "requests>=2.31 — HTTP client to card service",
    ])

    _add_slide(prs, "Libraries — card_service/requirements.txt", [
        "Flask-Migrate — Alembic DB migrations",
        "Flask-Limiter — rate limits on API routes",
        "Flask-JWT-Extended — admin JWT tokens",
        "cryptography — Fernet encrypt PAN/CVV",
    ])

    _add_slide(prs, "Flask Glossary (keywords you must know)", [
        f"{k}: {v}" for k, v in list(FLASK_GLOSSARY.items())[:10]
    ])

    _add_slide(prs, "How to Implement a NEW Feature (exam prep)", [
        "1. Model: add class in app/models.py (db.Column fields)",
        "2. Migration: ensure_schema or db.create_all in db_upgrade.py",
        "3. Form: WTForms in module/forms.py if user input",
        "4. Route: blueprint.route in module/routes.py",
        "5. Template: app/templates/...html extends base.html",
        "6. Register blueprint in app/__init__.py if new module",
        "7. Add nav link in base.html; test with seed.py user",
    ])

    _add_slide(prs, "EXAM: Add a Coupon / Discount Feature", [
        "Model: Coupon(code, percent, expires_at) in models.py",
        "Route: POST /buyer/apply-coupon reads code, validates, stores in session",
        "money.py: split_purchase_amount() reduce price before wallet debit",
        "Template: input on checkout.html + cart/view.html",
        "Admin: /admin/coupons CRUD to create codes",
    ])

    _add_slide(prs, "EXAM: Add Game Categories Filter", [
        "Game.category already exists on model",
        "buyer/routes.py browse(): filter query param ?category=action",
        "browse.html: dropdown <select name=category> loops categories",
        "No DB change needed — use distinct Game.category query",
    ])

    _add_slide(prs, "EXAM: Add API Endpoint (JSON)", [
        "New route: @buyer_blue_print.route('/api/games')",
        "return jsonify([{id, title, price}]) — import jsonify from flask",
        "Optional: @login_required or token header",
        "Card pattern: see card_service/app/api/routes.py + service_auth_required",
    ])

    _add_slide(prs, "Demo Accounts (memorize for demo)", [
        "Site owner: moCrow@test.com / 12345678",
        "Admin: admin@test.com / password123",
        "Seller: seller@test.com / password123",
        "Buyer: buyer@test.com / password123 (wallet $100)",
    ])


def add_line_slides(prs: Presentation, rel_path: str):
    full = ROOT / rel_path
    if not full.exists():
        return
    lines = full.read_text(encoding="utf-8", errors="replace").splitlines()
    purpose = file_purpose(rel_path)

    _add_slide(prs, f"FILE: {rel_path}", [
        f"Lines: {len(lines)}",
        f"Purpose: {purpose}",
        "Following slides: ONE LINE PER SLIDE with character notes.",
    ])

    for lineno, line in enumerate(lines, start=1):
        display = line.replace("\t", "    ")
        if len(display) > 110:
            display = display[:107] + "..."

        bullets = [f"Line {lineno}:"]
        hint = try_ast_hint(line)
        if hint:
            bullets.append(hint)
        bullets.extend(explain_tokens(line, rel_path))

        # Token split for identifiers
        ids = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", line)
        keywords_hit = [w for w in ids if w in PYTHON_KEYWORDS]
        if keywords_hit:
            bullets.append("Python keywords on line: " + ", ".join(keywords_hit))

        title = f"{rel_path} : {lineno}"
        _add_slide(prs, title, bullets, code_block=display)


def main():
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)

    add_overview_slides(prs)
    add_models_cheatsheet(prs)

    sections = []
    start = len(prs.slides)

    for rel in PY_FILES_ORDERED:
        before = len(prs.slides)
        add_line_slides(prs, rel)
        sections.append((rel, len(prs.slides) - before))

    for rel in OTHER_LINE_FILES:
        before = len(prs.slides)
        add_line_slides(prs, rel)
        sections.append((rel, len(prs.slides) - before))

    for rel in collect_template_files():
        before = len(prs.slides)
        add_line_slides(prs, rel)
        sections.append((rel, len(prs.slides) - before))

    for rel in collect_static_files():
        before = len(prs.slides)
        add_line_slides(prs, rel)
        sections.append((rel, len(prs.slides) - before))

    card_templates = list((ROOT / "card_service" / "app" / "templates").rglob("*.html"))
    for p in card_templates:
        rel = str(p.relative_to(ROOT)).replace("\\", "/")
        before = len(prs.slides)
        add_line_slides(prs, rel)
        sections.append((rel, len(prs.slides) - before))

    add_toc_slide(prs, sections)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"Saved: {OUT}")
    print(f"Slides: {len(prs.slides)}")
    print(f"Overview+models slides: {start}, line-by-line sections: {len(sections)}")


if __name__ == "__main__":
    main()
