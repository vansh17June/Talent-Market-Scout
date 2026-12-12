# Talent Market Scout

Compare demand, advertised pay and requested skills for a role and location. A recruiter reviews any clarification questions, edits the proposed search, then receives a brief with confidence labels, supporting listings and downloads.

[Product overview](Project_Overview.md) · [Architecture](System_Architecture.md) · [Code map](Project_Structure.md) · [One-page design notes](Writeup.md) · [Narrated walkthrough](Walkthrough.mp4)

[Watch the browser demo](Demo.mp4) to see an ambiguous request progress through both review screens and the report download.

## Run a local demo

Install Node.js 24 and Docker with Compose v2. From the repository root, generate settings once on a fresh clone. Skip the first command if the local environment files already exist.

```sh
node scripts/setup.mjs
docker compose up --build
```

Open [localhost:3000](http://localhost:3000). Choose **Open demo workspace**. Demo creates a temporary identity for this session and generates up to twelve fictional postings. The API, PostgreSQL checkpointing, preference store, interrupts, parallel analysis, numerical aggregation and downloads run locally. Model decisions and external data calls use fixtures in this mode.

- **Clear request** — Try Data Analyst in Bangalore, India. Review the plan and click Approve and search. [Sample JSON](samples/clear-request/brief.json) · [Markdown](samples/clear-request/brief.md)
- **Clarification** — Try Engineer in Texas, United States. Specify Software Engineer and Austin, Texas. Refresh the paused page to check persistence. Review the plan and open Evidence and confidence in the result. [Sample JSON](samples/ambiguous-request/brief.json) · [Markdown](samples/ambiguous-request/brief.md)
- **Memory** — Save USD in Preferences. Start a new search and inspect Search options. A run-specific currency takes priority. Select Use local currency in settings to remove the default. Demo sign-out creates a fresh identity on the next login.

Stop with `docker compose down`. The named database volume persists. Increase worker replicas with `docker compose up -d --scale worker=3`. Budget for up to ten PostgreSQL connections per Python process and provider quotas across replicas.

## Enable live operation

1. Register a [Google OAuth web client](https://console.cloud.google.com/) with callback `http://localhost:3000/api/auth/callback/google`. Set `AUTH_GOOGLE_ID` and `AUTH_GOOGLE_SECRET` in `apps/web/.env.local`.
2. In `services/scout/.env` supply `GROQ_API_KEY` from [Groq](https://console.groq.com/keys), plus `ADZUNA_APP_ID` and `ADZUNA_APP_KEY` from [Adzuna](https://developer.adzuna.com/). Use Groq models with function calling. Check account limits before choosing batch concurrency.
3. Set `DEMO_MODE=false` in **both** files. Use a separate database for live operation or complete queued demo runs before switching. Recreate the services with `docker compose up --build --force-recreate`. Sign in with Google and run both examples. Download JSON and Markdown to capture live samples. Review queries, provider errors, evidence URLs and disclosure counts before sharing.
4. For hosted deployment use the two Dockerfiles. Run the Python image as the API and separately with `python -m talent_scout.worker.main`. Give both the same direct PostgreSQL connection or session pool, enable TLS for network database connections and set the same randomly generated `INTERNAL_API_SECRET` in the web and API services. Set `SCOUT_API_URL` to the private API origin and `AUTH_URL` to the public HTTPS web origin. Register that origin's Google callback. Keep provider credentials server-side.

The setup script creates a root `.env` for Compose's PostgreSQL password, plus the two service settings files. Local secrets are ignored by Git. See the [web](apps/web/.env.example) and [Python](services/scout/.env.example) templates. Compose supplies its own internal database and API hostnames.

## Development without Docker

Use a dedicated PostgreSQL database, Python 3.12 and Node 24. Generate the local files as above and change `DATABASE_URL` in `services/scout/.env` to the real connection string for your local database. Startup initializes application tables and the LangGraph schemas. The database role needs permission to create tables and indexes.

From `services/scout` create and activate a virtual environment, then run the following. Start the API and worker in separate terminals with that environment active.

```sh
python -m venv .venv
# Windows PowerShell: .venv/Scripts/Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt -e ".[dev]"
python -m talent_scout.api.main
# Second terminal
python -m talent_scout.worker.main
```

From `apps/web` run `npm ci --legacy-peer-deps` and `npm run dev`. The web app uses port 3000 and the internal API uses 8000. For a production compilation check use `npm run build`.

## Tests and interpretation

Run `python -m pytest -q` from `services/scout`. Set `TEST_DATABASE_URL` to an isolated empty test database to include the web API and PostgreSQL integration scenario. That test writes rows and claims work from its database. `WRITE_DEMO_SAMPLES=1` also regenerates the two fictional sample folders. Run `ruff check src tests` for linting.

- Counts represent relevant deduplicated listings sampled through the approved search. The default minimum is 30 or the target when lower. Search stops after enough evidence or two expansions. Target is a cap, up to 500. Title matching, literal work-mode filters and truncated descriptions can miss valid roles.
- Adzuna salary fields default to annual local units when the provider omits a period. Hourly values use 2,080 hours per year. A range contributes its midpoint, a single endpoint its stated value. Predicted pay is excluded. [Frankfurter](https://frankfurter.dev/) provides dated live FX rates. Incompatible observations are excluded if conversion fails. Band recommendations need three comparable observations.
- Confidence combines supporting count and share of the full sample. High requires 30 or more observations covering at least half the sample. Medium requires eight or more and at least 20%. Other findings are Low. These are transparent heuristics for breadth of evidence, without statistical calibration. A sparse skill can be directional even in a large search.
- Provider throttling, missing fields or malformed model replies can leave a partial report. The run notes describe gaps. A fallback outlook is explicitly provisional. Advertisements reveal demand but cannot measure candidate supply or guarantee time to hire.
- The included samples and walkthrough use demo mode. Live data quality, OAuth consent and hosted access require verification with the target accounts.
