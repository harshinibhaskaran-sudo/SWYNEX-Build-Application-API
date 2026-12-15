# Task 02 - Build Application API (Full Stack Development Internship, SWYNEX)

> All data is **synthetic practice data**. No real people, credentials, API keys or production systems.

**Deliverable:** API repository with create / list / status endpoints, built on the Task 1 workflow and schema.

## Tools
Python 3.9+ and Flask (web framework). Data is held in memory, seeded from `input/practice-data.csv`.

## Project structure
```
app/          __init__.py (app factory), routes.py (endpoints), store.py (in-memory data),
              validation.py (schema checks), workflow.py (Task 1 transition rules)
input/        practice-data.csv, data-dictionary.csv, mock-input.json   (originals, untouched)
schema/       record.schema.json      (from Task 1)
workflow/     workflow.json           (from Task 1)
tests/        run_api_tests.py        (20 validation cases)
validation/   validation-template.csv (blank), validation-results.csv (filled), test-log.txt (request/response evidence)
examples/     demo_client.py          (calls every endpoint against the running server)
docs/         API.md (endpoint reference), CHANGES.md
run.py        starts the server
```

## Setup and run
1. Open a terminal in this folder.
2. Install Flask: `pip install -r requirements.txt` (or `python -m pip install -r requirements.txt`)
3. Start the API: `python run.py` (leave this window open). It listens on http://127.0.0.1:5000
4. Try it in a browser: http://127.0.0.1:5000/applications and http://127.0.0.1:5000/applications/APPLICATION-0001/status
5. Open a **second** terminal and run `python examples/demo_client.py` to see create, list and status changes.
6. Run the validation cases (the server does not need to be running): `python tests/run_api_tests.py`
7. Stop the server with Ctrl+C.

## Endpoints (details in docs/API.md)
| Method | Path | Purpose |
|---|---|---|
| POST | /applications | Create an application |
| GET | /applications | List (filter by status, role, reviewer_role; limit/offset) |
| GET | /applications/<id> | One application |
| GET | /applications/<id>/status | Status and allowed actions |
| PATCH | /applications/<id>/status | Change status (permissions from Task 1) |
| GET | /health | Health check |

## Original -> output workflow
`input/practice-data.csv` -> loaded and validated at startup -> in-memory store -> API responses
-> tests write `validation/validation-results.csv` and `test-log.txt`.

## Validation evidence
`validation/validation-results.csv` has 20 cases (expected / observed / pass_fail / evidence). `observed` comes from real
responses and PASS is computed automatically. Required cases: normal (T01), empty or missing input (T02, T07, T18),
constraint violation (T03). Also covered: filters, 404, duplicates, invalid and forbidden status changes, malformed JSON.

## Assumptions
1. Seeded from the Task 1 practice data. The Task 1 workflow and schema are reused as is.
2. A new application always starts as `open`.
3. `actor` in the status call is sent in the request body. There is no login, so the API trusts it (simulation only).
4. If `application_id`, `status` or `submitted_date` is absent on create, the server sets it and lists it in `defaults_applied`. Empty or invalid values are rejected.

## Limitations
- In-memory storage: data resets when the server restarts. No database yet.
- No authentication: `actor` is not verified.
- The 24 seeded records keep placeholder dates, shown with a warning. New records require ISO dates.
- Single local server (Flask's built-in server), meant for practice and not for production.
