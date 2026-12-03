# Validation procedure (Phase 3)

Stack-agnostic. Run it twice: once on the ORIGINAL code (baseline, before any edit) and once on the refactored code. Keep all scratch files in a temp dir OUTSIDE the project:

```bash
TMP=$(mktemp -d)            # e.g. /tmp/refactor-validate.XXXXXX ; use the session scratchpad if the system prompt names one
```

Never claim a check passed without having run it. Report the ✓/✗ lines from actual results.

## 1. Environment (isolated, never global)

- Python: use an existing `.venv`/`venv` if present. Otherwise: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt` (or `pyproject.toml` equivalent). If `.venv` is not git-ignored, create it in `$TMP/venv` and use that instead, so no untracked noise is left in the project.
- Node: `npm install` (creates `node_modules`; check `.gitignore` covers it) or `npm ci` when a lockfile exists.
- Never `pip install` / `npm install -g` globally. Never add dependencies to manifests. If the app cannot run without a missing dependency, report it instead of adding it.

## 2. Free port selection

Never assume 5000/3000/8080 are free: a different server may already answer there and make validation lie.

```bash
PORT=$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1]); s.close()')
# double-check (either one):
ss -ltn "sport = :$PORT" | tail -n +2 | wc -l      # expect 0
lsof -i :"$PORT" -sTCP:LISTEN 2>/dev/null | wc -l  # expect 0
```

Start the app in the background with the port override, capture its PID, log to a temp file:

```bash
cd "<project root>"
PORT=$PORT <original run command> > "$TMP/app.log" 2>&1 &     # e.g. `PORT=$PORT python app.py` / `PORT=$PORT npm start`
APP_PID=$!
```

- If the ORIGINAL code hardcodes the port and ignores `PORT` (baseline only), use the framework's own flag without editing code, e.g. `flask --app app run --port $PORT`, `uvicorn app:app --port $PORT`, `PORT=$PORT node ...`; if no flag exists, pick the hardcoded port ONLY after confirming it is free via the checks above, and abort if it is taken (do not edit the original to change it).
- Dev servers with reloaders may fork: record the PID of the process you started; to find children use `pgrep -P $APP_PID` and kill those PIDs explicitly.

## 3. Readiness (prove it is OUR app)

Wait (poll up to ~20 s) until ALL hold:
1. `kill -0 $APP_PID` succeeds (process alive);
2. `$TMP/app.log` contains the app's own startup line (e.g. "Running on", "listening", "started"). Take the exact text from the code's own `print`/`console.log`/logger call at boot (it may be in another language) and put it in the `grep` below;
3. a request to a known route (from the Phase 1 inventory) returns that app's expected response (status and body shape known from the code).

```bash
for i in $(seq 1 40); do
  kill -0 $APP_PID 2>/dev/null || { echo "app died"; tail -20 "$TMP/app.log"; break; }
  code=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:$PORT/<known-route>")
  [ "$code" != "000" ] && grep -qiE "running on|listening|started" "$TMP/app.log" && break
  sleep 0.5
done
```

If the PID is dead, the log shows an error, or the response does not look like this app, you are talking to another program or the app failed: stop it (`kill $APP_PID`), pick another port, retry. A boot failure is a ✗ for "Application boots without errors": show the log tail.

Also scan `$TMP/app.log` for `Traceback`, `Error:`, `DeprecationWarning`, `UnhandledPromiseRejection` after boot and after the smoke run.

## 4. Baseline (original code, before edits)

1. If the original needs a documented seed/init step, run it as documented (it may create the DB file; note which files appear: `git status --porcelain --ignored` before/after).
2. Build the endpoint list from the Phase 1 inventory (every METHOD + path).
3. Write a smoke script to `$TMP/smoke.sh` (NOT in the project): one `curl` per endpoint, plus important error cases (404 unknown id, 400 invalid/empty payload, wrong credentials, missing auth for protected/admin routes). Use realistic payloads built from field names seen in the code. Order: reads, then creates, then updates, then deletes, destructive/admin endpoints LAST (so they do not wipe data needed earlier).
4. Each call records one line `STATUS METHOD PATH` and the response body, with the base URL from `$PORT`:

```bash
call() {  # call METHOD PATH [JSON]
  local m=$1 p=$2 d=$3
  if [ -n "$d" ]; then out=$(curl -s -w '\n%{http_code}' -X "$m" -H 'Content-Type: application/json' -d "$d" "http://127.0.0.1:$PORT$p")
  else out=$(curl -s -w '\n%{http_code}' -X "$m" "http://127.0.0.1:$PORT$p"); fi
  echo "$(echo "$out" | tail -1) $m $p" >> "$OUT/status.txt"
  echo "### $m $p" >> "$OUT/bodies.txt"; echo "$out" | sed '$d' >> "$OUT/bodies.txt"
}
OUT="$TMP/baseline"; mkdir -p "$OUT"; : > "$OUT/status.txt"; : > "$OUT/bodies.txt"
call GET /products
call POST /products '{"name":"Widget","price":9.9,"stock":3}'
```

5. Capture ids returned by creates for later calls (parse with `jq` if available, else `python3 -c`), or use ids known from seed data.
6. Stop the app: `kill $APP_PID; wait $APP_PID 2>/dev/null`. Remove any DB file created that is not tracked/ignored so the refactored run starts from the same state (restore with `git checkout -- <file>` ONLY for tracked files that changed; never touch unrelated files).

## 5. After the refactor

1. Start the refactored app with the DOCUMENTED original run command and `PORT=$PORT` (new free port); repeat readiness (step 3).
2. Run the SAME smoke script into `$TMP/after/` (same data state: fresh DB/seed as in the baseline).
3. Diff, normalizing volatile values (timestamps, generated ids, tokens, uuid):

```bash
norm() { sed -E 's/[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9:.]+(Z|[+-][0-9:]+)?/<TS>/g; s/"(created_at|updated_at|date)": *[^,}]+/"\1":<TS>/g' "$1"; }
diff <(norm "$TMP/baseline/status.txt") <(norm "$TMP/after/status.txt")
diff <(norm "$TMP/baseline/bodies.txt") <(norm "$TMP/after/bodies.txt")
```

4. Every difference is either FIXED (the refactor deviated unintentionally) or LISTED under "Intentional Behavior Changes" with its justification (security fix). Status diffs on protected/admin routes after adding a token, removed fields (hashes), removed arbitrary-SQL endpoints are the expected ones. Re-test protected endpoints WITH the token (set `ADMIN_TOKEN` in the env of the validation run) to prove they still work.
5. Count `N/N` of endpoints whose status matches baseline (excluding intentional changes, which you list explicitly).
6. When routes became protected (T-06), run the smoke script TWICE. First authenticated with the admin token (`X-Admin-Token`), where every status and body must match the baseline except removed sensitive fields. Then anonymous, where protected routes must return 401/403 and public routes must still match. Also test a normal user's Bearer token: own resources are allowed, other users' resources are 403.
7. Write a concurrency check for any transaction on a shared connection (T-09 step 6). For example, fire 20 overlapping writes in the background with `&` + `wait` and assert the resulting counts/totals are consistent.

## 6. Re-scan with the catalog

Re-run every Phase 2 grep signal of [anti-patterns-catalog.md](anti-patterns-catalog.md) over the new code (excluding vendored dirs) and re-read hits. Each remaining hit is resolved or explicitly justified in the Phase 3 block ("leftovers"). Also check structural rules from the MVC guidelines: no SQL outside models/database, no HTTP framework imports in models, no upward imports, no module-level DB singletons, no orphaned old files (`git status` shows what the human will see).

Then walk the Phase 2 report finding by finding and confirm that every action in each Recommendation is present in the code (grep/read the code, not memory). A missing action is a leftover, not a ✓.

## 7. Cleanup

```bash
kill $APP_PID 2>/dev/null; wait $APP_PID 2>/dev/null     # also kill recorded child PIDs by number
ss -ltn "sport = :$PORT" | tail -n +2 | wc -l              # expect 0: nothing left listening
```

- Never `pkill -f` / `killall`.
- Remove DB/temp files created by validation if they are not tracked and not ignored (check `.gitignore` and `git status --porcelain`). Leave dependency dirs that are git-ignored.
- `rm -rf "$TMP"` at the very end (after you no longer need baseline/after outputs).
- Leave no background processes.

## 8. Reporting

Fill the ✓/✗ lines of the Phase 3 block only from results you obtained:
- Boots: log clean of errors/tracebacks and readiness passed.
- Endpoints: `N/N match baseline status codes` (state the real N; list the ones that differ and why).
- Bodies: matched except the listed intentional changes.
- Catalog: re-scan result, with leftovers listed. A Recommendation action missing from the code counts as a leftover.

If something could not be verified (e.g. an endpoint needing an external service, a flaky dependency), mark it ✗ or state "not verified" with the reason; never mark ✓.
