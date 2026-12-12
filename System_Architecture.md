# Talent Market Scout · System Architecture

## Architecture at a glance

Build a TypeScript Next.js App Router frontend, a private Python FastAPI service, a Python LangGraph worker, and one managed PostgreSQL database. Use Google sign-in through Auth.js as the initial authentication option. Run scouting in a background worker so requests finish quickly and a human approval can wait without occupying a worker.

```mermaid
flowchart LR
    B[Browser] --> N[Next.js UI and server routes]
    N <-->|Sign in| O[Google OAuth]
    N -->|Authenticated internal request| A[FastAPI]
    N -->|Accounts and sessions| P[(PostgreSQL)]
    A -->|Runs and queued work| P
    W[Python LangGraph worker] <-->|Queue, evidence, checkpoints and preferences| P
    W -->|Tool selection and analysis| L[LLM provider]
    W -->|Bound search tool| J[Jobs API]
```

## Authentication and permissions

- Auth.js manages OAuth callbacks and database-backed sessions. Store users, linked provider accounts, and sessions in PostgreSQL. Use the application's stable user UUID across sessions and devices.
- Protect the dashboard, run detail and settings routes. Check the session on every read or mutation, including exports and resume. Use Secure, HttpOnly session cookies in production and enforce origin checks on browser mutations.
- Browser calls same-origin Next.js routes. Next.js derives the user UUID from the session and sends it to private FastAPI with a short-lived signed service assertion containing subject, audience and expiry. FastAPI verifies the assertion and scopes queries by both run ID and owner ID. Use TLS for service traffic and keep the worker inaccessible to browsers.
- Keep provider tokens, signing keys and database credentials in deployment secrets. Serve account-specific responses with private, no-store caching. Never take the user UUID or LangGraph thread ID from an untrusted request body.

[Next.js authentication guide](https://nextjs.org/docs/app/guides/authentication)

## UI and API contract

| UI action | API | Result |
| --- | --- | --- |
| Create a scout run | `POST /runs` | Validate input, enqueue work and return `202` with the run ID |
| See history | `GET /runs` | Paginated runs belonging to the signed-in user |
| Open or refresh a run | `GET /runs/{id}` | Status, active pause ID and payload, or completed brief |
| Answer questions or approve/edit plan | `POST /runs/{id}/resume` | Validate answer against the active pause and enqueue resume |
| Download report | `GET /runs/{id}/export?format=json` | JSON or Markdown rendered from the same stored brief |
| Read, save or clear preferences | `GET/PATCH/DELETE /me/preferences` | Operate on the signed-in user's LangGraph Store namespace |

Pages include sign-in, a dashboard/new-run form, run detail, and settings. Run detail shows queued/running status, targeted questions, a plan editor, and the report with evidence links. Poll while processing. Stop polling at user-input or terminal states and resume polling after submitting an answer. Keep the run URL stable so refresh or signing in on another device restores the current step.

## LangGraph workflow

```mermaid
flowchart TD
    A[Intake and load preferences] --> B{Request clear?}
    B -->|No| C[Interrupt for clarification]
    C -->|Resume and validate answer| B
    B -->|Yes| D[Draft Pydantic SearchPlan]
    D --> E[Interrupt for plan approval or edits]
    E -->|Resume and validate plan| F[Model chooses jobs tool calls]
    F --> G[Save evidence, deduplicate and filter]
    G --> H{Enough relevant postings?}
    H -->|Too few and fewer than two retries| I[Broaden within approved scope]
    I --> F
    H -->|Enough or budget exhausted| J[Dispatch token-sized batches with Send]
    J --> K[Merge evidence and compute metrics]
    K --> L[Validate Pydantic MarketBrief and publish]
```

1. **Clarify.** Route explicitly with a conditional edge. Ask 1–3 questions when role or location is ambiguous. Reassess the answer and ask a targeted follow-up if needed. Cap clarification rounds and surface unresolved fields.
2. **Approve.** Present title variants, location, dates, target count and permitted broadening before any search. Validate edits. If a broader search would change the approved location, keep the original scope and report the shortfall.
3. **Fetch.** Bind a LangChain `@tool` such as `search_jobs` using `bind_tools`. The model chooses titles and pages. Validate tool arguments against the plan and enforce query, page and runtime budgets. Keep provider IDs and source URLs. Deduplicate and assess relevance before checking the minimum. Use an explicit second conditional edge and cap broadening at two attempts beyond the initial search.
4. **Analyse.** Split searches with over 200 postings into batches. Also respect model token limits for long descriptions. Use LangGraph `Send` with limited concurrency. Workers return typed extraction results keyed by batch and posting ID. Merge once and calculate counts, skill frequencies and pay statistics in Python.
5. **Publish.** Generate with a Pydantic structured-output call. Validate evidence references and attach computed numbers from the metrics. Export JSON and Markdown from the same brief. If the search returns zero usable postings, publish the data gap and omit unsupported numerical recommendations.

Use `interrupt()` in two separate nodes. The worker resumes using `Command(resume=validated_payload)` on the original server-generated `thread_id`. LangGraph re-enters the paused node from its start, so keep external side effects out of code before the interrupt. Store the current pause ID and type so a late answer to clarification cannot approve the plan.

[LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts) · [LangGraph workflows and parallel analysis](https://docs.langchain.com/oss/python/langgraph/workflows-agents)

### Typed graph state

Use a `TypedDict` for `ScoutState` and Pydantic models at input, tool, batch, and report boundaries.

| Field | Purpose |
| --- | --- |
| `raw_request`, `request` | Original text and validated role, geography, seniority and work mode |
| `effective_preferences` | Currency, pay period and selection source for this run |
| `questions`, `clarification_history` | Pending prompts and recorded answers for the run notes |
| `draft_plan`, `approved_plan` | Plan shown for review and validated scope used by the tools |
| `search_attempt`, `search_history` | Broadened-search count, actual filters, counts and provider errors |
| `posting_ids` | References to deduplicated, relevant evidence stored in PostgreSQL |
| `batch_results` | Typed results merged by batch ID using a reducer to prevent duplicates |
| `metrics` | Deterministic demand, salary and skill figures with evidence references |
| `run_notes`, `brief` | Assumptions, missing data, failures and the validated final report |

Use authenticated runtime context for the user identity. Keep large posting descriptions, raw provider payloads and secrets out of graph state.

## PostgreSQL and cross-run memory

| Data | Owner and key | Purpose |
| --- | --- | --- |
| Auth.js tables | Auth adapter, keyed by user UUID | Users, OAuth accounts and sessions |
| `runs` and `run_tasks` | FastAPI/worker, keyed by run or task ID | Owner, status, active pause, queue leases and idempotency |
| `run_postings` and `briefs` | Worker, scoped to run ID | Evidence snapshots, metrics and validated report |
| LangGraph checkpoint tables | `AsyncPostgresSaver`, keyed by thread ID | Resume the same run after page refresh or worker restart |
| LangGraph Store tables | `AsyncPostgresStore`, namespace `("users", user_id, "preferences")` | Remember explicitly saved defaults across different run IDs |

Use the Store as the source of truth for preferences. The settings screen writes the `market_brief_defaults` key through FastAPI. At intake the graph loads it through its configured Store, resolves **request override → saved setting → market default**, and checkpoints the effective values. A one-time currency override affects only that run. A later change in Settings applies to new runs, including when a previously saved preference is cleared. This only needs keyed lookups.

**Bonus demo.** Sign in as user A, save INR, and start a run without specifying currency. Start another run with a new thread ID and show that it also uses INR. Give one run a GBP override, then start a fresh run and show INR again. Sign in as user B and confirm A's defaults and run history are inaccessible.

[LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) · [PostgreSQL-backed LangGraph memory](https://docs.langchain.com/oss/python/langgraph/add-memory)

## Evidence, failure handling and scale

- **Evidence.** Count relevant, unique listings within the search window. Report recent postings and top employers. Normalize comparable salary observations to one currency and period, record dated conversion rates and annualization assumptions, and disclose which observations were comparable. Show median, middle 50% and salary disclosure rate. Canonicalize skill aliases and count each skill once per posting.
- **Report.** Include a short summary, confidence and sample size per insight, recommended title/pay/skills, one outlook with a reason, and run notes. Tie each metric to posting IDs. Treat employer activity as a demand signal and explain the limits of a hiring outlook based on listings.
- **Bounded failures.** Keep HTTP retries separate from search broadening. Back off on transient provider errors and respect retry hints. Retry malformed model output against the Pydantic schema, then try a configured compatible fallback. A failed batch can produce a partial report with coverage disclosed. A failed final composition can use validated deterministic fields and a minimal template populated from metrics.
- **Durable queue.** Create a run and enqueue its start task in a single transaction. Lock the run row during resume admission, validate the active pause, and enforce unique resume tasks by run and pause ID. Claim runnable tasks with `FOR UPDATE SKIP LOCKED`, then commit before calling providers. Use a worker heartbeat and per-run execution lock to prevent a second worker from starting the same graph thread. Reconcile recovered work against the latest checkpoint before retrying a task. Upsert evidence and briefs by stable keys so replay does not duplicate data.
- **Scale.** Deploy the public Next.js app, private FastAPI service, and worker separately. Scale worker replicas while bounding jobs provider calls, parallel batches and DB connections. A waiting run consumes storage and frees its worker slot. Use indexed owner/history lookups, cursor pagination and explicit data retention for evidence and checkpoints. Track queue age, pause counts, retries, failures and provider latency by run ID.

[PostgreSQL row locking and SKIP LOCKED](https://www.postgresql.org/docs/current/sql-select.html)

## Build and acceptance checklist

1. **Agent core.** Implement the typed graph, real jobs tool, clarification resume, search loop and sample report. Verify a clear request skips the clarification step and a vague request resumes on its original thread.
2. **PostgreSQL and login.** Add schema migrations, Auth.js, ownership checks, background execution and restart-safe checkpoints. Verify a second account cannot read, export or resume another account's run.
3. **Next.js UI and memory.** Add plan approval, run history, downloads and currency settings. Verify duplicate or stale resume requests cannot advance the wrong pause. Verify the cross-run preference demo.
4. **Deploy and submit.** Verify the hosted UI against the real jobs API. Record the walkthrough, save two sanitized sample runs with both output formats, include the one-page write-up, and provide the deployment link and sign-in instructions. Keep API credentials and the assessment PDF out of the repository.

This document describes the proposed implementation. OAuth setup, app deployment and a live demo link are implementation deliverables.
