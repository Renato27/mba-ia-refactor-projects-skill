# MVC guidelines for backend APIs (Phase 3 planning)

## Layers

**Model**: entities, persistence and data access (repository classes, ORM models, query functions), and domain rules that belong to the data (computed flags such as `is_overdue`, state-transition checks, totals). No HTTP objects (no request/response, no status codes). SQL lives only here.

**View**: the HTTP interface. Route/blueprint/router definitions that map METHOD + path to controller functions; request parsing (JSON body, query, path params); response rendering/serialization (JSON presenters, status codes). No SQL, no business rules. If the project already has a `routes/` folder, that IS the view layer: keep the name. Otherwise create `views/` (Python) or `routes/` (Node).

**Controller**: orchestrates each use case. Validates input (via validators), calls models/services, applies business rules, and returns plain data or raises typed application errors (`NotFoundError`, `ValidationError`, `ConflictError`, `UnauthorizedError`, `ForbiddenError`). No raw SQL. Avoid framework response objects: the view turns data and errors into HTTP.

**Supporting modules**
- `config/`: settings read from environment variables, one source of truth (secret key, DB path/URL, port, debug flag, admin token, CORS origins). Imported by the composition root and injected; other layers receive values, they do not read `os.environ`/`process.env`.
- `middlewares/`: centralized error handler, auth guard (token/admin check), request logging.
- `services/`: external integrations (email, payment gateway, notifications). No business rules of the domain itself.
- `validators/` (or `schemas/`): input validation functions/schemas per resource.
- `utils/`: pure helpers only (formatting, date helpers). No DB, no HTTP, no business rules.
- `database/` (or `db`): connection/session creation and schema/seed setup, created in the composition root and injected.

**Composition root / entry point**: an app factory (`create_app()` in Python, `createApp()` in Node) that wires config, database, controllers, routes and error handlers. The original entry file stays as a thin launcher so existing run commands (`python app.py`, `npm start`) keep working.

## Dependency rule

```
views/routes → controllers → models → database
                    ↘ services
config → composition root only (values injected downward)
middlewares → may use controllers' error types; never import views
```

Nothing imports upward (a model never imports a controller or a view; a controller never imports a view). Errors types live in a neutral module (e.g. `errors.py` / `errors.js`) importable by every layer. Only the composition root imports everything.

## Target trees

### Python / Flask (root-level packages)

```
app.py                  # thin launcher: app = create_app(); run if __main__ (keeps `python app.py`)
config/
  __init__.py
  settings.py           # env-based Settings
database/
  __init__.py
  connection.py         # get_db()/init_db(), seed
models/
  __init__.py
  product_model.py      # or product.py; data access + data rules
  order_model.py
controllers/
  __init__.py
  product_controller.py # use cases; raises AppError subclasses
  order_controller.py
views/                  # or routes/ if the project already has it
  __init__.py
  product_views.py      # Blueprint: METHOD+path → controller
  order_views.py
middlewares/
  error_handler.py      # AppError hierarchy handlers + generic 500
  auth.py               # require_admin_token
services/               # external integrations only
validators/
  product_validator.py
utils/                  # pure helpers
errors.py               # AppError, NotFoundError, ValidationError…
```

### Node / Express

```
src/
  app.js                # createApp(config): wires db, routes, error middleware
  server.js             # (optional) listen; or keep the original entry file as launcher
  config/index.js       # env-based config
  database/index.js     # connect + promisified helpers + schema/seed
  models/
    product.model.js
    order.model.js
  controllers/
    product.controller.js
    order.controller.js
  routes/
    index.js            # mounts routers
    product.routes.js
  middlewares/
    errorHandler.js     # (err, req, res, next) + asyncHandler
    auth.js             # requireAdminToken
  services/             # payment gateway, email…
  validators/
  utils/
  errors.js
```

The root entry (`package.json` `main`/`scripts.start`) stays valid: either keep it at the same path as a launcher that requires `src/app.js` and calls `.listen(config.port)`, or point `scripts.start` to the new path ONLY if the original run command (`npm start`) still works unchanged.

### Other stacks (mapping)

| Concept | Django | FastAPI | Spring Boot | Rails | Laravel | Go (net/http, Gin) |
|---|---|---|---|---|---|---|
| Model | `models.py` + managers | SQLAlchemy models + `repositories/` | `@Entity` + `@Repository` | `app/models` | `app/Models` (Eloquent) | `internal/models` + `repository/` |
| View (HTTP) | `urls.py` + thin views/DRF viewsets | `routers/` (APIRouter) | `@RestController` (thin) | `config/routes.rb` + thin controllers | `routes/api.php` | `internal/handlers` / router setup |
| Controller (use cases) | `services.py` / `use_cases/` | `services/` | `@Service` | service objects / thin controllers | `app/Services` / Controllers | `internal/service` |
| Config | `settings.py` from env | `pydantic-settings` | `application.yml` + `@ConfigurationProperties` | `config/*.yml`, credentials | `config/*.php` + `.env` | `internal/config` |
| Error handling | exception middleware / DRF handler | `exception_handler` | `@ControllerAdvice` | `rescue_from` | `Handler.php` | error middleware |
| Composition root | `settings` + `wsgi.py` | `create_app()` / lifespan | `@SpringBootApplication` | `application.rb` | service providers | `main.go` |

When the stack has its own idiomatic MVC (Django, Rails, Laravel, Spring), use its native structure; do not impose the Flask/Express layout.

## Naming conventions

| Stack | Pattern |
|---|---|
| Python | `<domain>_controller.py`, `<domain>_model.py` (or `<domain>.py` if the project already uses it), `<domain>_views.py` / `<domain>_routes.py`, `<domain>_validator.py`; `snake_case` functions, `PascalCase` classes |
| Node/JS/TS | `<domain>.controller.js`, `<domain>.model.js`, `<domain>.routes.js`, `<domain>.validator.js`; `camelCase` functions, `PascalCase` classes |
| Java/Kotlin | `<Domain>Controller`, `<Domain>Service`, `<Domain>Repository` |
| Go | `<domain>_handler.go`, `<domain>_service.go`, `<domain>_repo.go` |
| Ruby/PHP | framework convention (`<domain>s_controller.rb`, `<Domain>Controller.php`) |

Pick the domain nouns from the entities of the project (Phase 1), singular for files.

## Adapting to the current organization

- **Flat monolith / single file / God class**: apply the full layout. Split by domain entity, not by technical accident.
- **Already layered (partial)**: KEEP the good layers and their names (`models/`, `routes/`, `services/`, `utils/`). ADD what is missing, typically `controllers/`, `config/`, `middlewares/` (error handler), validators. THIN the routes down to parse, call controller, render. REALIGN: move endpoints/logic that sit in the wrong domain module into their own domain's routes/controller; move DB access out of routes and utils into models; make `utils/` pure.
- **Duplicated logic**: extract validation to validators/schemas, serialization to model methods (`to_dict`, presenters), repeated rules to model methods or controller helpers; one definition, many callers.
- **Dead code**: delete unused imports, functions, commented-out blocks, and any old file that is fully replaced.
- **Preserve public surface**: routes, payloads and run commands per the behavior contract. Internal module names may change; external behavior may not (except documented security fixes).
- Do not create empty layers for show: add a `services/` folder only if there is an external integration to put in it.

## Checklist (matches the challenge)

- [ ] Configuration extracted to a config module, env-driven, no hardcoded secrets
- [ ] Models hold entities and all data access (SQL only here)
- [ ] Views/routes only map METHOD+path to controllers and render responses
- [ ] Controllers hold use-case orchestration and business rules, raise typed errors
- [ ] Centralized error handling (one handler, consistent JSON error shape, no leaked internals)
- [ ] Clear entry point / composition root (app factory), original run command still works
- [ ] DB connection created at the composition root and injected, no module-level singletons
- [ ] No imports pointing upward; no HTTP objects in models; no SQL in controllers/views
- [ ] Old replaced files deleted, no dead code
