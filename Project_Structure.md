# Project structure

The web app and Python service are built separately. The API and worker share the same Python package and data contracts. [Setup and commands](README.md) · [Architecture and graph](System_Architecture.md)

## Root

| Path | Role |
| --- | --- |
| `Project_Overview.md` | Product purpose and user journey |
| `Writeup.md` and `Walkthrough.mp4` | Design notes and narrated demo |
| `compose.yaml` | Local web, API, worker and PostgreSQL services |
| `scripts/setup.mjs` | Generate local credentials and service configuration on a fresh checkout |
| `samples/` | Clear and ambiguous example inputs, JSON and Markdown reports |

## Web · apps/web

| Path | Role |
| --- | --- |
| `package.json` and `package-lock.json` | Scripts and pinned dependency tree |
| `next.config.ts` and `tsconfig.json` | Standalone Next.js output and strict TypeScript |
| `src/app/layout.tsx`, `brand.tsx` and `style.css` | Global layout, identity, responsive styling |
| `src/app/page.tsx` and `error.tsx` | Workspace entry and recovery screen |
| `src/app/(auth)/sign-in` | Google sign-in or temporary demo session |
| `src/app/(dashboard)/layout.tsx` | Protected navigation and sign-out |
| `src/app/(dashboard)/runs` | History and new search form |
| `src/app/(dashboard)/runs/[runId]` | Current progress, interrupt forms and report |
| `src/app/(dashboard)/settings` | Default currency selection |
| `src/app/api/auth/[...nextauth]` | Auth.js callbacks and session endpoints |
| `src/app/api/runs` and `src/app/api/preferences` | Same-origin routes to the private API |
| `src/server/auth.ts` and `scout-client.ts` | Session handling, signed assertions, proxy validation |
| `src/features/runs/` | Request form, progress polling, plan review, report and typed client contracts |
| `src/features/preferences/form.tsx` | Save or clear user defaults |

## Backend · services/scout

| Path | Role |
| --- | --- |
| `pyproject.toml` and `requirements.txt` | Python package metadata, test settings and pinned runtime versions |
| `migrations/001_runs.sql` | Queue, ownership, results, evidence and indexes |
| `src/talent_scout/config.py` | Environment settings and startup validation |
| `src/talent_scout/schemas.py` | Pydantic contracts for the API, search, analysis and report |
| `src/talent_scout/api/main.py` | Authentication, owner-scoped runs, replay protection, settings and exports |
| `src/talent_scout/worker/main.py` | Work selection, advisory locks, resume and recovery |
| `src/talent_scout/db/database.py` | Connection pool, migration, LangGraph Store, checkpoints and listing snapshots |
| `src/talent_scout/agent/state.py` | Typed graph state and batch reducer |
| `src/talent_scout/agent/graph.py` | Node registration, conditional edges, retries and fan-out |
| `src/talent_scout/agent/models.py` | Groq inference, schema checks, bounded retries and fallback |
| `src/talent_scout/agent/nodes/intake.py` | Interpret request, ask questions and approve the plan |
| `src/talent_scout/agent/nodes/analyse.py` | Extract skills and signals, assemble the final brief |
| `src/talent_scout/jobs/tool.py` | Model-bound tool, scope checks, relevance and duplicate detection |
| `src/talent_scout/jobs/provider.py` | Adzuna client, normalization, HTTP retries, FX and demo fixtures |
| `src/talent_scout/analysis/metrics.py` | Salary, demand, confidence and canonical skill counts |
| `src/talent_scout/analysis/render.py` | Markdown and JSON exports |
| `tests/unit/` | Numerical and agent behavior with isolated providers |
| `tests/integration/` | Authenticated API, durable workflow, memory, exports and ownership |

Both services include a Dockerfile, a Docker build ignore list and an environment template. Local credentials are generated separately.
