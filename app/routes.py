"""All API endpoints."""
import json
from datetime import datetime, timezone
from flask import Blueprint, current_app, jsonify, request
from .store import FIELDS
from .validation import validate_record
from .workflow import attempt_transition, allowed_actions, next_states

bp = Blueprint("api", __name__)

DENIAL_HTTP = {"unknown_action": 400, "invalid_from_state": 409,
               "role_not_permitted": 403, "actor_not_assigned": 403}


def error(code, message, http, **extra):
    body = {"error": {"code": code, "message": message, **extra}}
    return jsonify(body), http


def read_json_body():
    """Returns (data, error_response). Separates 'empty' from 'malformed' from 'wrong type'."""
    raw = request.get_data()
    if not raw.strip():
        return None, error("empty_body", "Request body is empty; send a JSON object.", 400)
    try:
        data = json.loads(raw)
    except ValueError:
        return None, error("invalid_json", "Request body is not valid JSON.", 400)
    if not isinstance(data, dict):
        return None, error("invalid_body", "JSON body must be an object like {...}.", 400)
    return data, None


def view(rec):
    """Record as returned to clients: original values + any data-quality warnings."""
    _, warnings = validate_record(rec, current_app.config["SCHEMA"])
    return {**rec, "warnings": warnings}


@bp.get("/health")
def health():
    store = current_app.config["STORE"]
    return jsonify({"status": "ok", "records": len(store.items), "skipped_seed_rows": len(store.skipped),
                    "note": "All data is synthetic practice data, held in memory."})


# ---------- CREATE ----------
@bp.post("/applications")
def create_application():
    data, err = read_json_body()
    if err:
        return err
    store, schema, wf = (current_app.config[k] for k in ("STORE", "SCHEMA", "WORKFLOW"))

    unknown = sorted(set(data) - set(FIELDS))
    if unknown:
        return error("unknown_fields", f"Unknown field(s): {unknown}. Allowed: {FIELDS}", 422, fields=unknown)

    rec, defaults = dict(data), []
    if "application_id" not in rec:
        rec["application_id"] = store.next_id(); defaults.append("application_id")
    if "status" not in rec:
        rec["status"] = wf["initial_state"]; defaults.append("status")
    if "submitted_date" not in rec:
        rec["submitted_date"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"); defaults.append("submitted_date")

    rec = {k: rec[k] for k in FIELDS if k in rec}            # keep the standard field order
    errors, _ = validate_record(rec, schema, strict=True)
    if errors:
        return error("validation_error", "Record failed validation.", 422, details=errors)
    if rec["status"] != wf["initial_state"]:
        return error("invalid_initial_status",
                     f"New applications must start as '{wf['initial_state']}', got '{rec['status']}'.", 422)
    if store.get(rec["application_id"]):
        return error("duplicate_id", f"{rec['application_id']} already exists.", 409)

    store.add(rec)
    resp = jsonify({"application": view(rec), "defaults_applied": defaults})
    resp.status_code = 201
    resp.headers["Location"] = f"/applications/{rec['application_id']}"
    return resp


# ---------- LIST / GET ----------
def parse_int(name, default, lo, hi):
    raw = request.args.get(name)
    if raw is None:
        return default, None
    if not raw.isdigit() or not lo <= int(raw) <= hi:
        return None, error("invalid_parameter", f"{name} must be a whole number from {lo} to {hi}.", 400)
    return int(raw), None


@bp.get("/applications")
def list_applications():
    store, schema = current_app.config["STORE"], current_app.config["SCHEMA"]
    items = store.all()
    for field in ("status", "role", "reviewer_role"):
        value = request.args.get(field)
        if value is not None:
            allowed = schema["properties"][field]["enum"]
            if value not in allowed:
                return error("invalid_filter", f"{field} must be one of {allowed}.", 400)
            items = [r for r in items if r[field] == value]
    limit, err = parse_int("limit", 50, 1, 100)
    if err: return err
    offset, err = parse_int("offset", 0, 0, 10**9)
    if err: return err
    page = items[offset:offset + limit]
    return jsonify({"count": len(items), "limit": limit, "offset": offset, "items": [view(r) for r in page]})


@bp.get("/applications/<app_id>")
def get_application(app_id):
    rec = current_app.config["STORE"].get(app_id)
    if not rec:
        return error("not_found", f"{app_id} does not exist.", 404)
    return jsonify(view(rec))


# ---------- STATUS ----------
@bp.get("/applications/<app_id>/status")
def get_status(app_id):
    rec, wf = current_app.config["STORE"].get(app_id), current_app.config["WORKFLOW"]
    if not rec:
        return error("not_found", f"{app_id} does not exist.", 404)
    return jsonify({"application_id": app_id, "status": rec["status"],
                    "allowed_actions": allowed_actions(rec, wf), "next_states": next_states(rec, wf),
                    "recruiter_assigned": rec["reviewer_role"] == "recruiter"})


@bp.patch("/applications/<app_id>/status")
def change_status(app_id):
    store, wf = current_app.config["STORE"], current_app.config["WORKFLOW"]
    rec = store.get(app_id)
    if not rec:
        return error("not_found", f"{app_id} does not exist.", 404)
    data, err = read_json_body()
    if err:
        return err
    missing = [k for k in ("action", "actor") if not isinstance(data.get(k), str) or not data[k].strip()]
    if missing:
        return error("missing_fields", f"Send JSON with text fields: {missing}", 400, fields=missing)
    known = wf["candidate_side_roles"] + wf["recruiter_side_roles"]
    if data["actor"] not in known:
        return error("invalid_actor", f"actor must be one of {known}.", 400)

    result = attempt_transition(rec, data["actor"], data["action"], wf)
    if result["result"] == "DENIED":
        return error(result["code"], f"Transition refused: {result['code']}.", DENIAL_HTTP[result["code"]],
                     current_status=rec["status"], action=data["action"], actor=data["actor"])
    previous, rec["status"] = rec["status"], result["to"]
    return jsonify({"application_id": app_id, "previous_status": previous, "status": rec["status"],
                    "action": data["action"], "actor": data["actor"]})
