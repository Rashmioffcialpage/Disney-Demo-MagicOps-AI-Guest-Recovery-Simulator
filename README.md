# Disney Demo — MagicOps AI Guest Recovery Simulator

An independent portfolio prototype inspired by theme park operations.
Not affiliated with, endorsed by, or connected to Disney systems.

MagicOps helps an employee investigate a disrupted guest visit, review
a policy-backed replacement, approve the exact proposal, and execute
a verified booking inside a fictional park simulator.

## Working demo

1. Open the Birthday Rescue case.
2. Investigate the cancelled prepaid attraction.
3. Review schedule, capacity, and fictional policy checks.
4. Prepare a compatible replacement proposal.
5. Record explicit human approval.
6. Execute the PostgreSQL booking transaction.
7. Simulate a response timeout after commit.
8. Recover the saved result using the same request ID.

The demonstrated scenario creates one replacement for four guests,
reduces available capacity from eight to four, and preserves dinner.

## Engineering features

- React/TypeScript interface with animated scenery and an original assistant.
- FastAPI case, investigation, approval, execution, and verification endpoints.
- Versioned fictional recovery policy and timezone-aware schedule checks.
- PostgreSQL proposal snapshots and approval records.
- Transactional booking creation and capacity decrement.
- Row locking and database uniqueness constraints.
- Stale proposal rejection before a new booking.
- Idempotent request recovery after a simulated response timeout.

## Local setup

Requires Python 3.12, Node.js 24, and Docker Desktop.

```bash
python3.12 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
cp .env.example .env

docker compose -p magicops-demo -f compose.database.yaml up -d --wait
./.venv/bin/python scripts/init_database.py

npm --prefix apps/web ci
```

Start the API in one terminal:

```bash
./.venv/bin/python -m uvicorn services.api.main:app --host 127.0.0.1 --port 8050
```

Start the frontend in another:

```bash
npm --prefix apps/web run dev
```

Open http://127.0.0.1:5178.
API documentation: http://127.0.0.1:8050/docs.

## Checks

```bash
./.venv/bin/python -m pytest -q
npm --prefix apps/web run build
```

Current automated tests cover case retrieval, scheduling, and
deterministic investigation. The booking and timeout-recovery flow
has also been manually exercised against PostgreSQL; automated
transaction and concurrency coverage is still being developed.

## Data and attribution

Guest identities, bookings, capacity, recovery policies, and operational
scenarios are fictional.

Public attraction metadata can be cached locally with:

```bash
./.venv/bin/python scripts/import_public_catalog.py
```

Powered by [ThemeParks.wiki](https://themeparks.wiki).
The public catalog is contextual metadata; it is not connected to
replacement booking inventory. Downloaded data stays in ignored local
storage and is not distributed with this repository.

The castle photograph depicts a real Disney location.
Photographer: Dancorona21.
[Source](https://commons.wikimedia.org/wiki/File:Cinderella%27s_Castle_at_Night.jpg)
· [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Displayed cropped with a separate gradient overlay.
See `apps/web/public/images/CREDITS.md`.

## Current scope

- Investigation uses deterministic rules, not an LLM.
- Policies are directly loaded; semantic policy retrieval is not implemented.
- Reviewer labels are self-reported; authentication and role authorization
  are not implemented.
- Booking writes are real database transactions within the simulator.
- No actual Disney reservations, refunds, emails, or guest systems are accessed.
- Capacity is not held while a proposal awaits approval.
- Browser refresh recovery and a complete operational audit trail are
  future improvements.
- This is a local prototype, not a production deployment.


## Five guest demonstrations and policy RAG

Choose a fictional guest and start a fresh demo run. Each run gets its own case,
original booking IDs and inventory rows; existing results are preserved. The
browser remembers the active case for the session. Scenarios cover a compatible
replacement, closed alternatives, insufficient capacity, a dining conflict and
timeout recovery. These are fictional guests, not authenticated employee accounts.

The investigation retrieves versioned fictional policy passages using lexical BM25.
Optional Gemini mode generates a structured explanation from the complaint,
retrieved passages and backend-eligible options. Slot IDs and citation IDs are
validated. The text itself still requires employee review. This is a bounded
RAG-assisted workflow, not an autonomous multi-agent system or semantic search.
Only the separate, explicitly approved execution endpoint can modify bookings.
Refunds and manager assignment are not implemented.

Install requirements, run `python scripts/configure_lumi.py`, restart the API,
and select Gemini mode to test a live explanation. API quota may be used.
No model call occurs during configuration or the automated tests. Provider failures
leave simulator evidence available and visibly identify that generation failed.
Keep `.env` private. A compatible model must be available for your account.

Tests cover scenario eligibility, independent identifiers, retrieved citations,
rejection of invented slots/citations and provider failure behavior. Database run
creation and live Gemini generation also require a local end-to-end check.
