"""Beginner-friendly demo. Start the server first (python run.py), then in a SECOND terminal run:
    python examples/demo_client.py
It calls the create, list and status endpoints and prints what the API answers. Uses only the standard library."""
import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:5000"


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:           # 4xx errors still carry a JSON explanation
        return e.code, json.load(e)


def show(title, method, path, body=None):
    code, data = call(method, path, body)
    print(f"\n### {title}\n{method} {path} {body or ''}\n-> HTTP {code}\n{json.dumps(data, indent=2)[:700]}")
    return data


show("1. Health check", "GET", "/health")
show("2. List open applications (first 2)", "GET", "/applications?status=open&limit=2")
new = show("3. CREATE a new application", "POST", "/applications", {"role": "owner", "reviewer_role": "recruiter"})
new_id = new["application"]["application_id"]
show("4. Read its status", "GET", f"/applications/{new_id}/status")
show("5. Recruiter starts review (allowed)", "PATCH", f"/applications/{new_id}/status", {"action": "start_review", "actor": "recruiter"})
show("6. Viewer tries to close it (refused: 403)", "PATCH", f"/applications/{new_id}/status", {"action": "close_decision", "actor": "viewer"})
show("7. Bad create: role 'hacker' (refused: 422)", "POST", "/applications", {"role": "hacker", "reviewer_role": "recruiter"})
