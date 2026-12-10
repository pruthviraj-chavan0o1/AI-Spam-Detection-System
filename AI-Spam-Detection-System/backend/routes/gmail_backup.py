
import json
import logging
import os
from pathlib import Path

from flask import (
    Blueprint,
    current_app,
    jsonify,
    redirect,
    request,
    session,
)

from config import Config
from database import DatabaseError, execute, fetch_one

from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from google.auth.exceptions import RefreshError

from cryptography.fernet import Fernet, InvalidToken

from gmail_service import get_gmail_messages


logger = logging.getLogger(__name__)

gmail_bp = Blueprint(
    "gmail",
    __name__,
    url_prefix="/api/gmail"
)


# ==================================================
# GOOGLE OAUTH CONFIGURATION
# ==================================================

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly"
]

BASE_DIR = Path(__file__).resolve().parent.parent

configured_client_file = (
    Config.GOOGLE_CLIENT_SECRETS_FILE
    or os.getenv("GOOGLE_CLIENT_SECRETS", "")
    or "credentials/client_secret.json"
)

CLIENT_FILE = Path(configured_client_file)

if not CLIENT_FILE.is_absolute():
    CLIENT_FILE = BASE_DIR / CLIENT_FILE

REDIRECT_URI = (
    Config.GOOGLE_REDIRECT_URI
    or "http://localhost:5000/api/gmail/callback"
).strip()

FRONTEND_URL = (
    Config.FRONTEND_ORIGIN
    or "http://localhost:4200"
).rstrip("/")


# ==================================================
# REDIRECT HELPERS
# ==================================================

def frontend_redirect(path):
    return redirect(FRONTEND_URL + path)


# ==================================================
# SESSION HELPERS
# ==================================================

def get_logged_in_user():
    return session.get("user_id")


def clear_oauth_session():
    session.pop("oauth_state", None)
    session.pop("oauth_user_id", None)
    session.pop("oauth_code_verifier", None)
    session.modified = True


def oauth_cookie_received():
    cookie_name = current_app.config.get(
        "SESSION_COOKIE_NAME",
        "session"
    )

    return bool(request.cookies.get(cookie_name))


# ==================================================
# ENCRYPTION
# ==================================================

def get_cipher():

    Config.require("TOKEN_ENCRYPTION_KEY")

    try:
        return Fernet(
            Config.TOKEN_ENCRYPTION_KEY.encode()
        )

    except Exception as error:
        raise RuntimeError(
            "Invalid TOKEN_ENCRYPTION_KEY. "
            "Generate a valid Fernet key."
        ) from error


def encrypt_credentials(credentials):

    return get_cipher().encrypt(
        credentials.to_json().encode()
    ).decode()


def decrypt_credentials(encrypted_credentials):

    try:

        decrypted = get_cipher().decrypt(
            encrypted_credentials.encode()
        )

        return json.loads(decrypted.decode())

    except (InvalidToken, ValueError):

        logger.error(
            "Stored Gmail credentials could not be decrypted."
        )

        raise RuntimeError(
            "Gmail credentials are invalid. Please reconnect Gmail."
        ) from None


# ==================================================
# GOOGLE OAUTH FLOW
# ==================================================

def create_google_flow(state=None, code_verifier=None):

    if not CLIENT_FILE.exists():

        raise FileNotFoundError(
            "Google credentials file not found. "
            "Check GOOGLE_CLIENT_SECRETS_FILE."
        )

    if not REDIRECT_URI.startswith(
        ("http://127.0.0.1:", "http://localhost:", "https://")
    ):

        raise ValueError("Invalid GOOGLE_REDIRECT_URI.")

    return Flow.from_client_secrets_file(
        str(CLIENT_FILE),
        scopes=SCOPES,
        state=state,
        redirect_uri=REDIRECT_URI,
        code_verifier=code_verifier,
        autogenerate_code_verifier=(code_verifier is None)
    )


# ==================================================
# CONNECT GMAIL
# ==================================================

@gmail_bp.route("/connect", methods=["GET"])
def connect_gmail():

    user_id = session.get("user_id")

    logger.info(
        "Gmail connect requested. User ID: %s",
        user_id
    )

    if not user_id:

        return jsonify({
            "success": False,
            "error": "Please login first."
        }), 401

    try:

        flow = create_google_flow()

        authorization_url, state = flow.authorization_url(
            access_type="offline",
            include_granted_scopes="true",
            prompt="consent"
        )

        session.permanent = True

        session["oauth_state"] = state
        session["oauth_user_id"] = user_id
        session["oauth_code_verifier"] = flow.code_verifier

        session.modified = True

        logger.info(
            "OAuth started. State and code verifier saved."
        )

        response = jsonify({
            "success": True,
            "authorization_url": authorization_url
        })

        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"

        return response, 200

    except Exception:

        logger.exception(
            "Failed to start Gmail OAuth."
        )

        return jsonify({
            "success": False,
            "error": "Could not start Gmail connection."
        }), 500


# ==================================================
# SAVE GMAIL CONNECTION
# ==================================================

def save_gmail_connection(
    user_id,
    gmail_address,
    encrypted_credentials
):

    execute(
        """
        INSERT INTO gmail_connections
        (
            user_id,
            gmail_address,
            encrypted_credentials
        )
        VALUES (%s, %s, %s)

        ON DUPLICATE KEY UPDATE
            gmail_address = VALUES(gmail_address),
            encrypted_credentials = VALUES(encrypted_credentials)
        """,
        (
            user_id,
            gmail_address,
            encrypted_credentials
        )
    )


# ==================================================
# GET USER GMAIL CREDENTIALS
# ==================================================

def get_user_credentials(user_id, allow_missing=False):

    row = fetch_one(
        """
        SELECT encrypted_credentials
        FROM gmail_connections
        WHERE user_id = %s
        """,
        (user_id,)
    )

    if not row:
        return None

    credentials_data = decrypt_credentials(
        row["encrypted_credentials"]
    )

    credentials = Credentials.from_authorized_user_info(
        credentials_data,
        SCOPES
    )

    if credentials.expired:

        if not credentials.refresh_token:

            raise RuntimeError(
                "Gmail authorization expired. Please reconnect."
            )

        try:

            credentials.refresh(Request())

            update_gmail_credentials(
                user_id,
                encrypt_credentials(credentials)
            )

        except RefreshError:

            logger.warning(
                "Gmail refresh token is invalid or revoked."
            )

            raise RuntimeError(
                "Gmail authorization expired. Please reconnect."
            ) from None

    return credentials


# ==================================================
# UPDATE GMAIL CREDENTIALS
# ==================================================

def update_gmail_credentials(
    user_id,
    encrypted_credentials
):

    execute(
        """
        UPDATE gmail_connections
        SET encrypted_credentials = %s
        WHERE user_id = %s
        """,
        (
            encrypted_credentials,
            user_id
        )
    )


# ==================================================
# GOOGLE OAUTH CALLBACK
# ==================================================

@gmail_bp.route("/callback", methods=["GET"])
def gmail_callback():

    google_error = request.args.get("error")

    if google_error:

        logger.error(
            "Google OAuth returned an error: %s",
            google_error
        )

        clear_oauth_session()

        return frontend_redirect(
            "/connection?error=google_auth_failed"
        )

    user_id = session.get("oauth_user_id")
    saved_state = session.get("oauth_state")
    saved_verifier = session.get("oauth_code_verifier")

    received_state = request.args.get("state")

    logger.info(
        "OAuth callback received. User session exists: %s",
        bool(user_id)
    )

    logger.info(
        "OAuth session cookie received: %s",
        oauth_cookie_received()
    )

    logger.info(
        "OAuth state received: %s",
        bool(received_state)
    )

    logger.info(
        "OAuth code verifier restored: %s",
        bool(saved_verifier)
    )

    if not user_id:

        clear_oauth_session()

        return frontend_redirect(
            "/login?error=session_expired"
        )

    if (
        not saved_state
        or not saved_verifier
        or not received_state
        or saved_state != received_state
    ):

        logger.error(
            "OAuth state or code verifier validation failed."
        )

        clear_oauth_session()

        return frontend_redirect(
            "/connection?error=invalid_oauth_state"
        )

    try:

        flow = create_google_flow(
            state=saved_state,
            code_verifier=saved_verifier
        )

        flow.fetch_token(
            authorization_response=request.url
        )

        credentials = flow.credentials

        existing_credentials = get_user_credentials(
            user_id,
            allow_missing=True
        )

        if not credentials.refresh_token:

            if (
                existing_credentials
                and existing_credentials.refresh_token
            ):

                credentials.refresh_token = (
                    existing_credentials.refresh_token
                )

            else:

                clear_oauth_session()

                return frontend_redirect(
                    "/connection?error=refresh_token_missing"
                )

        service = build(
            "gmail",
            "v1",
            credentials=credentials,
            cache_discovery=False
        )

        profile = (
            service.users()
            .getProfile(userId="me")
            .execute()
        )

        gmail_address = profile.get("emailAddress")

        if not gmail_address:

            raise RuntimeError(
                "Could not retrieve Gmail account address."
            )

        encrypted_credentials = encrypt_credentials(
            credentials
        )

        save_gmail_connection(
            user_id,
            gmail_address,
            encrypted_credentials
        )

        clear_oauth_session()

        logger.info(
            "Gmail account connected successfully: %s",
            gmail_address
        )

        return frontend_redirect(
            "/connection?connected=true"
        )

    except Exception:

        logger.exception(
            "Gmail OAuth callback failed."
        )

        clear_oauth_session()

        return frontend_redirect(
            "/connection?error=oauth_callback_failed"
        )


# ==================================================
# GMAIL CONNECTION STATUS
# ==================================================

@gmail_bp.route("/status", methods=["GET"])
def gmail_status():

    user_id = get_logged_in_user()

    if not user_id:

        return jsonify({
            "connected": False,
            "error": "Please login first."
        }), 401

    try:

        row = fetch_one(
            """
            SELECT gmail_address
            FROM gmail_connections
            WHERE user_id = %s
            """,
            (user_id,)
        )

        return jsonify({
            "connected": bool(row),
            "gmail": row["gmail_address"] if row else None
        }), 200

    except DatabaseError:

        logger.exception(
            "Could not check Gmail connection status."
        )

        return jsonify({
            "connected": False,
            "error": "Database unavailable."
        }), 503


# ==================================================
# SAFE EMAIL METADATA
# ==================================================

def safe_email_metadata(email):

    return {
        "id": email.get("id") or email.get("message_id"),

        "message_id": (
            email.get("message_id") or email.get("id")
        ),

        "sender": email.get("sender", ""),

        "subject": email.get("subject", "(No subject)"),

        "date": email.get("date", ""),

        "prediction": email.get(
            "prediction",
            "review_required"
        ),

        "confidence": email.get("confidence"),
    }


# ==================================================
# FETCH GMAIL EMAILS
# ==================================================

@gmail_bp.route("/emails", methods=["GET"])
def fetch_emails():

    user_id = get_logged_in_user()

    if not user_id:

        return jsonify({
            "success": False,
            "error": "Please login first."
        }), 401

    try:

        credentials = get_user_credentials(user_id)

        if not credentials:

            return jsonify({
                "success": False,
                "error": "Gmail is not connected."
            }), 400

        emails = get_gmail_messages(
            credentials,
            max_results=10
        )

        metadata = [
            safe_email_metadata(email)
            for email in emails
        ]

        return jsonify({
            "success": True,
            "total": len(metadata),
            "emails": metadata
        }), 200

    except HttpError as error:

        logger.exception("Gmail API fetch failed.")

        return handle_gmail_http_error(error)

    except Exception:

        logger.exception(
            "Failed to fetch Gmail messages."
        )

        return jsonify({
            "success": False,
            "error": "Could not fetch Gmail messages."
        }), 500


# ==================================================
# GMAIL API ERROR HANDLER
# ==================================================

def handle_gmail_http_error(error):

    error_content = error.content or b""

    if isinstance(error_content, str):
        error_content = error_content.encode()

    if (
        error.resp.status == 403
        and (
            b"rateLimitExceeded" in error_content
            or b"userRateLimitExceeded" in error_content
        )
    ):

        return jsonify({
            "success": False,
            "error": (
                "Gmail API rate limit reached. "
                "Please wait 1 minute before scanning again."
            ),
            "retry_after_seconds": 60
        }), 429

    logger.error(
        "Gmail API error. HTTP status: %s",
        error.resp.status
    )

    return jsonify({
        "success": False,
        "error": "Google Gmail API request failed."
    }), 502


# ==================================================
# SCAN INBOX FOR SPAM
# ==================================================

@gmail_bp.route("/scan", methods=["POST"])
def scan_inbox():

    user_id = get_logged_in_user()

    if not user_id:

        return jsonify({
            "success": False,
            "error": "Login required."
        }), 401

    try:

        credentials = get_user_credentials(user_id)

        if not credentials:

            return jsonify({
                "success": False,
                "error": "Connect Gmail first."
            }), 400

        from .services.classification_services import classify_email

        # Fetch maximum 10 emails per scan.
        emails = get_gmail_messages(
            credentials,
            max_results=10
        )

        results = []

        for email in emails:

            try:

                classification = classify_email(
                    email.get("subject", ""),
                    email.get("body", "")
                )

                prediction = classification.get(
                    "prediction",
                    "review_required"
                )

                confidence = classification.get("confidence")

                if prediction not in ("spam", "not_spam"):
                    prediction = "review_required"

                email_result = safe_email_metadata(email)

                email_result["prediction"] = prediction
                email_result["confidence"] = confidence

                results.append(email_result)

            except Exception:

                logger.exception(
                    "Classification failed for a message."
                )

                email_result = safe_email_metadata(email)

                email_result["prediction"] = "review_required"
                email_result["confidence"] = None

                results.append(email_result)

        spam_count = sum(
            1 for email in results
            if email["prediction"] == "spam"
        )

        not_spam_count = sum(
            1 for email in results
            if email["prediction"] == "not_spam"
        )

        review_count = sum(
            1 for email in results
            if email["prediction"] == "review_required"
        )

        return jsonify({
            "success": True,
            "total": len(results),
            "spam": spam_count,
            "not_spam": not_spam_count,
            "review_required": review_count,
            "emails": results
        }), 200

    except HttpError as error:

        logger.exception(
            "Gmail API request failed during scanning."
        )

        return handle_gmail_http_error(error)

    except Exception:

        logger.exception(
            "Email spam scanning failed."
        )

        return jsonify({
            "success": False,
            "error": "Email scanning failed."
        }), 500
