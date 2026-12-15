"""Application factory: builds the Flask app and loads the synthetic seed data."""
from pathlib import Path
from flask import Flask
from .store import Store
from .validation import load_schema, ROOT
from .workflow import load_workflow
from .routes import bp


def create_app(seed_path=None):
    """seed_path: CSV used to pre-load records. Defaults to input/practice-data.csv."""
    app = Flask(__name__)
    app.json.sort_keys = False                      # keep fields in our order
    schema, wf, store = load_schema(), load_workflow(), Store()
    store.load_csv(Path(seed_path) if seed_path else ROOT / "input" / "practice-data.csv", schema)
    app.config.update(SCHEMA=schema, WORKFLOW=wf, STORE=store)
    app.register_blueprint(bp)
    return app
