# Original -> output (what changed and why)

- `input/practice-data.csv` (original, 24 synthetic records) is only READ, at startup. The API never writes to it (test T20 checks the file hash).
- Records live in memory. New and updated records exist only while the server runs.
- Seed values are kept exactly as supplied. Placeholder dates are not replaced. They are returned with a `warnings` list.
- Reused from Task 1 (unchanged): `workflow/workflow.json`, `schema/record.schema.json`, the transition engine in `app/workflow.py`.
- Added for Task 2: `validate_record(..., strict=True)` so NEW records must have ISO dates (legacy rows only warn).
- Output evidence: `validation/validation-results.csv` and `validation/test-log.txt`.
