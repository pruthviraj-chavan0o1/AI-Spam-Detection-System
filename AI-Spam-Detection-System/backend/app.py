
import logging
import os
from datetime import timedelta
from pathlib import Path

import joblib
from flask import Flask, jsonify, session, request
from flask_cors import CORS
from dotenv import load_dotenv


# ==================================================
# LOAD ENVIRONMENT VARIABLES
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(
    BASE_DIR / ".env",
    override=True
)


# ==================================================
# IMPORT PROJECT MODULES
# ==================================================

from config import Config
from database import DatabaseError, fetch_one
from routes.auth import auth_bp
from routes.gmail import gmail_bp


# ==================================================
# LOGGING CONFIGURATION
# ==================================================

logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s - %(levelname)s - "
        "%(name)s - %(message)s"
    )
)

logger = logging.getLogger(__name__)


# ==================================================
# CREATE FLASK APPLICATION
# ==================================================

def create_app():

    # --------------------------------------------------
    # CHECK REQUIRED CONFIGURATION
    # --------------------------------------------------

    Config.require(
        "SECRET_KEY",
        "FRONTEND_ORIGIN"
    )

    app = Flask(__name__)

    # --------------------------------------------------
    # SECRET KEY AND SESSION CONFIGURATION
    # --------------------------------------------------

    app.config.update(

        SECRET_KEY=Config.SECRET_KEY,

        SESSION_COOKIE_NAME="session",

        SESSION_COOKIE_HTTPONLY=True,
        
         SESSION_COOKIE_SECURE=False, 

        SESSION_COOKIE_SAMESITE="Lax",

        SESSION_COOKIE_DOMAIN=None,

        SESSION_COOKIE_PATH="/",

        PERMANENT_SESSION_LIFETIME=timedelta(
            minutes=Config.SESSION_LIFETIME_MINUTES
        ),

    )

    app.permanent_session_lifetime = timedelta(
        minutes=Config.SESSION_LIFETIME_MINUTES
    )

    logger.info(
        "Flask session configuration initialized"
    )

    # --------------------------------------------------
    # CORS CONFIGURATION
    # --------------------------------------------------

    allowed_origins = list(dict.fromkeys([
        Config.FRONTEND_ORIGIN.rstrip("/"),
        "http://localhost:4200",
        "http://127.0.0.1:4200",
    ]))

    CORS(
        app,

        origins=allowed_origins,

        supports_credentials=True,

        methods=[
            "GET",
            "POST",
            "PUT",
            "PATCH",
            "DELETE",
            "OPTIONS",
        ],

        allow_headers=[
            "Content-Type",
            "Authorization",
        ],

    )

    logger.info(
        "CORS configured for frontend: %s",
        allowed_origins
    )

    # --------------------------------------------------
    # REGISTER BLUEPRINTS
    # --------------------------------------------------

    app.register_blueprint(auth_bp)

    app.register_blueprint(gmail_bp)

    logger.info("Authentication routes registered")

    logger.info("Gmail routes registered")

    # --------------------------------------------------
    # REQUEST SESSION DEBUGGING
    # --------------------------------------------------

    @app.before_request
    def log_session_status():

        if request.path.startswith("/api/"):

            logger.info(
                "API Request: %s %s | Session present: %s | User ID present: %s",
                request.method,
                request.path,
                bool(session),
                "user_id" in session
            )

    # --------------------------------------------------
    # SESSION CHECK API
    # --------------------------------------------------

    @app.get("/api/check-session")
    def check_session():

        logged_in = "user_id" in session

        return jsonify({

            "success": True,

            "logged_in": logged_in,

            "user_id": session.get("user_id"),

            "session_keys": list(session.keys()),

            "message": (
                "User session found"
                if logged_in
                else "No authenticated user session found"
            )

        }), 200

    # --------------------------------------------------
    # HEALTH CHECK API
    # --------------------------------------------------

    @app.get("/health")
    def health():

        try:

            fetch_one(
                "SELECT 1 AS ok"
            )

            db_ok = True

        except DatabaseError:

            logger.exception(
                "Database health check failed"
            )

            db_ok = False

        model_present = Config.MODEL_PATH.exists()

        model_loaded = (
            app.extensions.get("spam_model") is not None
        )

        healthy = db_ok and model_loaded

        return jsonify({

            "status": (
                "healthy"
                if healthy
                else "degraded"
            ),

            "database": db_ok,

            "model_file_present": model_present,

            "model_loaded": model_loaded,

        }), 200 if healthy else 503

    # --------------------------------------------------
    # ROOT API
    # --------------------------------------------------

    @app.get("/")
    def index():

        return jsonify({

            "success": True,

            "message": (
                "AI Spam Detection System API is running"
            ),

            "health": "/health",

            "session_check": "/api/check-session",

        }), 200

    # --------------------------------------------------
    # 404 ERROR HANDLER
    # --------------------------------------------------

    @app.errorhandler(404)
    def not_found(error):

        return jsonify({

            "success": False,

            "error": "Requested resource not found"

        }), 404

    # --------------------------------------------------
    # 500 ERROR HANDLER
    # --------------------------------------------------

    @app.errorhandler(500)
    def server_error(error):

        logger.exception(
            "Unhandled Flask server error"
        )

        return jsonify({

            "success": False,

            "error": "Internal server error"

        }), 500

    # --------------------------------------------------
    # LOAD MACHINE LEARNING MODEL
    # --------------------------------------------------

    try:

        if not Config.MODEL_PATH.exists():

            raise FileNotFoundError(
                f"ML model not found: {Config.MODEL_PATH}"
            )

        model = joblib.load(
            Config.MODEL_PATH
        )

        app.extensions["spam_model"] = model

        logger.info(
            "ML model loaded successfully: %s",
            Config.MODEL_PATH
        )

    except Exception:

        app.extensions["spam_model"] = None

        logger.exception(
            "Failed to load ML model"
        )

    # --------------------------------------------------
    # OAUTH CONFIGURATION LOGGING
    # --------------------------------------------------

    logger.info(
        "Google OAuth Redirect URI: %s",
        Config.GOOGLE_REDIRECT_URI
        or "http://127.0.0.1:5000/api/gmail/callback"
    )

    logger.info(
        "Frontend Origin: %s",
        Config.FRONTEND_ORIGIN
    )

    logger.info(
        "Session Cookie Secure: %s",
        app.config["SESSION_COOKIE_SECURE"]
    )

    logger.info(
        "Session Cookie SameSite: %s",
        app.config["SESSION_COOKIE_SAMESITE"]
    )

    # --------------------------------------------------
    # RETURN FLASK APPLICATION
    # --------------------------------------------------

    logger.info(
        "AI Spam Detection System initialized successfully"
    )

    return app


# ==================================================
# INITIALIZE APPLICATION
# ==================================================

app = create_app()


# ==================================================
# RUN FLASK SERVER
# ==================================================

if __name__ == "__main__":

    app.run(

        host="127.0.0.1",

        port=5000,

        debug=False,

        use_reloader=False

    )
