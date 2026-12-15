"""Runs API validation cases and writes validation/validation-results.csv + validation/test-log.txt.

Usage:  python tests/run_api_tests.py
Every test sends REAL requests to the app (Flask test client, no server needed). 'observed' comes from the
actual response; pass_fail is computed by comparing expected with observed. Nothing is marked PASS by hand.
"""
import csv, hashlib, json, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app import create_app

SEED = ROOT / "input" / "practice-data.csv"
EVIDENCE = []          # request/response lines for the current test


def fresh():
    return create_app().test_client()


def call(client, method, path, body=None, raw=None):
    kwargs = {}
    if body is not None:
        kwargs["json"] = body
    if raw is not None:
        kwargs["data"] = raw
        kwargs["content_type"] = "application/json"
    resp = client.open(path, method=method, **kwargs)
    data = resp.get_json(silent=True)
    sent = json.dumps(body) if body is not None else (raw if raw is not None else "")
    EVIDENCE.append(f"  REQUEST : {method} {path} {sent}".rstrip())
    text = json.dumps(data) if data is not None else ""
    EVIDENCE.append(f"  RESPONSE: {resp.status_code} {text[:300]}")
    return resp.status_code, data


def err(code, data):                                   # "422 validation_error"
    return f"{code} {data['error']['code']}"


# ---------------- test cases (each returns the OBSERVED string) ----------------
def t01():
    c = fresh(); code, d = call(c, "POST", "/applications", {"role": "owner", "reviewer_role": "recruiter"})
    a = d["application"]
    return f"{code} id={a['application_id']} status={a['status']}"

def t02():
    c = fresh(); code, d = call(c, "POST", "/applications", raw="")
    return err(code, d)

def t03():
    c = fresh(); code, d = call(c, "POST", "/applications", {"role": "hacker", "reviewer_role": "recruiter"})
    return err(code, d)

def t04():
    c = fresh(); code, d = call(c, "GET", "/applications?limit=100")
    return f"{code} count={d['count']} items={len(d['items'])}"

def t05():
    c = fresh(); code, d = call(c, "GET", "/applications?status=open")
    return f"{code} count={d['count']}"

def t06():
    c = fresh(); code, d = call(c, "GET", "/applications?status=archived")
    return err(code, d)

def t07():                                            # empty input: seed file with header only
    with tempfile.TemporaryDirectory() as dname:
        p = Path(dname) / "empty.csv"
        p.write_text("application_id,role,status,submitted_date,reviewer_role\n", encoding="utf-8")
        c = create_app(seed_path=p).test_client()
        code, d = call(c, "GET", "/applications")
    return f"{code} count={d['count']} items={len(d['items'])}"

def t08():
    c = fresh(); code, d = call(c, "GET", "/applications/APPLICATION-9999")
    return err(code, d)

def t09():
    c = fresh(); code, d = call(c, "GET", "/applications/APPLICATION-0001/status")
    return f"{code} status={d['status']} actions={'|'.join(d['allowed_actions'])}"

def t10():
    c = fresh()
    code, d = call(c, "PATCH", "/applications/APPLICATION-0001/status", {"action": "close_decision", "actor": "recruiter"})
    code2, d2 = call(c, "GET", "/applications/APPLICATION-0001/status")
    return f"{code} {d['previous_status']}->{d['status']}; then GET status={d2['status']}"

def t11():
    c = fresh(); code, d = call(c, "PATCH", "/applications/APPLICATION-0004/status", {"action": "start_review", "actor": "recruiter"})
    return err(code, d)

def t12():
    c = fresh(); code, d = call(c, "PATCH", "/applications/APPLICATION-0002/status", {"action": "close_decision", "actor": "viewer"})
    return err(code, d)

def t13():
    c = fresh(); code, d = call(c, "PATCH", "/applications/APPLICATION-0021/status", {"action": "close_decision", "actor": "recruiter"})
    return err(code, d)

def t14():
    c = fresh(); code, d = call(c, "POST", "/applications", {"application_id": "APPLICATION-0001", "role": "owner", "reviewer_role": "recruiter"})
    return err(code, d)

def t15():
    c = fresh(); code, d = call(c, "POST", "/applications", {"role": "owner", "reviewer_role": "recruiter", "status": "closed"})
    return err(code, d)

def t16():
    c = fresh(); code, d = call(c, "POST", "/applications", raw="{not valid json")
    return err(code, d)

def t17():                                            # create, then the new record must be listed and fetchable
    c = fresh()
    call(c, "POST", "/applications", {"role": "agent", "reviewer_role": "recruiter"})
    code, d = call(c, "GET", "/applications?limit=100")
    code2, d2 = call(c, "GET", "/applications/APPLICATION-0025")
    return f"{code} count={d['count']}; GET new id -> {code2}"

def t18():
    c = fresh(); code, d = call(c, "POST", "/applications", {})
    return err(code, d) + " " + str([e.split(":")[0] for e in d["error"]["details"]])

def t19():
    c = fresh(); code, d = call(c, "PATCH", "/applications/APPLICATION-0001/status", {"actor": "recruiter"})
    return err(code, d)

def t20():                                            # seed file must never be modified by the API
    before = hashlib.sha256(SEED.read_bytes()).hexdigest()
    c = fresh()
    call(c, "POST", "/applications", {"role": "owner", "reviewer_role": "recruiter"})
    call(c, "PATCH", "/applications/APPLICATION-0001/status", {"action": "close_decision", "actor": "recruiter"})
    after = hashlib.sha256(SEED.read_bytes()).hexdigest()
    return f"input_unchanged={before == after}"


CASES = [
 ("T01", "Normal input: POST /applications with only role + reviewer_role (id, status, date auto-set)", "201 id=APPLICATION-0025 status=open", t01),
 ("T02", "Missing or empty input: POST /applications with an empty body", "400 empty_body", t02),
 ("T03", "Constraint violation: POST /applications with role 'hacker' (not in allowed list)", "422 validation_error", t03),
 ("T04", "List all: GET /applications?limit=100 returns all 24 seeded records", "200 count=24 items=24", t04),
 ("T05", "List filter: GET /applications?status=open", "200 count=9", t05),
 ("T06", "Invalid filter value: GET /applications?status=archived", "400 invalid_filter", t06),
 ("T07", "Empty data: API started from a header-only CSV, GET /applications", "200 count=0 items=0", t07),
 ("T08", "Unknown id: GET /applications/APPLICATION-9999", "404 not_found", t08),
 ("T09", "Status read: GET /applications/APPLICATION-0001/status", "200 status=pending actions=close_decision|request_info|withdraw", t09),
 ("T10", "Valid status change: recruiter close_decision on APPLICATION-0001, then re-read", "200 pending->closed; then GET status=closed", t10),
 ("T11", "Invalid transition: start_review on closed APPLICATION-0004", "409 invalid_from_state", t11),
 ("T12", "Permission: viewer tries close_decision on APPLICATION-0002", "403 role_not_permitted", t12),
 ("T13", "Wrong party: recruiter acts on APPLICATION-0021 (reviewer_role=viewer)", "403 actor_not_assigned", t13),
 ("T14", "Duplicate id: POST with existing APPLICATION-0001", "409 duplicate_id", t14),
 ("T15", "New application sent with status 'closed' (must start open)", "422 invalid_initial_status", t15),
 ("T16", "Malformed JSON body on POST /applications", "400 invalid_json", t16),
 ("T17", "Create then list: new record appears in list and can be fetched", "200 count=25; GET new id -> 200", t17),
 ("T18", "Empty JSON object {}: required fields missing", "422 validation_error ['role', 'reviewer_role']", t18),
 ("T19", "PATCH status with 'action' missing", "400 missing_fields", t19),
 ("T20", "API activity never modifies input/practice-data.csv", "input_unchanged=True", t20),
]

if __name__ == "__main__":
    rows, log = [], []
    for tid, name, expected, fn in CASES:
        EVIDENCE.clear()
        observed = fn()
        ok = observed == expected
        rows.append({"test_id": tid, "test_case": name, "expected": expected, "observed": observed,
                     "pass_fail": "PASS" if ok else "FAIL", "evidence": f"test-log.txt section {tid}"})
        log.append(f"[{tid}] {name}\n  expected: {expected}\n  observed: {observed}\n  result  : {'PASS' if ok else 'FAIL'}\n"
                   + "\n".join(EVIDENCE) + "\n")
    out = ROOT / "validation"
    with open(out / "validation-results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["test_id", "test_case", "expected", "observed", "pass_fail", "evidence"])
        w.writeheader(); w.writerows(rows)
    (out / "test-log.txt").write_text("\n".join(log), encoding="utf-8")
    print("\n".join(f"{r['test_id']} {r['pass_fail']}  {r['observed']}" for r in rows))
    print(f"\n{sum(r['pass_fail'] == 'PASS' for r in rows)}/{len(rows)} passed")
