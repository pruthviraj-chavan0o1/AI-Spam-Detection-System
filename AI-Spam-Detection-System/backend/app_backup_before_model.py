
"""Flask application entry point (Phase 2 skeleton)."""

import logging

from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from database import DatabaseError, fetch_one

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def create_app() -> Flask:
    Config.require("SECRET_KEY", "FRONTEND_ORIGIN")

    app = Flask(__name__)

    # Configure CORS once for the frontend and OAuth routes.
    CORS(
        app,
        origins=[
            Config.FRONTEND_ORIGIN,
            "http://localhost:4200",
            "http://127.0.0.1:4200",
        ],
        supports_credentials=True,
    )

    @app.get("/health")
    def health():
        try:
            fetch_one("SELECT 1 AS ok")
            db_ok = True
        except DatabaseError:
            logger.exception("Database health check failed")
            db_ok = False

        model_present = Config.MODEL_PATH.exists()

        status_code = 200 if db_ok else 503

        return jsonify({
            "status": "healthy" if db_ok else "degraded",
            "database": db_ok,
            "model_file_present": model_present,
        }), status_code

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify({"error": "not_found"}), 404

    @app.errorhandler(500)
    def server_error(_error):
        logger.exception("Unhandled Flask server error")
        return jsonify({"error": "internal_error"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=Config.ENV == "development",
    )

