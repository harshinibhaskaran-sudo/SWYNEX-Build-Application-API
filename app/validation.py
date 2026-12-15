"""Record validation against schema/record.schema.json. Never changes a record."""
import csv, json, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_schema(path=None):
    path = Path(path) if path else ROOT / "schema" / "record.schema.json"
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def validate_record(rec, schema, strict=False):
    """Return (errors, warnings).
    strict=False: schema severities apply (used for the legacy practice file, where dates are placeholders).
    strict=True : warnings are treated as errors (used for NEW records sent to POST /applications)."""
    errors, warnings = [], []
    for field, rule in schema["properties"].items():
        bucket = errors if (strict or rule.get("x-severity", "error") == "error") else warnings
        value = rec.get(field)
        if value is None or (isinstance(value, str) and value.strip() == ""):
            errors.append(f"{field}: missing or empty")
            continue
        if not isinstance(value, str):
            errors.append(f"{field}: must be text")
            continue
        if "enum" in rule and value not in rule["enum"]:
            bucket.append(f"{field}: '{value}' not in {rule['enum']}")
        if "pattern" in rule and not re.match(rule["pattern"], value):
            bucket.append(f"{field}: '{value}' does not match {rule['pattern']}")
    return errors, warnings


def read_csv(path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        return reader.fieldnames or [], list(reader)
