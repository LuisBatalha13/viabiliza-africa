import os
import sys
import traceback
from pathlib import Path
from flask import Flask, jsonify

# Add paths to sys.path
for p in [os.getcwd(), str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]:
    if p and p not in sys.path:
        sys.path.insert(0, p)

from dotenv import load_dotenv
load_dotenv(override=False)

# Top-level declarations for Vercel AST scanner
app = Flask(__name__)
handler = app

try:
    from app import create_app
    app = create_app()
    handler = app
except Exception as exc:
    import logging

    logging.exception("Failed to initialize Flask app on Vercel: %s", exc)
    is_dev = os.getenv("FLASK_ENV", "production").lower() == "development" and not os.getenv("VERCEL")

    @app.route("/", defaults={"path": ""})
    @app.route("/<path:path>")
    def catch_all_error(path=""):
        payload = {
            "error": "backend_initialization_error",
            "message": str(exc) if is_dev else "Serviço temporariamente indisponível ao inicializar.",
        }
        return jsonify(payload), 500
