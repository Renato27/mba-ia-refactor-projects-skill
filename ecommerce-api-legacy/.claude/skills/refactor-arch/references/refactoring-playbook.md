# Refactoring playbook (Phase 3)

Each transformation: what it fixes, steps, BEFORE/AFTER. Examples use a generic domain (Product, Order, User, Invoice) and are illustrative: adapt names, paths and imports to the project, and keep the behavior contract from SKILL.md (same routes, payloads, status codes; only documented security deviations). Never add dependencies: use the stdlib, already-declared packages, or what ships with the framework.

Suggested order: T-01, T-15 (skeleton), T-10, T-03, T-02, T-04..T-06, T-07, T-09, T-08, T-11, T-16, T-12..T-14.

---

## T-01 Extract config to an env-based settings module
Fixes: AP-01, AP-11

Steps:
1. Collect every literal secret, DB path, port, host, debug flag, CORS origin, token.
2. Create one config module; read each value from env with a safe default for non-secrets (DB path, port, host `127.0.0.1`, debug `false`).
3. For secrets: if the env var is missing, generate a random per-process dev secret (`secrets.token_hex`, `crypto.randomBytes`) and log a warning. Never keep the old hardcoded value as a fallback.
4. Keep the default port of the original, allow `PORT` override. Debug only when the env flag says so.
5. Add `.env.example` with the variable names and placeholder values (no real secrets). Do not add a dotenv dependency unless already declared; read `os.environ`/`process.env` directly.

Python BEFORE:
```python
app.config["SECRET_KEY"] = "change-me-123"
app.run(host="0.0.0.0", port=5000, debug=True)
```
Python AFTER (`config/settings.py`):
```python
import logging, os, secrets

log = logging.getLogger(__name__)

class Settings:
    def __init__(self, env=os.environ):
        self.port = int(env.get("PORT", 5000))
        self.host = env.get("HOST", "127.0.0.1")
        self.debug = env.get("APP_DEBUG", "false").lower() == "true"
        self.database_path = env.get("DATABASE_PATH", "shop.db")
        self.admin_token = env.get("ADMIN_TOKEN")          # None disables admin endpoints
        self.secret_key = env.get("SECRET_KEY")
        if not self.secret_key:
            self.secret_key = secrets.token_hex(32)
            log.warning("SECRET_KEY not set; using a random per-process key")
```
JS BEFORE:
```js
const SECRET = 'change-me-123';
app.listen(3000);
```
JS AFTER (`src/config/index.js`):
```js
const crypto = require('node:crypto');

function loadConfig(env = process.env) {
  let secret = env.SECRET_KEY;
  if (!secret) {
    secret = crypto.randomBytes(32).toString('hex');
    console.warn('SECRET_KEY not set; using a random per-process key'); // replaced by logger in T-13
  }
  return {
    port: Number(env.PORT) || 3000,
    host: env.HOST || '127.0.0.1',
    databasePath: env.DATABASE_PATH || ':memory:',
    adminToken: env.ADMIN_TOKEN || null,
    secretKey: secret,
  };
}
module.exports = { loadConfig };
```
Note: if the original bound `0.0.0.0` and a documented consumer depends on it, keep the default host the original used but make it overridable, and mention it under Intentional Behavior Changes only if you changed it.

---

## T-02 Parameterized queries
Fixes: AP-02

Steps:
1. Find every query built from variables (see AP-02 signals).
2. Replace values with placeholders and pass a params sequence. Identifiers (table/column names, ORDER BY) cannot be parameters: map them from a fixed allow-list.
3. For dynamic WHERE, build a list of clauses with `?` and a parallel params list.
4. For `LIKE`, put the wildcards in the parameter (`f"%{term}%"`), not in the SQL.

Python (sqlite3) BEFORE:
```python
cur.execute(f"SELECT * FROM products WHERE name LIKE '%{term}%' AND price <= {max_price}")
```
AFTER:
```python
cur.execute("SELECT * FROM products WHERE name LIKE ? AND price <= ?", (f"%{term}%", max_price))
```
Dynamic WHERE:
```python
clauses, params = [], []
if category:
    clauses.append("category = ?"); params.append(category)
if max_price is not None:
    clauses.append("price <= ?"); params.append(max_price)
sql = "SELECT * FROM products" + (" WHERE " + " AND ".join(clauses) if clauses else "")
rows = cur.execute(sql, params).fetchall()
```
SQLAlchemy:
```python
# BEFORE: db.session.execute(text(f"SELECT * FROM users WHERE email = '{email}'"))
db.session.execute(text("SELECT * FROM users WHERE email = :email"), {"email": email})
# or preferably the ORM: User.query.filter_by(email=email) / db.session.scalars(select(User).where(User.email == email))
```
JS (node sqlite3) BEFORE:
```js
db.all(`SELECT * FROM products WHERE name LIKE '%${term}%'`, cb);
```
AFTER:
```js
db.all('SELECT * FROM products WHERE name LIKE ?', [`%${term}%`], cb);
```
Allow-list for identifiers:
```js
const SORTABLE = new Set(['name', 'price', 'created_at']);
const col = SORTABLE.has(req.query.sort) ? req.query.sort : 'name';
db.all(`SELECT * FROM products ORDER BY ${col}`, cb);
```

---

## T-03 Split a God class/module into model / controller / view per domain
Fixes: AP-03, AP-07, AP-09, AP-19

Steps:
1. List the responsibilities in the God unit: connection/schema, per-entity queries, business rules, route registration, response formatting.
2. Group by domain entity (Product, Order, User…). For each: a model (queries + data rules), a controller (use cases), a view/route file (METHOD+path, parsing, rendering).
3. Move SQL into models; rules into controllers; request/response code into views. Misplaced endpoints go to their own domain.
4. Connection/schema/seed go to `database/`, created at the composition root (T-10, T-15).
5. Move code verbatim first (behavior unchanged), then clean. Delete the God file when empty.

Python BEFORE (one file):
```python
@app.route("/orders", methods=["POST"])
def create_order():
    data = request.get_json()
    cur = get_db().cursor()
    cur.execute("SELECT price, stock FROM products WHERE id = ?", (data["product_id"],))
    price, stock = cur.fetchone()
    if stock < data["qty"]:
        return jsonify({"error": "no stock"}), 400
    total = price * data["qty"] * (0.9 if data["qty"] > 10 else 1)
    cur.execute("INSERT INTO orders (product_id, total) VALUES (?, ?)", (data["product_id"], total))
    get_db().commit()
    return jsonify({"total": total}), 201
```
AFTER:
```python
# models/order_model.py: data access only
class OrderModel:
    def __init__(self, db): self.db = db
    def create(self, product_id, total):
        cur = self.db.execute("INSERT INTO orders (product_id, total) VALUES (?, ?)", (product_id, total))
        return cur.lastrowid

# controllers/order_controller.py: rules + orchestration
class OrderController:
    def __init__(self, products, orders): self.products, self.orders = products, orders
    def create(self, data):
        product = self.products.get(data["product_id"]) or _raise(NotFoundError("product"))
        if product["stock"] < data["qty"]:
            raise ValidationError("no stock")
        total = product["price"] * data["qty"] * (BULK_DISCOUNT if data["qty"] > BULK_QTY else 1)
        return {"total": total, "id": self.orders.create(product["id"], total)}

# views/order_views.py: HTTP only
def build_order_blueprint(ctrl):
    bp = Blueprint("orders", __name__)
    @bp.post("/orders")
    def create_order():
        return jsonify(ctrl.create(request.get_json(silent=True) or {})), 201
    return bp
```
JS BEFORE:
```js
class ShopApp {
  constructor() { this.db = new sqlite3.Database(':memory:'); this.setupRoutes(); }
  setupRoutes() { app.post('/checkout', (req, res) => { /* SQL + rules + response */ }); }
}
```
JS AFTER:
```js
// models/order.model.js
class OrderModel { constructor(db) { this.db = db; } create(productId, total) { /* db.run(...) */ } }
// controllers/order.controller.js
class OrderController {
  constructor(orders, products) { this.orders = orders; this.products = products; }
  async checkout(input) { /* validate, apply rules, return plain data or throw AppError */ }
}
// routes/order.routes.js
module.exports = (ctrl) => {
  const r = require('express').Router();
  r.post('/checkout', asyncHandler(async (req, res) => res.status(201).json(await ctrl.checkout(req.body))));
  return r;
};
```

---

## T-04 Secure password hashing with legacy-hash migration
Fixes: AP-04, AP-12

Steps:
1. Hash on write with a salted, slow, stdlib-provided function: Python `werkzeug.security.generate_password_hash` (ships with Flask); Node `crypto.scrypt` with random salt.
2. Verify with the matching check function (constant-time).
3. Legacy migration: existing rows hold the OLD format (plaintext, md5, base64…). On login: if the stored value is in the new format, verify normally; else compare using the old method (constant-time); if it matches, re-hash with the new method and UPDATE the row. This keeps seeded credentials working.
4. Hash seed data at insert time with the new function (seed passwords stay the same as plain input so documented logins keep working).
5. New format must be recognizable: werkzeug hashes start with `scrypt:` / `pbkdf2:`; for Node use a prefix such as `scrypt$<saltHex>$<hashHex>`.
6. Enforce a minimum password length of at least 8 on create and password change (named constant); do not apply it to login, so existing short seeded passwords still log in and get migrated.

Python:
```python
import hmac
from werkzeug.security import generate_password_hash, check_password_hash

NEW_PREFIXES = ("scrypt:", "pbkdf2:")

def verify_and_upgrade(user_row, password, update_hash):
    stored = user_row["password"]
    if stored.startswith(NEW_PREFIXES):
        return check_password_hash(stored, password)
    if hmac.compare_digest(stored.encode(), password.encode()):   # legacy plaintext; adapt to md5/base64 if that was the old format
        update_hash(user_row["id"], generate_password_hash(password))
        return True
    return False

# seed: INSERT ... VALUES (?, ?)  with  generate_password_hash("seed-password")
```
JavaScript (`node:crypto`):
```js
const crypto = require('node:crypto');
const hashPassword = (pw) => {
  const salt = crypto.randomBytes(16);
  return `scrypt$${salt.toString('hex')}$${crypto.scryptSync(pw, salt, 64).toString('hex')}`;
};
const verifyPassword = (pw, stored) => {
  if (!stored.startsWith('scrypt$')) return null;            // legacy: caller handles
  const [, saltHex, hashHex] = stored.split('$');
  const expected = Buffer.from(hashHex, 'hex');
  const actual = crypto.scryptSync(pw, Buffer.from(saltHex, 'hex'), expected.length);
  return crypto.timingSafeEqual(actual, expected);
};
// login: if (verifyPassword(...) === null) { legacy compare; on match -> UPDATE users SET password = hashPassword(pw) }
```
Replace fake tokens (AP-12) with signed ones using stdlib only: Python `itsdangerous.URLSafeTimedSerializer(secret_key)` (ships with Flask) or an HMAC (`hmac.new(secret, payload, 'sha256')`); Node `crypto.createHmac('sha256', secret)`. If the response must keep its original shape, keep the same key name for the token and only change its value (list under Intentional Behavior Changes).

---

## T-05 Remove sensitive data from responses and logs
Fixes: AP-05

Steps:
1. Give each entity a public serializer that omits password/hash/secret/token fields; make it the default.
2. Replace direct row/model dumps in handlers with the serializer.
3. Health/debug endpoints return only status and non-sensitive info (no env, config, paths, secrets).
4. Logs: never log passwords, tokens, full card numbers; mask to the last 4 digits.
5. Record each removed response field under Intentional Behavior Changes.

Python:
```python
class User(db.Model):
    def to_dict(self, include_sensitive=False):
        data = {"id": self.id, "name": self.name, "email": self.email}
        if include_sensitive:
            data["password"] = self.password
        return data
```
```python
def mask_card(number: str) -> str:
    return "*" * max(len(number) - 4, 0) + number[-4:]
log.info("charging card %s", mask_card(card_number))
```
JavaScript:
```js
const toPublicUser = ({ password, ...rest }) => rest;
res.json(toPublicUser(user));
const maskCard = (n) => String(n).replace(/\d(?=\d{4})/g, '*');
logger.info(`charging card ${maskCard(card)}`);
```

---

## T-06 Protect admin/destructive endpoints; remove arbitrary SQL/code execution
Fixes: AP-06, AP-12

Steps:
1. Inventory destructive/admin routes (reset, wipe, delete-all, run-query, debug dumps).
2. Endpoints that execute caller-supplied SQL/code (`eval`, raw `execute(request...)`) have no safe form: REMOVE them, or restrict to the admin token and an allow-list of statements. Prefer removal; list it under Intentional Behavior Changes (route removed or now returns 401/403/404 — state which).
3. Add an auth guard reading `ADMIN_TOKEN` from config (T-01), compared in constant time. If the token is unset, the guarded endpoints are DISABLED (respond 403/404), never open.
4. Clients send the token in a header (e.g. `X-Admin-Token` or `Authorization: Bearer`). Document it in `.env.example`.
5. Missing authorization (AP-12): list the routes that are PUBLIC by nature: index, health, login, sign-up, and read-only catalog listings. Every other route gets an auth guard.
   - Login returns a signed token (`itsdangerous.URLSafeTimedSerializer(secret_key)` in Python; HMAC-SHA256 over `userId.expiry` with `node:crypto` in JS). Keep the original response keys and ADD the token key (or replace a fake token's value).
   - The guard accepts EITHER `Authorization: Bearer <user token>` (verified signature and expiry, user still exists and is active) OR the admin token (T-06 step 3). Admin-token callers act as admin, so existing admin clients and smoke tests keep identical responses.
   - Ownership: a user reads and changes only their own resources (`/users/<id>`, `/orders/user/<id>`, an order's `user_id`), and admins reach everything. Never trust an owner id from the body unless it matches the token's user or the caller is admin. Role/privilege fields (`role`, `type`, `active`) are admin-only.
   - Anonymous → 401; authenticated without permission → 403. List both under Intentional Behavior Changes.

```python
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from flask import g, request

def make_auth(settings, users):
    signer = URLSafeTimedSerializer(settings.secret_key, salt="auth")
    def issue(user_id): return signer.dumps({"uid": user_id})
    def require_auth(admin_only=False):
        def deco(fn):
            @wraps(fn)
            def wrapper(*a, **kw):
                admin = request.headers.get("X-Admin-Token", "")
                if settings.admin_token and hmac.compare_digest(admin, settings.admin_token):
                    g.current_user = {"id": None, "is_admin": True}
                    return fn(*a, **kw)
                bearer = request.headers.get("Authorization", "").removeprefix("Bearer ").strip()
                try:
                    uid = signer.loads(bearer, max_age=settings.token_ttl)["uid"]
                except (BadSignature, SignatureExpired, KeyError, TypeError):
                    raise UnauthorizedError("authentication required")
                user = users.find(uid)
                if not user:
                    raise UnauthorizedError("authentication required")
                g.current_user = {"id": uid, "is_admin": user["role"] == "admin"}
                if admin_only and not g.current_user["is_admin"]:
                    raise ForbiddenError("admin only")
                return fn(*a, **kw)
            return wrapper
        return deco
    return issue, require_auth
# controller: if not (cu["is_admin"] or cu["id"] == owner_id): raise ForbiddenError(...)
```
```js
const sign = (secret, uid, ttlS) => { const p = `${uid}.${Math.floor(Date.now() / 1000) + ttlS}`;
  return `${p}.${crypto.createHmac('sha256', secret).update(p).digest('hex')}`; };
const verify = (secret, tok) => { const [uid, exp, mac] = String(tok).split('.');
  const good = crypto.createHmac('sha256', secret).update(`${uid}.${exp}`).digest('hex');
  return mac && mac.length === good.length && crypto.timingSafeEqual(Buffer.from(mac), Buffer.from(good))
    && Number(exp) > Date.now() / 1000 ? Number(uid) : null; };
```
6. CORS (AP-11): default to NO cross-origin access (empty allow-list) and enable origins only through config (`CORS_ORIGINS`). Never default to `*`.

Python:
```python
import hmac
from functools import wraps
from flask import request

def require_admin(settings):
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **kw):
            supplied = request.headers.get("X-Admin-Token", "")
            if not settings.admin_token or not hmac.compare_digest(supplied, settings.admin_token):
                raise ForbiddenError("admin token required")
            return fn(*a, **kw)
        return wrapper
    return deco
```
JavaScript:
```js
const crypto = require('node:crypto');
const requireAdmin = (config) => (req, res, next) => {
  const supplied = Buffer.from(req.get('X-Admin-Token') || '');
  const expected = Buffer.from(config.adminToken || '');
  const ok = expected.length > 0 && supplied.length === expected.length && crypto.timingSafeEqual(supplied, expected);
  return ok ? next() : next(new ForbiddenError('admin token required'));
};
```

---

## T-07 Centralized error handling
Fixes: AP-16

Steps:
1. Create an error hierarchy (`AppError` with `status_code` and message; subclasses NotFound 404, Validation 400, Conflict 409, Unauthorized 401, Forbidden 403).
2. Controllers/models raise these instead of returning ad-hoc error tuples.
3. One handler turns `AppError` into the ORIGINAL error JSON shape (keep the original key names and status codes) and a generic handler turns anything else into a 500 JSON with a generic message, logging the traceback server-side.
4. Remove per-route try/except that only formats errors; never return `str(e)`.

Python:
```python
class AppError(Exception):
    status_code = 500
    def __init__(self, message): super().__init__(message); self.message = message
class NotFoundError(AppError): status_code = 404
class ValidationError(AppError): status_code = 400

def register_error_handlers(app):
    @app.errorhandler(AppError)
    def handle_app_error(e):
        return jsonify({"error": e.message}), e.status_code   # match the original envelope
    @app.errorhandler(Exception)
    def handle_unexpected(e):
        if isinstance(e, HTTPException):   # from werkzeug.exceptions; a handler for Exception also catches 404/405
            return e
        app.logger.exception("unhandled error")
        return jsonify({"error": "Internal server error"}), 500
```
(A Flask handler registered for `Exception` also receives `HTTPException`s such as 404/405, so pass them through as shown, or render them in the original error shape.)

JavaScript:
```js
class AppError extends Error { constructor(msg, status = 500) { super(msg); this.status = status; } }
class NotFoundError extends AppError { constructor(m) { super(m, 404); } }

const asyncHandler = (fn) => (req, res, next) => Promise.resolve(fn(req, res, next)).catch(next);

// registered LAST in createApp
function errorHandler(err, req, res, next) {
  if (err instanceof AppError) return res.status(err.status).json({ error: err.message });
  logger.error(err.stack || err);
  res.status(500).json({ error: 'Internal server error' });
}
```

---

## T-08 Fix N+1 queries (and paginate lists)
Fixes: AP-13, AP-20

Steps:
1. Identify the loop issuing a query per row.
2. Replace with a single JOIN / GROUP BY query, an `IN (...)` batch, or ORM eager loading; group in memory when needed.
3. Keep the response shape identical (same keys, same ordering).
4. Pagination (AP-20): every list endpoint applies `LIMIT`/`OFFSET`. It reads optional `limit` and `offset` (or `page`) params, which are validated. The default page size comes from config (e.g. `DEFAULT_PAGE_SIZE=100`) and a hard maximum caps it (e.g. 500). The envelope and keys stay the same; add metadata only as NEW keys, if at all. Because results are identical while the dataset is below the default, this is compatible. A list with no limit at all is NOT a resolution of AP-20.

Python (raw) BEFORE:
```python
for order in cur.execute("SELECT * FROM orders").fetchall():
    items = cur.execute("SELECT * FROM order_items WHERE order_id = ?", (order["id"],)).fetchall()
```
AFTER:
```python
rows = cur.execute(
    "SELECT o.id AS order_id, o.total, i.product_id, i.qty "
    "FROM orders o LEFT JOIN order_items i ON i.order_id = o.id ORDER BY o.id").fetchall()
orders = {}
for r in rows:
    o = orders.setdefault(r["order_id"], {"id": r["order_id"], "total": r["total"], "items": []})
    if r["product_id"] is not None:
        o["items"].append({"product_id": r["product_id"], "qty": r["qty"]})
```
SQLAlchemy:
```python
# BEFORE: for t in Task.query.all(): t.owner.name
from sqlalchemy.orm import joinedload
tasks = db.session.scalars(select(Task).options(joinedload(Task.owner))).all()
# counts: db.session.execute(select(Task.owner_id, func.count(Task.id)).group_by(Task.owner_id))
```
JavaScript BEFORE:
```js
for (const o of orders) o.items = await all('SELECT * FROM order_items WHERE order_id = ?', [o.id]);
```
AFTER:
```js
const ids = orders.map((o) => o.id);
const items = ids.length
  ? await all(`SELECT * FROM order_items WHERE order_id IN (${ids.map(() => '?').join(',')})`, ids)
  : [];
const byOrder = new Map();
for (const it of items) (byOrder.get(it.order_id) ?? byOrder.set(it.order_id, []).get(it.order_id)).push(it);
for (const o of orders) o.items = byOrder.get(o.id) ?? [];
```

---

## T-09 Callbacks to async/await and atomic transactions
Fixes: AP-10

Steps:
1. JS: wrap the DB driver in promise helpers (`run`, `get`, `all`) once, in `database/`.
2. Rewrite callback pyramids as sequential `await` code inside `try/catch/finally`.
3. Wrap multi-step writes in `BEGIN` ... `COMMIT`, `ROLLBACK` on error. For a single shared connection, serialize transactions (they must not interleave); a per-request connection or a simple mutex avoids cross-talk.
4. Python: use `with conn:` (sqlite3 commits or rolls back) or `try/commit/except rollback`; ORM: one commit at the end, `db.session.rollback()` on exception.
5. Preserve the original failure responses (status/message) for the same failure cases.
6. One shared connection (e.g. SQLite in-memory, where a second connection would be a different database): statements from other requests must not run inside another request's open transaction. Serialize them with an async mutex. `transaction(fn)` holds the lock for its whole duration and hands `fn` a transaction handle whose `run`/`get`/`all` bypass the lock. Plain `db.run/get/all` acquire the lock per statement. Never leave this as a `shortcut:` comment: implement it, and prove it with a concurrent test (fire N overlapping requests and assert consistent totals).

```js
class Database {
  constructor(raw) { this.raw = raw; this.tail = Promise.resolve(); }
  #exclusive(fn) { const p = this.tail.then(fn, fn); this.tail = p.catch(() => {}); return p; }
  run(sql, p) { return this.#exclusive(() => run(this.raw, sql, p)); }
  all(sql, p) { return this.#exclusive(() => all(this.raw, sql, p)); }
  transaction(fn) {
    return this.#exclusive(async () => {
      const tx = { run: (s, p) => run(this.raw, s, p), all: (s, p) => all(this.raw, s, p), get: (s, p) => get(this.raw, s, p) };
      await tx.run('BEGIN');
      try { const r = await fn(tx); await tx.run('COMMIT'); return r; }
      catch (e) { await tx.run('ROLLBACK'); throw e; }
    });
  }
}
```

JS:
```js
const run = (db, sql, p = []) => new Promise((res, rej) =>
  db.run(sql, p, function (err) { err ? rej(err) : res({ lastID: this.lastID, changes: this.changes }); }));
const all = (db, sql, p = []) => new Promise((res, rej) => db.all(sql, p, (e, r) => (e ? rej(e) : res(r))));

async function createOrder(db, order) {
  await run(db, 'BEGIN');
  try {
    const { lastID } = await run(db, 'INSERT INTO orders (user_id, total) VALUES (?, ?)', [order.userId, order.total]);
    for (const it of order.items) {
      await run(db, 'INSERT INTO order_items (order_id, product_id, qty) VALUES (?, ?, ?)', [lastID, it.productId, it.qty]);
      await run(db, 'UPDATE products SET stock = stock - ? WHERE id = ?', [it.qty, it.productId]);
    }
    await run(db, 'COMMIT');
    return lastID;
  } catch (e) {
    await run(db, 'ROLLBACK');
    throw e;
  }
}
```
Python:
```python
# BEFORE: three execute() calls with commit() after each
def create_order(conn, user_id, items, total):
    with conn:                                  # BEGIN ... COMMIT, ROLLBACK on exception
        order_id = conn.execute("INSERT INTO orders (user_id, total) VALUES (?, ?)", (user_id, total)).lastrowid
        for it in items:
            conn.execute("INSERT INTO order_items (order_id, product_id, qty) VALUES (?, ?, ?)",
                         (order_id, it["product_id"], it["qty"]))
            conn.execute("UPDATE products SET stock = stock - ? WHERE id = ?", (it["qty"], it["product_id"]))
    return order_id
# SQLAlchemy: try: ...add...; db.session.commit() except Exception: db.session.rollback(); raise
```

---

## T-10 Replace global mutable state with injected dependencies
Fixes: AP-08, AP-09

Steps:
1. Find module-level connections, caches, counters, singletons.
2. Create the connection/session in the composition root (T-15) and pass it to models via constructor; models pass nothing global.
3. Python/Flask alternative for per-request connections: open in `get_db()` storing in `flask.g`, close in `teardown_appcontext`.
4. Global caches/counters: remove them, or move into an injected object with explicit lifecycle; if a cache is not needed for correctness, delete it.
5. Controllers receive models/services through constructors; no `import` of a concrete DB from controllers.

Python BEFORE:
```python
conn = sqlite3.connect("shop.db", check_same_thread=False)
def get_products(): return conn.execute("SELECT * FROM products").fetchall()
```
AFTER:
```python
# database/connection.py
from flask import g, current_app
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE_PATH"])
        g.db.row_factory = sqlite3.Row
    return g.db
def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None: db.close()
# app factory: app.teardown_appcontext(close_db)

# models/product_model.py: receives its dependency
class ProductModel:
    def __init__(self, get_connection): self._conn = get_connection
    def all(self): return self._conn().execute("SELECT * FROM products").fetchall()
```
JS BEFORE:
```js
const db = new sqlite3.Database('shop.db');          // module singleton
module.exports = { db };
```
AFTER:
```js
// database/index.js
function createDatabase(path) { return new sqlite3.Database(path); }
// app.js (composition root)
function createApp(config) {
  const db = createDatabase(config.databasePath);
  const products = new ProductModel(db);
  const productController = new ProductController(products);
  ...
}
```

---

## T-11 Deduplicate validation and serialization
Fixes: AP-14, AP-15

Steps:
1. Diff the repeated blocks; define ONE validator per resource (function or schema) returning cleaned data or raising `ValidationError` with the ORIGINAL error messages/status.
2. Validate type, presence, range, length, enum membership at the boundary (controller entry).
3. Move repeated dict builders into a model method (`to_dict`) or a presenter.
4. Move repeated rule lists (valid statuses, roles) to one constants module (T-14).
5. Keep messages and status codes of the original for inputs that were already rejected; new rejections of previously accepted garbage are allowed only if the original crashed (500) on them.

Python:
```python
VALID_STATUSES = ("pending", "paid", "shipped")

def validate_product(data, partial=False):
    errors = []
    name = data.get("name")
    if not partial and not name: errors.append("name is required")
    if name is not None and (not isinstance(name, str) or len(name) > 120): errors.append("invalid name")
    price = data.get("price")
    if price is not None and (not isinstance(price, (int, float)) or isinstance(price, bool) or price < 0):
        errors.append("price must be a non-negative number")
    if errors: raise ValidationError("; ".join(errors))
    return data
```
JavaScript:
```js
function validateProduct(body, { partial = false } = {}) {
  const errors = [];
  if (!partial && !body.name) errors.push('name is required');
  if (body.price !== undefined && !(typeof body.price === 'number' && body.price >= 0)) errors.push('price must be a non-negative number');
  if (errors.length) throw new ValidationError(errors.join('; '));
  return body;
}
```

---

## T-12 Replace deprecated APIs
Fixes: AP-17

Steps: look up each hit in the catalog table (AP-17), confirm against the dependency version declared in the manifest, replace with the modern equivalent, run the app and check that no `DeprecationWarning` remains in the output.

Python:
```python
# BEFORE
created_at = datetime.utcnow()
user = User.query.get(user_id)
# AFTER
from datetime import datetime, timezone
created_at = datetime.now(timezone.utc)
user = db.session.get(User, user_id)
# column default: default=lambda: datetime.now(timezone.utc)
```
Note: `datetime.now(timezone.utc)` is timezone-aware; if the original serialized naive values (`isoformat()` without offset), the output gains `+00:00`. If that changes a response, either keep naive UTC via `datetime.now(timezone.utc).replace(tzinfo=None)` (preserves the contract) or list it as an Intentional Behavior Change.

JavaScript:
```js
// BEFORE
const buf = new Buffer(str, 'base64');
const parsed = url.parse(req.url, true);
// AFTER
const buf = Buffer.from(str, 'base64');
const parsed = new URL(req.url, 'http://localhost');   // parsed.searchParams.get('x')
```

---

## T-13 print/console.log to a logger
Fixes: AP-21

Steps: create one logger setup (Python `logging.getLogger(__name__)` with `basicConfig` at the composition root; Node a tiny `utils/logger.js` wrapping `console` with levels, or an already-declared logger). Replace prints by `info/warning/error`; never log secrets (T-05). Keep startup lines that tests/validation rely on (e.g. "listening on port").

```python
import logging
log = logging.getLogger(__name__)
# BEFORE: print("order created", order_id)
log.info("order created id=%s", order_id)
```
```js
// utils/logger.js
const level = (l) => (...a) => console[l === 'error' ? 'error' : 'log'](`[${new Date().toISOString()}] ${l.toUpperCase()}`, ...a);
module.exports = { info: level('info'), warn: level('warn'), error: level('error') };
// BEFORE: console.log('order created', id)   AFTER: logger.info('order created', id)
```

---

## T-14 Magic numbers/strings, naming, dead code, simplification
Fixes: AP-22, AP-23, AP-24, AP-25

Steps: name constants in one module (or an enum); rename cryptic locals/params and shadowed builtins (internal names only, never public field names in payloads); delete unused imports, unreachable code and commented-out blocks; use early returns and boolean expressions.

```python
# BEFORE
if q > 10: total = total * 0.9
def f(id, d): ...
if x == True: return True
else: return False
# AFTER
BULK_QTY_THRESHOLD = 10
BULK_DISCOUNT = 0.9
if quantity > BULK_QTY_THRESHOLD: total *= BULK_DISCOUNT
def find_product(product_id, data): ...
return bool(x)
```
```js
// BEFORE: if (q > 10) t = t * 0.9;   const d = req.body;
const BULK_QTY_THRESHOLD = 10, BULK_DISCOUNT = 0.9;
if (quantity > BULK_QTY_THRESHOLD) total *= BULK_DISCOUNT;
const payload = req.body;
```
Status enums:
```python
class OrderStatus:
    PENDING = "pending"; PAID = "paid"; SHIPPED = "shipped"
    ALL = (PENDING, PAID, SHIPPED)
```

---

## T-15 Thin routes and app factory / composition root
Fixes: AP-03, AP-07, AP-11

Steps:
1. Create `create_app()` / `createApp()` that: loads config (T-01), builds the database (T-10), builds models, controllers, registers routes/blueprints, registers error handlers (T-07), returns the app. No work at import time other than defining functions.
2. Keep the original entry file as the thin launcher so run commands and imports keep working: `from app import app` must still work; seed scripts that import from the old module must still run (re-export the names they use or update the seed script and keep its command unchanged).
3. Preserve DB auto-creation/seed-on-boot: call `init_db()` inside the factory (or launcher) as the original did.
4. Port: `config.port` (default = original default, overridden by `PORT`). Launch only under `if __name__ == "__main__"` (Python) or when run directly (`require.main === module`, Node).
5. Routes become: parse request, call controller, render response. Nothing else.

Python (`app.py`):
```python
from flask import Flask
from config.settings import Settings
from database.connection import close_db, init_db
from middlewares.error_handler import register_error_handlers

def create_app(settings=None):
    settings = settings or Settings()
    app = Flask(__name__)
    app.config.update(SECRET_KEY=settings.secret_key, DATABASE_PATH=settings.database_path)
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()                               # keeps create-tables/seed-on-boot
    # wire models → controllers → blueprints here
    register_error_handlers(app)
    return app

app = create_app()                              # keeps `from app import app`

if __name__ == "__main__":                      # keeps `python app.py`
    s = Settings()
    app.run(host=s.host, port=s.port, debug=s.debug)
```
Node (`src/app.js` + root launcher):
```js
// src/app.js
function createApp(config) {
  const app = express();
  app.use(express.json());
  const db = createDatabase(config.databasePath);
  // wire models → controllers → routers
  app.use('/', buildRoutes({ /* controllers */ }));
  app.use(errorHandler);                         // last
  return app;
}
module.exports = { createApp };

// original entry path (e.g. src/app.js or server.js as in package.json)
if (require.main === module) {
  const config = loadConfig();
  createApp(config).listen(config.port, () => logger.info(`listening on ${config.port}`));
}
```

---

## T-16 Referential integrity on delete
Fixes: AP-18

Steps:
1. Map parent/child relations (`<entity>_id` columns, ORM relationships).
2. Preferred: enforce at schema level (`FOREIGN KEY ... ON DELETE CASCADE`; SQLite needs `PRAGMA foreign_keys = ON` per connection; ORM `cascade="all, delete-orphan"` / `ondelete="CASCADE"`). Changing an existing schema may not be possible on an existing DB file: then do it in code.
3. In code: delete children and parent inside ONE transaction (T-09).
4. Keep the response of the delete endpoint unchanged.
5. Cover EVERY parent/child relation: declare FKs in `CREATE TABLE` / ORM `ForeignKey(..., ondelete=...)`, and enable `PRAGMA foreign_keys = ON` on every SQLite connection (SQLAlchemy: a `connect` event listener). Writes that reference a missing parent (e.g. an order for a non-existent user) return a 4xx validation error, never a 500. For history rows that must survive (e.g. order items of a deleted product), block the delete (409 Conflict) or soft-delete the parent (`active = 0`). Never leave orphans silently. "Would change the delete response" is not a reason to skip: choose the variant that keeps the response for the cases the original handled correctly.

Python:
```python
def delete_user(conn, user_id):
    with conn:
        conn.execute("DELETE FROM comments WHERE user_id = ?", (user_id,))
        conn.execute("UPDATE tasks SET assignee_id = NULL WHERE assignee_id = ?", (user_id,))
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))
# ORM: tasks = db.relationship("Task", cascade="all, delete-orphan", backref="project")
```
JavaScript:
```js
async function deleteProduct(db, id) {
  await run(db, 'BEGIN');
  try {
    await run(db, 'DELETE FROM order_items WHERE product_id = ?', [id]);
    await run(db, 'DELETE FROM products WHERE id = ?', [id]);
    await run(db, 'COMMIT');
  } catch (e) { await run(db, 'ROLLBACK'); throw e; }
}
// or in schema: FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE  (+ PRAGMA foreign_keys = ON)
```
Decide cascade vs set-null vs block per relation by what the domain implies and by what the original did; if the original silently left orphans, cascading is the safe default for owned children (items, comments) and set-null for soft references (assignee).
