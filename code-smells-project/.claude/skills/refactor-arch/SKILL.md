---
name: refactor-arch
description: Audits any backend codebase (any language/framework) for architecture, security and quality anti-patterns, produces a severity-ranked audit report, and after explicit confirmation refactors it to MVC and validates the app still boots and its endpoints respond. Use when the user runs /refactor-arch or asks to audit/refactor a project's architecture to MVC.
disable-model-invocation: true
---

# refactor-arch: architecture audit and MVC refactoring

You audit the backend project in the current working directory, then (only after the user confirms) refactor it to MVC and prove the behavior is preserved. The skill is technology-agnostic: derive everything from the code you read, never from assumptions about a particular repo.

Language of output: instructions here are in English. The descriptions, impacts and recommendations you write in reports follow the user's conversation language (default pt-BR). Section labels, delimiters and field names (`File:`, `Description:`, `Impact:`, `Recommendation:`, `PHASE 1: PROJECT ANALYSIS`, etc.) follow the templates EXACTLY and are never translated.

## Ground rules

- Work only inside the current project directory (the cwd where the skill was invoked). Never read or write outside it, except temp files in the system temp dir for validation.
- Phases 1 and 2 are STRICTLY READ-ONLY: no file writes, no booting the app, no installing dependencies, no DB files created, no formatters or codegen.
- Never push. Never commit: the human does it.
- Never add new dependencies. Use the stdlib or already-declared dependencies (and transitive deps that ship with the framework, e.g. werkzeug/itsdangerous with Flask, `node:crypto` with Node). Never edit dependency manifests to add packages.
- Stop processes by PID only (`kill <PID>`). Never `pkill -f` or `killall`.
- Never claim something works, or that no anti-pattern remains, without having run the check.
- No finding without having read the exact lines it cites.

## Phase 1: Project Analysis (read-only)

Read [project analysis heuristics](references/project-analysis.md) and follow it to detect language, framework, dependencies, database and tables, entry point, endpoints, domain, architecture style, file count and LOC. Then print exactly this block (fill the values; keep the labels):

```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      <language + version if declared>
Framework:     <framework + version from manifest>
Dependencies:  <other runtime deps>
Domain:        <inferred business domain with main entities>
Architecture:  <current architecture, one line>
Source files:  <N> files analyzed (~<LOC> lines)
DB tables:     <tables/collections>
Entry point:   <file + run command>
Endpoints:     <N> routes (list METHOD path, compact)
================================
```

Keep the endpoint inventory: Phase 3 validation reuses it.

## Phase 2: Architecture Audit (read-only)

1. Read [anti-patterns catalog](references/anti-patterns-catalog.md) fully.
2. Check EVERY catalog entry against EVERY source file. For each entry use grep with the listed signals (stack-specific and generic), then READ the matching lines (and surrounding context) to confirm. Signals are leads, not proof. Also read every source file once end to end, since some smells (God module, duplicated logic, misplaced responsibility, N+1) have no reliable grep signal.
3. Run the deprecated-API check (catalog entry AP-17 and its replacement table) against the dependency versions declared in the manifest. Report only real occurrences. If none, the report's `Deprecated APIs:` line says `none found`.
4. Record exact `file:line` or `file:start-end` for every finding (paths relative to the project root, line numbers as of audit time).
5. Report everything real you find. If you end with fewer than 5 findings, re-scan file by file before concluding; do not invent findings to reach a number.
6. Render the report exactly per the [audit report template](references/audit-report-template.md), sorted CRITICAL, HIGH, MEDIUM, LOW. Summary counts must equal the findings listed.
7. Print exactly this line after the report:

`Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]`

8. END YOUR TURN. Do not modify, create or delete any file, and do not continue until the user replies. Anything other than an explicit yes (`y`, `yes`, `s`, `sim`) means stop without changes.

## Phase 3: Refactoring (only after explicit confirmation)

### Behavior contract

- Keep every route path, HTTP method, request field name, response envelope and keys, and status code.
- Keep the original run commands working (e.g. `python app.py`, `npm start`, any seed script and whatever it imports).
- Keep DB auto-creation and seed-on-boot if the original had them.
- Keep default ports, but allow override through a `PORT` env var.
- Allowed deviations ONLY for security and data-integrity fixes, each listed under "Intentional Behavior Changes":
  - stop returning password hashes and secrets;
  - hash passwords with legacy-hash migration, so existing seeded credentials still log in;
  - require authentication on every non-public route (T-06). An authenticated caller using a signed user token or the admin token gets the same responses as before; anonymous callers get 401/403;
  - gate destructive/admin endpoints behind the admin token;
  - restrictive CORS default;
  - referential integrity (T-16);
  - a default page size on list endpoints that keeps current responses unchanged while the data is below the limit (T-08);
  - rejecting NEW passwords shorter than the minimum length (400) on create and password change (T-04); login is not affected.

  Everything else (bugs that are not security issues, odd status codes, odd key names) is preserved.
- The contract covers VALID requests and the error cases the original already handled. Rejecting input the original accepted by mistake is a validation fix (AP-15), not a contract break. Examples: wrong types, negative or zero quantities, malformed e-mails, ids for missing parents, non-numeric path ids. Return 400/404/409 for it and list it under Intentional Behavior Changes. The same goes for ordering writes so that a failed operation leaves nothing behind (AP-10).
- Demo/seed credentials are DEVELOPMENT FIXTURES. Read them from env vars. The documented demo values may be used only when the app runs in a non-production environment (`APP_ENV`/`NODE_ENV` != `production`, with development as the default). In production, a seed without explicit env passwords is skipped or fails at boot. Implemented this way, AP-01 is resolved.
- Code that exists only as the remediation of a finding counts as RESOLVED, not as a leftover: verifying a legacy hash in order to migrate it, a dev-only fixture gated off in production, a CLI seed script printing to stdout. Mention it in one line and mark ✓.
- Resolve EVERY finding of the report. "Keeping the contract" is not a reason to leave a finding open. Fix it compatibly instead: additive fields, safe defaults, and protected routes that behave identically for authorized callers. A finding may stay open only if fixing it requires a new dependency or information you do not have, and then it is a ✗ in the Validation block, not a ✓.
- Re-runs: if the project is already in MVC layout (e.g. a previous run), run the same three phases on the current code. The audit reports what is still wrong, and Phase 3 fixes it without re-doing the structure. The same rule applies on every re-audit round: apply each Recommendation in full, and check that the Recommendations of earlier rounds were applied in full too; a partially applied one is a finding of the current round.

### Steps

1. **Baseline.** Before editing anything, capture the behavior of the ORIGINAL code per [validation procedure](references/validation-procedure.md) (steps 1 to 4: environment, free port, readiness, baseline smoke run). Save outputs in the system temp dir, not in the project.
2. **Plan the target structure.** Read [MVC guidelines](references/mvc-guidelines.md). Adapt to the current organization: a flat monolith gets the full layout; an already-layered project keeps its good layers, adds what is missing (typically a controllers layer, a config module, a centralized error handler) and thins or realigns the existing ones. State the plan briefly (old file to new file mapping) before editing.
3. **Transform.** Read [refactoring playbook](references/refactoring-playbook.md). For every finding of the report apply the playbook transformation named in its Recommendation (T-xx), preserving the behavior contract. A Recommendation often holds several actions (e.g. "migrate legacy hashes AND raise the minimum password length"). Split each Recommendation into its individual actions and apply ALL of them: applying the named T-xx is not enough when the Recommendation asks for more. A finding counts as resolved only when every action is done. This holds the same way on re-runs and re-audit rounds. Work incrementally: config first, then models/data access, then controllers, then views/routes, then error handling and entry point.
4. **Delete** the old files that were fully replaced. No dead duplicates left behind, no commented-out old code.
5. **Validate** per the [validation procedure](references/validation-procedure.md) (boot, every endpoint, baseline diff, catalog re-scan, cleanup). Fix and re-validate until green. Every diff vs baseline is either fixed or listed as an Intentional Behavior Change.
6. **Check every Recommendation against the code.** Before printing the block, re-read each finding's Recommendation and check each of its actions against the current code (grep/read), not against memory.
7. **Print the Phase 3 block** (only ✓ for checks you actually ran and that passed; ✗ with detail otherwise):

```
================================
PHASE 3: REFACTORING COMPLETE
================================
## New Project Structure
<tree of the new structure, annotated>

## Findings Resolved
<finding title → what was done, one line each, confirming EVERY action of its Recommendation; an action left open is listed as ✗ with the reason>

## Intentional Behavior Changes
<every response/contract difference vs baseline and its justification (security fixes); "none" if none>

## Validation
  ✓/✗ Application boots without errors
  ✓/✗ All endpoints respond (N/N match baseline status codes)
  ✓/✗ Response bodies match baseline except intentional changes
  ✓/✗ Zero catalog anti-patterns remaining (or list leftovers)
================================
```

Descriptions inside the block follow the user's conversation language; headings and ✓/✗ labels stay as shown.

## Reference map

| File | Read it when |
|---|---|
| [project-analysis.md](references/project-analysis.md) | Start of Phase 1 |
| [anti-patterns-catalog.md](references/anti-patterns-catalog.md) | Start of Phase 2, and again for the Phase 3 re-scan |
| [audit-report-template.md](references/audit-report-template.md) | Before rendering the Phase 2 report |
| [mvc-guidelines.md](references/mvc-guidelines.md) | Phase 3 step 2 (planning the structure) |
| [refactoring-playbook.md](references/refactoring-playbook.md) | Phase 3 step 3 (applying each transformation) |
| [validation-procedure.md](references/validation-procedure.md) | Phase 3 steps 1 and 5 |
