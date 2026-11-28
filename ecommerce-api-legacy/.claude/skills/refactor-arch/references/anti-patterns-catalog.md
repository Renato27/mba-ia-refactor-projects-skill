# Anti-patterns catalog

Use in Phase 2 (audit) and again in Phase 3 (re-scan). For each entry: run the grep signals over all source files, then READ the lines to confirm. Signals are leads, not proof; entries marked "read-only signal" have no reliable grep and must be found by reading each file. Exclude vendored dirs (`node_modules`, `.venv`, `venv`, `dist`, `build`, `__pycache__`, `.git`, `.claude`).

## Severity definitions

- **CRITICAL**: Serious architecture or security failures that prevent correct operation, expose sensitive data (e.g. hardcoded credentials, SQL injection) or completely violate separation of concerns (e.g. a "God class" holding database, complex logic and routing in the same file).
- **HIGH**: Strong violations of MVC or SOLID that make maintenance and testing much harder (e.g. heavy business logic stuck inside controllers, tight coupling without dependency injection, or mutable global state used across the whole application).
- **MEDIUM**: Standardization problems, code duplication or moderate performance bottlenecks (e.g. N+1 queries, inappropriate middleware use, missing validation on routes).
- **LOW**: Readability improvements, poor variable naming, loose "magic numbers".

Generic regexes below use `grep -rnE`. Placeholders: Python = `*.py`, JS/TS = `*.js,*.mjs,*.ts`.

---

## CRITICAL

### AP-01 Hardcoded credentials / secrets / API keys
- Severity: CRITICAL
- Description: Secrets, passwords, tokens, API keys, DB passwords or payment/SMTP credentials written as literals in source.
- Signals:
  - Generic: `(?i)(secret|password|passwd|pwd|token|api[_-]?key|private[_-]?key|smtp|dsn|credential)[A-Za-z_]*\s*[:=]\s*['"][^'"]{4,}['"]`; strings starting `sk_`, `pk_`, `AKIA`, `ghp_`, `eyJ`; `postgres://user:pass@`.
  - Python: `SECRET_KEY\s*=\s*['"]`, `app.config\[['"](SECRET_KEY|.*PASSWORD.*)['"]\]\s*=\s*['"]`, `os.environ.get\([^)]*,\s*['"][^'"]{6,}['"]\)` (secret default that works in prod).
  - JS/TS: `(secret|key|password|token)\s*[:=]\s*['"\`]`, `jwt.sign\([^)]*['"][^'"]+['"]\)`, config objects with literal `dbPass`, `smtpPass`, `apiKey`.
- Why it matters: Anyone with repo access owns the system; secrets in git history cannot be revoked by deleting a line.
- Playbook: T-01

### AP-02 SQL injection via string building
- Severity: CRITICAL
- Description: SQL assembled by concatenation, f-strings, `%`/`.format`, or template literals with request-derived or variable data.
- Signals:
  - Python: `execute\(\s*f['"]`, `execute\([^)]*['"]\s*(\+|%)\s*`, `execute\([^)]*\.format\(`, `text\(f['"]`, `.raw\(`, `"SELECT.*"\s*\+`.
  - JS/TS: `(query|run|get|all|exec|prepare)\(\s*\`[^\`]*\$\{`, `(query|run|get|all|exec)\([^)]*['"]\s*\+\s*\w`, `sequelize.query\(\`.
  - Generic: `(?i)(select|insert|update|delete)\b[^;\n]*(\+|\$\{|%s|%d|\{\w*\})` inside an execute-like call without a params argument.
- Why it matters: Full read/write/delete of the database by any caller; login bypass.
- Playbook: T-02

### AP-03 God class / God module
- Severity: CRITICAL
- Description: One class or file mixes persistence (connection, schema, queries), business rules and HTTP routing/rendering. Typical: a single file over ~200 lines that creates the DB, defines tables, registers routes and implements checkout/pricing rules.
- Signals (read-only signal; confirm by reading): file/class that imports both the web framework and the DB driver AND contains SQL AND route registration; one class with 8+ methods spanning several domain entities; `wc -l` top files; a class named `*Manager`, `*Service`, `*Handler`, `App` that owns `db` plus `setupRoutes`/`register_routes`.
  - Python: module with `@app.route` plus `cursor.execute` plus rule code.
  - JS: class/module with `express()`/`router.` plus `db.run/db.all` plus rule code in the same callbacks.
- Why it matters: Cannot be tested or changed in isolation; every edit risks every domain.
- Playbook: T-03, T-15

### AP-04 Insecure password storage
- Severity: CRITICAL
- Description: Passwords stored or compared in plaintext, with MD5/SHA1/unsalted SHA256, base64, reversible encoding, or homemade character loops.
- Signals:
  - Python: `hashlib\.(md5|sha1|sha256)\(`, `base64\.b64(en|de)code`, `password\s*==\s*`, `\.password\s*=\s*\w+\.get\(`, `check_password\(.*==`.
  - JS/TS: `createHash\(['"](md5|sha1|sha256)['"]\)`, `Buffer\.from\([^)]*password`, `btoa\(`, `password\s*(===|==)\s*`, hand-written `for` loops mutating `charCodeAt`.
  - Generic: `INSERT INTO \w*users?\b[^;]*password` with raw value; seed data containing plaintext passwords such as `'123456'`, `'admin'`.
- Why it matters: A DB leak exposes every user's credentials (and reused passwords elsewhere).
- Playbook: T-04

### AP-05 Sensitive data exposure
- Severity: CRITICAL
- Description: Password/hash/secret/token fields returned in API responses; secrets, DB paths, env or config dumped by health/debug endpoints; card numbers, CVV or keys written to logs.
- Signals:
  - Generic: `(?i)(password|passwd|hash|secret|token|card[_-]?(number|num)|cvv|api[_-]?key)` near `return|jsonify|res\.(json|send)|to_dict|print|console\.log|logger|log\.`.
  - Python: `to_dict\(\)` / dict builders including `'password'`; `jsonify\(.*(secret|config|debug)`; `os.environ` or `app.config` returned in a route.
  - JS: `res.json\(user\)` of a raw DB row; `console.log\(.*(card|password|token)`; health endpoint returning `process.env` or config.
- Why it matters: Direct data breach; PCI/LGPD/GDPR violation.
- Playbook: T-05

### AP-06 Unauthenticated destructive/admin endpoints, arbitrary SQL/code execution
- Severity: CRITICAL
- Description: Endpoints that reset/clear the DB, delete everything, run caller-supplied SQL, `eval`/`exec` code, or expose admin functions without any authentication/authorization.
- Signals:
  - Generic route paths: `(?i)/(admin|reset|clear|wipe|truncate|query|sql|exec|eval|debug|backup|seed|drop)`.
  - Python: `eval\(`, `exec\(`, `subprocess\.(call|run|Popen)\(.*(request|shell=True)`, `execute\(\s*request\.`, `DROP TABLE|DELETE FROM \w+\s*['"]?\)?$` inside a route with no auth check.
  - JS: `eval\(`, `new Function\(`, `child_process`, `db\.(run|exec|all)\(\s*req\.(body|query|params)`.
- Why it matters: Any anonymous caller can destroy data or take over the host.
- Playbook: T-06

---

## HIGH

### AP-07 Business logic in routes/controllers (fat controller)
- Severity: HIGH
- Description: Route handlers/controllers compute prices, discounts, status transitions, validation rules, or call the DB directly, instead of delegating to models/services.
- Signals (confirm by reading): handlers longer than ~25 lines; handlers containing `for`/`if` chains over domain data; route files importing the DB driver or ORM session (`import sqlite3`, `db.session`, `require('sqlite3')`); SQL strings in route files (`grep -nE "(?i)select |insert into |update .* set " routes/`).
- Why it matters: Rules cannot be reused or unit-tested without HTTP; duplicated across routes.
- Playbook: T-03, T-15

### AP-08 Global mutable state
- Severity: HIGH
- Description: Module-level DB connections/singletons, global caches, counters or lists mutated by handlers, shared across requests/threads.
- Signals:
  - Python: `^\w+\s*=\s*(sqlite3\.connect|\{\}|\[\]|0)` at module scope; `global \w+`; `check_same_thread=False`; `_cache`, `_counter`, `_db` module vars.
  - JS: top-level `let \w+\s*=\s*(\[\]|\{\}|0|null)` mutated in functions; `new sqlite3.Database(` at module scope exported as singleton; `global\.\w+`.
- Why it matters: Race conditions, test cross-contamination, impossible to swap DB per environment.
- Playbook: T-10

### AP-09 Tight coupling without dependency injection
- Severity: HIGH
- Description: Classes/functions instantiate or import their collaborators directly (DB, mailer, payment gateway, other domain modules) so nothing can be substituted; circular imports between layers.
- Signals: `new \w+Service\(` / `\w+Service\(\)` inside handlers or constructors; direct `import` of the DB module in every layer; `from \.\. import` upward imports; constructors that open connections; a model importing the web framework (`from flask import` in `models/`).
- Why it matters: Untestable units, hidden dependencies, fragile change propagation.
- Playbook: T-10, T-03

### AP-10 Non-atomic multi-step writes / callback pyramid
- Severity: HIGH
- Description: Several dependent writes (create order, then items, then stock, then payment) without a transaction; partial failure leaves inconsistent data. In callback-style code, nested callbacks 3+ levels deep hide error paths.
- Signals:
  - Python: multiple `execute(` with INSERT/UPDATE/DELETE followed by a single `commit()` after non-guarded steps, or `commit()` per statement in a sequence; ORM: several `db.session.add/commit` pairs in one handler; no `rollback`.
  - JS: nested `\)\s*=>\s*\{[^}]*(db|conn)\.(run|get|all)\(` three deep; `function\s*\(err` nested; writes without `BEGIN`/`COMMIT`; errors ignored (`if (err) {}` missing or just `console.log`).
- Why it matters: Orphan rows, double charges, lost updates, silent swallowed errors.
- Playbook: T-09

### AP-11 Insecure runtime configuration
- Severity: HIGH
- Description: Debug mode enabled in code, binding to all interfaces by default, permissive CORS (`*`), hardcoded host/port, verbose errors on in production.
- Signals:
  - Python: `debug\s*=\s*True`, `app\.run\([^)]*host\s*=\s*['"]0\.0\.0\.0`, `CORS\(app\)` without origins, `DEBUG\s*=\s*True`.
  - Config defaults: `CORS_ORIGINS` (or similar) defaulting to `*`, `HOST` defaulting to `0.0.0.0`, debug defaulting to true.
  - JS: `app\.use\(cors\(\)\)` without options, `Access-Control-Allow-Origin['"],\s*['"]\*`, `listen\(\s*\d{2,5}\s*[,)]` with literal port and no env, `NODE_ENV` ignored.
- Why it matters: Debug console gives remote code execution; open CORS enables cross-site abuse.
- Playbook: T-01, T-15

### AP-12 Fake/forgeable auth tokens and missing authorization
- Severity: HIGH
- Description: "Tokens" that are predictable strings (`'token-' + id`, base64 of user id), unsigned, never verified; protected resources reachable without checking identity/ownership; role checks missing.
- Signals:
  - Generic: `(?i)token\s*[:=]\s*['"]?\w*['"]?\s*\+`, `'fake'|'dummy'|'mock'.*token`, routes handling user data with no auth decorator/middleware/dependency; `user_id` taken from request body instead of the session.
  - Python: `return jsonify\(\{[^}]*token`, `@login_required` absent where `current_user` assumed; `jwt.decode\([^)]*verify\s*=\s*False`.
  - JS: `Buffer\.from\([^)]*\)\.toString\(['"]base64['"]\)` used as token; `jwt.decode(` instead of `verify`; routers without `authenticate` middleware.
- Why it matters: Anyone can impersonate any user or reach any record.
- Playbook: T-06, T-04

---

## MEDIUM

### AP-13 N+1 queries
- Severity: MEDIUM
- Description: A query executed per row of a previous query result, or lazy relationship access inside a loop.
- Signals:
  - Python: `for \w+ in .*:` body containing `execute(`/`.query.`/`.get(`; ORM: `for t in tasks: t.owner.name` / `t.category.name` (lazy loads) without `joinedload`/`selectinload`; `len(x.items)` in loops.
  - JS: `for\s*\(.*\)\s*\{[^}]*(db|conn)\.(get|all|run)\(`, `.forEach\(` or `.map\(` with `await db.` inside, `Promise.all(rows.map(... query`.
- Why it matters: 1 + N round-trips; latency grows with data.
- Playbook: T-08

### AP-14 Duplicated logic
- Severity: MEDIUM
- Description: Copy-pasted validation blocks, serialization (dict builders), pricing/status rules or query fragments in several places.
- Signals (read-only signal; also `grep -c` identical lines across files): identical multi-line `if not data.get(...)` blocks across handlers; the same dict literal with 5+ keys built in several functions; same constant list (e.g. valid statuses) repeated; same SQL fragment in 2+ places.
- Why it matters: Fixes land in one copy and not the others; behavior drifts.
- Playbook: T-11

### AP-15 Missing input validation
- Severity: MEDIUM
- Description: Request data used without checking presence, type, range, length or format at the trust boundary.
- Signals:
  - Python: `request\.(json|get_json\(\))\[`, `data\['\w+'\]` without prior checks, `int\(request\.args\.get` without try; no max length/range/email check.
  - JS: `req\.body\.\w+` passed straight to DB/logic, `parseInt\(req\.(query|params)` with no `isNaN` check, no schema library or manual checks.
  - Generic: numeric fields (price, quantity, amount) accepted negative or non-numeric; enum fields (status, role) accepted unvalidated.
- Why it matters: Corrupt data, 500 errors on bad input, injection vectors.
- Playbook: T-11

### AP-16 Broad exception handling / no centralized error handler / leaked internals
- Severity: MEDIUM
- Description: Bare/broad catches that swallow errors, per-route try/except repeating the same code, responses that include `str(e)`/stack traces, absence of one global error handler, inconsistent error shapes.
- Signals:
  - Python: `except:`, `except Exception( as \w+)?:` followed by `return jsonify\(.*str\(`, `pass` in except; no `@app.errorhandler`/`register_error_handler`.
  - JS: `catch\s*\(\w*\)\s*\{\s*\}`, `res\.status\(500\)\.(json|send)\(.*(err|error)\.(message|stack)`, no 4-argument middleware `(err, req, res, next)`, unhandled promise rejections (async handlers without wrapper).
- Why it matters: Information leak, silent failures, inconsistent API behavior.
- Playbook: T-07

### AP-17 Deprecated APIs
- Severity: MEDIUM
- Description: Use of APIs the framework/runtime/library has deprecated or removed. Report ONLY real occurrences found by reading the code. Confirm the deprecation applies to the version declared in the manifest (check the dependency's changelog/docs if unsure; if unverifiable say so in the finding). Also trust runtime `DeprecationWarning`s seen in logs.
- Signals: grep the "deprecated" column of the table below; `grep -rnE "DeprecationWarning|deprecated"` in code and available logs.
- Why it matters: Breaks on upgrade; deprecated security APIs may be unsafe.
- Playbook: T-12

| Deprecated | Modern replacement | Notes |
|---|---|---|
| `datetime.utcnow()`, `datetime.utcfromtimestamp(x)` (Python 3.12+) | `datetime.now(timezone.utc)`, `datetime.fromtimestamp(x, timezone.utc)` | also `default=datetime.utcnow` in model columns |
| SQLAlchemy `Model.query.get(id)` / `Query.get()` (1.4+ legacy, 2.0 deprecated) | `db.session.get(Model, id)` | |
| `from sqlalchemy.ext.declarative import declarative_base` | `from sqlalchemy.orm import declarative_base` (2.0: `DeclarativeBase`) | |
| Flask `@app.before_first_request` (removed in Flask 2.3) | run init in app factory / `with app.app_context()` at startup | |
| `flask.json.JSONEncoder` (removed in Flask 2.3) | `app.json` provider (`flask.json.provider.DefaultJSONProvider`) | |
| `pkg_resources` (setuptools) | `importlib.metadata` / `importlib.resources` | |
| `new Buffer(x)`, `Buffer(x)` (Node) | `Buffer.from(x)`, `Buffer.alloc(n)` | |
| `url.parse()` (Node) | `new URL(str, base)` | |
| `fs.exists()` | `fs.existsSync()` / `fs.promises.access()` | |
| Express `req.param(name)` | `req.params`, `req.body`, `req.query` | |
| Express `res.send(status)` / `res.json(status, body)` / `res.send(body, status)` | `res.sendStatus(n)` / `res.status(n).json(body)` | |
| Express `app.del()` | `app.delete()` | |
| `bodyParser()` bundled middleware | `express.json()` / `express.urlencoded({extended:true})` | |
| `crypto.createCipher` / `createDecipher` | `crypto.createCipheriv` / `createDecipheriv` | |
| Mongoose `useNewUrlParser`, `useUnifiedTopology`, `useFindAndModify`, `useCreateIndex`; `Model.remove()` | options removed (Mongoose 6+); `deleteOne()/deleteMany()` | |
| Sequelize string operator aliases (`$gt`), `Model.findById()` | `Op.gt` symbols; `findByPk()` | |

### AP-18 Orphaned data / missing referential integrity on delete
- Severity: MEDIUM
- Description: Deleting a parent row leaves children (items, comments, assignments) dangling; no FK constraints or cascade; deletes done by hand in some places and not in others.
- Signals: `DELETE FROM \w+ WHERE id` with no companion deletes for tables having `<entity>_id` columns; ORM relationships without `cascade=`/`ondelete`; `FOREIGN KEY` absent in `CREATE TABLE`; `PRAGMA foreign_keys` never enabled (SQLite).
- Why it matters: Dangling records break joins and reports; leaks data.
- Playbook: T-16

### AP-19 Misplaced responsibility
- Severity: MEDIUM
- Description: Endpoints or logic of domain X living in the module of domain Y (e.g. user statistics in the task routes, report generation in the auth module); utility modules with business rules; models doing HTTP.
- Signals (read-only signal): route/function names whose entity differs from the file's entity; `utils/` or `helpers/` files that query the DB or hold domain rules; one route file registering several unrelated URL prefixes.
- Why it matters: Hard to find code; layers and domains blur.
- Playbook: T-03

### AP-20 Missing pagination on list endpoints
- Severity: MEDIUM (LOW if the dataset is clearly bounded)
- Description: List endpoints return the full table with no limit/offset/page parameters.
- Signals: `SELECT \* FROM \w+"?\)?$` without `LIMIT`; `.all()` / `findAll()` / `find({})` returned directly; list routes reading no `page`/`limit` param.
- Why it matters: Memory and latency blow up with data growth.
- Playbook: T-08

---

## LOW

### AP-21 print/console.log instead of a logger
- Severity: LOW
- Signals: Python `^\s*print\(`; JS `console\.(log|error|warn|info)\(`. Ignore CLI scripts whose purpose is output.
- Why it matters: No levels, no structure, no routing; may leak data (see AP-05).
- Playbook: T-13

### AP-22 Magic numbers and strings
- Severity: LOW
- Signals: bare numeric literals in conditions/calculations (`> 500`, `* 0.1`, `<= 3`, `86400`), repeated status strings (`'pending'`, `'active'`), repeated role names; `grep -nE "[<>=*/]\s*[0-9]{2,}\.?[0-9]*\b"` then read.
- Why it matters: Meaning is hidden; changing a rule requires hunting every copy.
- Playbook: T-14

### AP-23 Poor naming
- Severity: LOW
- Signals: single-letter or cryptic variables/fields (`d`, `x`, `u`, `val`, `cnt`, `tmp`), shadowing builtins/keywords (`id`, `type`, `list`, `input`, `filter`), inconsistent casing within one codebase. Confirm by reading context; do not flag loop indices or well-known math names.
- Why it matters: Readability and bug risk (shadowing).
- Playbook: T-14

### AP-24 Unused imports and dead code
- Severity: LOW
- Signals: Python imports never referenced (`import x` with a single occurrence of `x` in the file), unreachable code after `return`, functions never called (`grep -rn "def name"` vs usages), commented-out blocks; JS `require`/`import` bindings unused, unused function params/variables, commented-out code.
- Why it matters: Noise, false dependencies, confusion.
- Playbook: T-14

### AP-25 Verbose boolean returns and deep nesting
- Severity: LOW
- Signals: `if cond:\s*return True\s*else:\s*return False`, `return cond ? true : false`, `== True`, `== true`; 4+ levels of nested `if`/loops (read-only signal; look at indentation).
- Why it matters: Harder to read; early returns/guard clauses are clearer.
- Playbook: T-14

---

## Scan checklist (Phase 2)

1. For each AP-xx, run its signals on all source files; note candidates.
2. Read each candidate's lines (and enough context) to confirm; drop false positives.
3. Read every source file once for the read-only-signal entries (AP-03, AP-07, AP-09, AP-14, AP-19, AP-23).
4. Run the deprecated-API table against the manifest versions (AP-17).
5. Group identical occurrences in one file into one finding; separate findings per distinct problem or per file when the fix differs.
