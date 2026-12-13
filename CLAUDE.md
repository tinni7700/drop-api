# CLAUDE.md

## Project

DROP broker pipeline (Python, managed with `uv`). The cron entry point is `main.py run`, which goes:
request batch → poll → download zip → load + `ProcessCalInput` (MSSQL) → export → fix header → upload.

- MSSQL holds the pipeline data and `drop_log_info` (`db.get_db_connection`).
- Postgres holds run tracking in `public.drop_runs` (`db.get_engine_pg`, `drop_runs.py`).
  Tracking is best-effort: it must never stop the pipeline or hide its error.
- Settings come from `.env` through `config.settings`.

## Coding guidelines (Karpathy)

Behavioral guidelines to reduce common LLM coding mistakes, derived from [Andrej Karpathy's observations](https://x.com/karpathy/status/2015883857489522876) on LLM coding pitfalls.

**Tradeoff:** These guidelines bias toward caution over speed. For trivial tasks, use judgment.

### 1. Think Before Coding

**Don't assume. Don't hide confusion. Surface tradeoffs.**

Before implementing:
- State your assumptions explicitly. If uncertain, ask.
- If multiple interpretations exist, present them - don't pick silently.
- If a simpler approach exists, say so. Push back when warranted.
- If something is unclear, stop. Name what's confusing. Ask.

### 2. Simplicity First

**Minimum code that solves the problem. Nothing speculative.**

- No features beyond what was asked.
- No abstractions for single-use code.
- No "flexibility" or "configurability" that wasn't requested.
- No error handling for impossible scenarios.
- If you write 200 lines and it could be 50, rewrite it.

Ask yourself: "Would a senior engineer say this is overcomplicated?" If yes, simplify.

### 3. Surgical Changes

**Touch only what you must. Clean up only your own mess.**

When editing existing code:
- Don't "improve" adjacent code, comments, or formatting.
- Don't refactor things that aren't broken.
- Match existing style, even if you'd do it differently.
- If you notice unrelated dead code, mention it - don't delete it.

When your changes create orphans:
- Remove imports/variables/functions that YOUR changes made unused.
- Don't remove pre-existing dead code unless asked.

The test: Every changed line should trace directly to the user's request.

### 4. Goal-Driven Execution

**Define success criteria. Loop until verified.**

Transform tasks into verifiable goals:
- "Add validation" → "Write tests for invalid inputs, then make them pass"
- "Fix the bug" → "Write a test that reproduces it, then make it pass"
- "Refactor X" → "Ensure tests pass before and after"

For multi-step tasks, state a brief plan:
```
1. [Step] → verify: [check]
2. [Step] → verify: [check]
3. [Step] → verify: [check]
```

Strong success criteria let you loop independently. Weak criteria ("make it work") require constant clarification.

## Code review

Run `/code-review` on the diff before committing a change to the pipeline. Fix the Important findings, or say why one is left.

Besides general correctness, check these points for this codebase:

- **Schema changes ship with their DDL.** A new or changed column on an MSSQL or Postgres table needs an `ALTER`/`CREATE` statement in the change. An ORM model that's ahead of the database breaks every run.
- **Guard stored procedure output.** Results from `ProcessCalInput` and similar procedures can be `None`, `NULL` JSON, or missing keys. Check them before indexing.
- **Tracking must not fail the pipeline.** Every `drop_runs` call stays best-effort: logged, never raised, and with connect and statement timeouts so it can't stall while the cron lock is held.
- **Runs always finish.** Every path out of `run()`, including interrupts and kills, must record a final `drop_runs` status.
- **Counts must add up.** `records_received`, `records_processed` and `records_failed` must reconcile, including partly accepted uploads.
- **Retries are deliberate.** Only errors that waiting can fix (batch not ready) should be retried in the poll loop. Auth and database errors fail fast.
- **No secrets in code, logs or commits.** Connection strings and API keys stay in `.env`. Log URLs with the password hidden.

## Git

Don't commit to `main` directly: use a feature branch. Commit or push only when asked.
