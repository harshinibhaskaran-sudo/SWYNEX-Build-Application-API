"""Start the API locally:  python run.py   then open http://127.0.0.1:5000/health"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    # debug=False and host=127.0.0.1: local-only, safe for a practice project
    app.run(host="127.0.0.1", port=5000, debug=False)
