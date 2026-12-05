
import os
import json
import logging

from flask import (
    session,
    redirect,
    request,
    jsonify,
)

from google_auth_oauthlib.flow import Flow
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from googleapiclient.discovery import build

from cryptography.fernet import Fernet

from config import Config


logger = logging.getLogger(__name__)


# --------------------------------------------------
# Google OAuth Configuration
# --------------------------------------------------

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly"
]

CLIENT_FILE = os.getenv(
    "GOOGLE_CLIENT_SECRETS",
    "credentials/credentials.json"
)

REDIRECT_URI = os.getenv(
    "GOOGLE_REDIRECT_URI",
    "http://127.0.0.1:5000/api/gmail/callback"
)

FRONTEND_URL = os.getenv(
    "FRONTEND_URL",
    "http://127.0.0.1:4200"
)


# --------------------------------------------------
# Encryption
# --------------------------------------------------

def get_cipher():

    Config.require("TOKEN_ENCRYPTION_KEY")

    try:

        return Fernet(
            Config.TOKEN_ENCRYPTION_KEY.encode()
        )

    except Exception as error:

        raise RuntimeError(
            "Invalid TOKEN_ENCRYPTION_KEY"
        ) from error


def encrypt_credentials(credentials):

    cipher = get_cipher()

    encrypted = cipher.encrypt(
        credentials.to_json().encode()
    )

    return encrypted.decode()


def decrypt_credentials(encrypted_credentials):

    cipher = get_cipher()

    decrypted = cipher.decrypt(
        encrypted_credentials.encode()
    )

    return json.loads(decrypted)


# --------------------------------------------------
# Create OAuth Flow
# --------------------------------------------------

def create_oauth_flow(state=None):

    if not os.path.exists(CLIENT_FILE):

        raise FileNotFoundError(
            "Google OAuth credentials file not found: "
            + CLIENT_FILE
        )

    flow = Flow.from_client_secrets_file(
        CLIENT_FILE,
        scopes=SCOPES,
        state=state,
        redirect_uri=REDIRECT_URI
    )

    return flow


# --------------------------------------------------
# Start Gmail Authentication
# --------------------------------------------------

def start_gmail_auth():

    user_id = session.get("user_id")

    if not user_id:

        return jsonify({
            "success": False,
            "error": "Please login first."
        }), 401

    try:

        flow = create_oauth_flow()

        authorization_url, state = (
            flow.authorization_url(
                access_type="offline",
                include_granted_scopes="true",
                prompt="consent"
            )
        )

        session["oauth_state"] = state

        session["oauth_user_id"] = user_id

        session.modified = True

        return redirect(authorization_url)

    except Exception:

        logger.exception(
            "Unable to start Gmail OAuth"
        )

        return jsonify({
            "success": False,
            "error": "Unable to connect Gmail."
        }), 500


# --------------------------------------------------
# OAuth Callback
# --------------------------------------------------

def complete_gmail_auth():

    if request.args.get("error"):

        logger.error(
            "Google OAuth authorization failed"
        )

        return redirect(
            FRONTEND_URL
            + "/connection?error=google_auth_failed"
        )

    user_id = session.get("oauth_user_id")

    if not user_id:

        return redirect(
            FRONTEND_URL
            + "/login?error=session_expired"
        )

    received_state = request.args.get("state")

    saved_state = session.get("oauth_state")

    if (
        not received_state
        or not saved_state
        or received_state != saved_state
    ):

        return redirect(
            FRONTEND_URL
            + "/connection?error=invalid_oauth_state"
        )

    try:

        flow = create_oauth_flow(
            state=saved_state
        )

        flow.fetch_token(
            authorization_response=request.url
        )

        credentials = flow.credentials

        if not credentials.refresh_token:

            return redirect(
                FRONTEND_URL
                + "/connection?error=refresh_token_missing"
            )

        service = build(
            "gmail",
            "v1",
            credentials=credentials
        )

        profile = (
            service.users()
            .getProfile(userId="me")
            .execute()
        )

        gmail_address = profile.get(
            "emailAddress"
        )

        encrypted_credentials = (
            encrypt_credentials(credentials)
        )

        save_gmail_connection(
            user_id,
            gmail_address,
            encrypted_credentials
        )

        session.pop("oauth_state", None)

        session.pop("oauth_user_id", None)

        return redirect(
            FRONTEND_URL
            + "/connection?connected=true"
        )

    except Exception:

        logger.exception(
            "Gmail OAuth callback failed"
        )

        return redirect(
            FRONTEND_URL
            + "/connection?error=oauth_callback_failed"
        )


# --------------------------------------------------
# Save Gmail Connection
# --------------------------------------------------

def save_gmail_connection(
    user_id,
    gmail_address,
    encrypted_credentials
):

    from database import get_db_connection

    conn = get_db_connection()

    cursor = conn.cursor()

    cursor.execute(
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
            encrypted_credentials =
                VALUES(encrypted_credentials)
        """,
        (
            user_id,
            gmail_address,
            encrypted_credentials
        )
    )

    conn.commit()

    cursor.close()

    conn.close()


# --------------------------------------------------
# Get Gmail Credentials
# --------------------------------------------------

def get_user_credentials(user_id):

    from database import get_db_connection

    conn = get_db_connection()

    cursor = conn.cursor(
        dictionary=True
    )

    cursor.execute(
        """
        SELECT encrypted_credentials
        FROM gmail_connections
        WHERE user_id = %s
        """,
        (user_id,)
    )

    row = cursor.fetchone()

    cursor.close()

    conn.close()

    if not row:

        return None

    credentials_data = decrypt_credentials(
        row["encrypted_credentials"]
    )

    credentials = (
        Credentials.from_authorized_user_info(
            credentials_data,
            SCOPES
        )
    )

    if (
        credentials.expired
        and credentials.refresh_token
    ):

        credentials.refresh(
            Request()
        )

        encrypted_credentials = (
            encrypt_credentials(credentials)
        )

        update_gmail_credentials(
            user_id,
            encrypted_credentials
        )

    return credentials


# --------------------------------------------------
# Update Gmail Credentials
# --------------------------------------------------

def update_gmail_credentials(
    user_id,
    encrypted_credentials
):

    from database import get_db_connection

    conn = get_db_connection()

    cursor = conn.cursor()

    cursor.execute(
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

    conn.commit()

    cursor.close()

    conn.close()


# --------------------------------------------------
# Gmail Connection Status
# --------------------------------------------------

def get_gmail_connection_status(user_id):

    from database import get_db_connection

    conn = get_db_connection()

    cursor = conn.cursor(
        dictionary=True
    )

    cursor.execute(
        """
        SELECT gmail_address
        FROM gmail_connections
        WHERE user_id = %s
        """,
        (user_id,)
    )

    row = cursor.fetchone()

    cursor.close()

    conn.close()

    return {
        "connected": bool(row),
        "gmail": (
            row["gmail_address"]
            if row
            else None
        )
    }
