# Project analysis heuristics (Phase 1, read-only)

Goal: fill the Phase 1 block from evidence in the files. Use only read-only commands (`ls`, `find`, `grep`, `cat`, `wc`). Never run the app or install anything.

Always exclude vendored/generated directories: `node_modules`, `.venv`, `venv`, `env`, `dist`, `build`, `target`, `vendor`, `__pycache__`, `.git`, `.claude`, `.idea`, `coverage`, `.pytest_cache`.

## 1. Language

| Manifest / signal | Language |
|---|---|
| `requirements.txt`, `pyproject.toml`, `Pipfile`, `setup.py`, `*.py` | Python (version: `python_requires`, `.python-version`, `runtime.txt`, Dockerfile `FROM`) |
| `package.json`, `*.js`, `*.mjs`, `*.cjs` | Node.js / JavaScript (`engines.node`, `.nvmrc`) |
| `tsconfig.json`, `*.ts` | TypeScript |
| `go.mod` | Go (`go 1.x` line) |
| `pom.xml`, `build.gradle(.kts)`, `*.java`, `*.kt` | Java / Kotlin (`<java.version>`, `sourceCompatibility`) |
| `Gemfile`, `*.rb` | Ruby |
| `composer.json`, `*.php` | PHP |
| `*.csproj`, `*.sln`, `*.cs` | C# / .NET (`TargetFramework`) |
| `Cargo.toml`, `*.rs` | Rust |

If several manifests exist, the one next to the entry point wins; mention the rest in Dependencies. Version: report what is declared; if nothing is declared write `version not declared`.

## 2. Framework

Confirm by BOTH a declared dependency AND an import/usage signal.

| Framework | Dependency | Import / usage signal |
|---|---|---|
| Flask | `flask` | `from flask import`, `Flask(__name__)`, `@app.route`, `Blueprint` |
| FastAPI | `fastapi` | `FastAPI()`, `APIRouter`, `@app.get` |
| Django | `django` | `manage.py`, `urls.py`, `settings.py`, `urlpatterns` |
| Express | `express` | `require('express')`, `express()`, `app.get`, `express.Router` |
| Fastify | `fastify` | `fastify()`, `fastify.get` |
| NestJS | `@nestjs/core` | `@Controller`, `@Module` |
| Koa | `koa` | `new Koa()`, `koa-router` |
| Spring | `spring-boot-starter-web` | `@RestController`, `@RequestMapping`, `@SpringBootApplication` |
| Rails | `rails` | `config/routes.rb`, `ApplicationController` |
| Laravel | `laravel/framework` | `routes/web.php`, `routes/api.php`, `artisan` |
| Gin / Echo / Fiber | `gin-gonic/gin`, `labstack/echo`, `gofiber/fiber` in go.mod | `gin.Default()`, `e := echo.New()` |
| ASP.NET | `Microsoft.AspNetCore` | `[ApiController]`, `MapGet`, `Program.cs` |

Version: from the manifest line (`Flask==3.0.0`, `"express": "^4.18.2"`). Pinned vs range: report as written.

## 3. Database / ORM

| Signal | Technology |
|---|---|
| `import sqlite3` / `require('sqlite3')` / `better-sqlite3` | SQLite (raw driver) |
| `flask_sqlalchemy`, `sqlalchemy`, `db.Model` | SQLAlchemy ORM |
| `psycopg2`, `psycopg`, `asyncpg`, `pg` | PostgreSQL driver |
| `mysql2`, `mysqlclient`, `PyMySQL` | MySQL driver |
| `pymongo`, `mongoose`, `mongodb` | MongoDB |
| `sequelize`, `prisma`, `typeorm`, `knex`, `drizzle` | JS ORM / query builder |
| `django.db.models`, `ActiveRecord`, `Hibernate/JPA`, `Eloquent`, `GORM` | framework ORMs |

Listing tables/collections (read-only, never open the DB file):

```bash
grep -rniE "CREATE TABLE( IF NOT EXISTS)?" --include=* . --exclude-dir={node_modules,.venv,venv,.git,.claude} | head -50
grep -rnE "__tablename__|db\.Model\)|class .*\(.*Model\)|mongoose\.model|sequelize\.define|@Entity|@Table|model [A-Z]" . --exclude-dir={node_modules,.venv,venv,.git,.claude}
ls migrations/ db/ prisma/ 2>/dev/null; find . -name "*.sql" -not -path "*/node_modules/*" -not -path "./.git/*"
```

For ORM models without `__tablename__`, the table name is the lowercased/pluralized class name by framework convention: say so ("inferred"). Record main columns of the central entities when cheap. Note DB file path/URL and whether the schema is created on boot (look for `CREATE TABLE`, `create_all()`, `sync()`, seed inserts near startup).

## 4. Entry point and run command

Look for, in this order: `package.json` `scripts.start` / `main`; `Procfile`; Dockerfile `CMD`/`ENTRYPOINT`; README run instructions; then code signals:

```bash
grep -rnE "if __name__ *== *['\"]__main__['\"]|app\.run\(|app\.listen\(|\.listen\(|uvicorn\.run|createServer|ListenAndServe|SpringApplication\.run" . --exclude-dir={node_modules,.venv,venv,.git,.claude}
ls manage.py main.py app.py server.js index.js src/main.* 2>/dev/null
```

Report file + the exact command (e.g. `python app.py`, `npm start`, `flask --app app run`). Also note the default host/port and any seed script that is a separate command.

## 5. Endpoint inventory

Extract METHOD + full path (prefix + route) for every route. Grep first, then read the files to resolve prefixes and multi-method routes.

| Framework | Grep pattern | Notes |
|---|---|---|
| Flask | `grep -rnE "@\w+\.route\(|add_url_rule|@\w+\.(get\|post\|put\|patch\|delete)\(" ` | `methods=[...]` defaults to GET; blueprint prefix from `Blueprint(..., url_prefix=)` and `register_blueprint(..., url_prefix=)` |
| FastAPI | `@\w+\.(get\|post\|put\|patch\|delete)\(` | `APIRouter(prefix=)`, `include_router(prefix=)` |
| Django | `path\(\|re_path\(\|router.register` | follow `include()` |
| Express/Koa/Fastify | `\.(get\|post\|put\|patch\|delete\|all\|use)\(['"\`/]` | `app.use('/prefix', router)` composes prefixes; `router.route('/x').get().post()` |
| NestJS | `@(Get\|Post\|Put\|Patch\|Delete)\(` | prefix from `@Controller('x')` |
| Spring | `@(Get\|Post\|Put\|Delete\|Request)Mapping` | class-level + method-level paths |
| Rails | `config/routes.rb` (`resources`, `get`, `namespace`) | `resources` expands to 7 routes |
| Laravel | `Route::(get\|post\|put\|delete\|resource)` | `Route::resource` expands |
| Go | `\.(GET\|POST\|PUT\|DELETE)\(\|HandleFunc\(` | groups: `r.Group("/x")` |

List each as `METHOD /full/path` (compact, comma-separated or one line per route if more than ~15). Include non-API routes (health, index, static) too. Count them for `Endpoints: N`.

## 6. Domain inference

Infer the business domain from table names, entity/class names, route segments and field names (e.g. `products`, `orders`, `order_items`, `users` suggests e-commerce; `tasks`, `projects`, `assignees` suggests task management). Write one phrase plus the main entities: `E-commerce (Product, Order, User)`.

## 7. Architecture classification

| Class | Signals |
|---|---|
| Monolithic single-file | One source file holds routes, SQL/DB access and logic |
| Flat multi-file without layers | Several files at the root, each mixing routes + SQL + rules; no folders by responsibility |
| God class | One class/module (often 150+ lines) owns DB init, queries, business rules AND route registration; other files are tiny |
| Partially layered | Folders such as `models/`, `routes/`, `services/`, `utils/` exist, but layers leak: routes hold business rules or SQL, no controllers, config hardcoded, duplicated logic, misplaced endpoints |
| Layered MVC | Clear model / view(routes) / controller separation, config module, centralized error handling, no cross-layer leaks |

Test for leaks while classifying: do route files import the DB driver or contain SQL? do model files import the HTTP framework? is there a single place where config is read?

## 8. Counting files and LOC (pipe only, write nothing)

```bash
# Source file list (adjust -name patterns to the detected language)
src() { find . -type f \( -name '*.py' -o -name '*.js' -o -name '*.mjs' -o -name '*.ts' -o -name '*.java' -o -name '*.kt' -o -name '*.go' -o -name '*.rb' -o -name '*.php' -o -name '*.cs' -o -name '*.rs' \) \
  -not -path '*/node_modules/*' -not -path '*/.venv/*' -not -path '*/venv/*' -not -path '*/env/*' \
  -not -path '*/dist/*' -not -path '*/build/*' -not -path '*/target/*' -not -path '*/vendor/*' \
  -not -path '*/__pycache__/*' -not -path '*/.git/*' -not -path '*/.claude/*'; }
src | wc -l                                  # number of files
src | xargs wc -l | tail -1                  # total LOC
src | xargs wc -l | sort -rn | head -10      # largest files (God module candidates)
```

Count only source code (not lockfiles, SQL dumps or JSON data). Report as `<N> files analyzed (~<LOC> lines)`. Phases 1 and 2 must not create temp files in the project; pipes as above are enough.
