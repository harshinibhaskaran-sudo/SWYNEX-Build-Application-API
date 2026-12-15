# API reference (all data is SYNTHETIC)

Base URL when running locally: `http://127.0.0.1:5000`. Responses are JSON. Errors look like
`{"error": {"code": "...", "message": "..."}}`.

| Method | Path | Purpose | Success | Errors |
|---|---|---|---|---|
| GET | `/health` | Is the API up? How many records? | 200 | |
| POST | `/applications` | **Create** an application | 201 | 400 empty_body / invalid_json / invalid_body, 409 duplicate_id, 422 validation_error / unknown_fields / invalid_initial_status |
| GET | `/applications` | **List** (filters: `status`, `role`, `reviewer_role`; paging: `limit` 1-100, `offset`) | 200 | 400 invalid_filter / invalid_parameter |
| GET | `/applications/<id>` | One application | 200 | 404 not_found |
| GET | `/applications/<id>/status` | **Status** + allowed actions | 200 | 404 not_found |
| PATCH | `/applications/<id>/status` | Change status using the Task 1 workflow | 200 | 400 missing_fields / invalid_actor / unknown_action, 403 role_not_permitted / actor_not_assigned, 404, 409 invalid_from_state |

## POST /applications
Body (JSON): `role` and `reviewer_role` are required. Optional: `application_id`, `status`, `submitted_date`.
Defaults when a field is **absent** (always reported back in `defaults_applied`, never silent):
- `application_id` = next free `APPLICATION-####`
- `status` = `open` (a new application must start as `open`)
- `submitted_date` = server UTC time, ISO format, e.g. `2026-12-14T16:20:42Z`

A field that is present but empty (`""`) is an error, not a default. Unknown fields are rejected.

```json
{"role": "owner", "reviewer_role": "recruiter"}
```

## PATCH /applications/<id>/status
Body: `action` (start_review, request_info, close_decision, withdraw, reopen) and `actor`
(owner, agent, requester, recruiter, viewer). Rules come from `workflow/workflow.json` (see Task 1).
```json
{"action": "close_decision", "actor": "recruiter"}
```
HTTP meaning: 403 = this actor may not do it, or is not the party on this record. 409 = action not possible from the current status.

## Field dictionary
| Field | Rule |
|---|---|
| application_id | text, `APPLICATION-####` |
| role | owner / agent / requester |
| status | open / pending / closed |
| submitted_date | ISO date/time. The 24 seeded practice records hold placeholders ("Submitted Date 1"), shown unchanged with a `warnings` entry. New records must use ISO format. |
| reviewer_role | recruiter / viewer |
