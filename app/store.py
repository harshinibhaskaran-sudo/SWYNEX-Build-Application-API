"""Tiny in-memory 'database'. Data is lost when the server stops (documented limitation)."""
from .validation import read_csv, validate_record

FIELDS = ["application_id", "role", "status", "submitted_date", "reviewer_role"]


class Store:
    def __init__(self):
        self.items = {}      # application_id -> record dict (keeps insertion order)
        self.skipped = []    # seed rows rejected with hard errors (never silently dropped: listed here)

    def load_csv(self, path, schema):
        header, rows = read_csv(path)
        missing = [c for c in FIELDS if c not in header]
        if missing:
            raise ValueError(f"Seed file {path} is missing columns: {missing}")
        for line, row in enumerate(rows, start=2):
            rec = {k: row.get(k, "") for k in FIELDS}        # values kept exactly as in the file
            errors, _ = validate_record(rec, schema)          # non-strict: legacy dates only warn
            if errors or rec["application_id"] in self.items:
                self.skipped.append({"line": line, "errors": errors or ["duplicate application_id"]})
            else:
                self.items[rec["application_id"]] = rec

    def all(self):
        return list(self.items.values())

    def get(self, app_id):
        return self.items.get(app_id)

    def add(self, rec):
        self.items[rec["application_id"]] = rec

    def next_id(self):
        nums = [int(i.split("-")[1]) for i in self.items if i.split("-")[-1].isdigit()]
        return f"APPLICATION-{(max(nums) + 1 if nums else 1):04d}"
