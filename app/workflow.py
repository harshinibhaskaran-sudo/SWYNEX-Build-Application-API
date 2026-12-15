"""Workflow engine reused from Task 1: decides if a status transition is allowed."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_workflow(path=None):
    path = Path(path) if path else ROOT / "workflow" / "workflow.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def allowed_actions(record, wf):
    return sorted({t["action"] for t in wf["transitions"] if t["from"] == record["status"]})


def next_states(record, wf):
    return sorted({t["to"] for t in wf["transitions"] if t["from"] == record["status"]})


def attempt_transition(record, actor, action, wf):
    """Returns {"result": "ALLOWED"|"DENIED", "code": ..., "from": ..., "to": ...}.
    Checks: 1) action exists from current state, 2) actor role permitted, 3) actor is the party on the record."""
    state = record["status"]
    matching = [t for t in wf["transitions"] if t["action"] == action]
    if not matching:
        return {"result": "DENIED", "code": "unknown_action", "from": state, "to": None}
    candidates = [t for t in matching if t["from"] == state]
    if not candidates:
        return {"result": "DENIED", "code": "invalid_from_state", "from": state, "to": None}
    t = candidates[0]
    if actor not in t["allowed_actors"]:
        return {"result": "DENIED", "code": "role_not_permitted", "from": state, "to": t["to"]}
    assigned = record["role"] if actor in wf["candidate_side_roles"] else record["reviewer_role"]
    if actor != assigned:
        return {"result": "DENIED", "code": "actor_not_assigned", "from": state, "to": t["to"]}
    return {"result": "ALLOWED", "code": "ok", "from": state, "to": t["to"]}
