import re
import html
import requests
import streamlit as st

API_URL = "http://127.0.0.1:5000"
REQUEST_TIMEOUT = 30


# ---------------------------------------------------------
# 1. PAGE CONFIGURATION
# ---------------------------------------------------------
st.set_page_config(
    page_title="AI Spam Email Detection",
    page_icon="🛡️",
    layout="wide",
)

st.title("🛡️ AI-Powered Gmail Spam Detection")
st.caption(
    "Classify Gmail messages using machine learning and prevent suspected "
    "spam from being opened inside this dashboard. Gmail messages are not modified."
)


# ---------------------------------------------------------
# 2. SESSION STATE
# ---------------------------------------------------------
if "opened_email_id" not in st.session_state:
    st.session_state.opened_email_id = None

if "mailbox" not in st.session_state:
    st.session_state.mailbox = "inbox"
if "loaded_messages" not in st.session_state:
    st.session_state.loaded_messages = []
if "next_page_token" not in st.session_state:
    st.session_state.next_page_token = None
if "loaded_mailbox" not in st.session_state:
    st.session_state.loaded_mailbox = None


# ---------------------------------------------------------
# 3. EMAIL BODY FORMATTING
# ---------------------------------------------------------
def email_body_to_readable_text(body):
    """
    Convert HTML email content into readable plain text.
    This intentionally does not render arbitrary email HTML, scripts, or styles.
    """
    if not body:
        return ""

    # Remove non-visible script/style blocks first.
    body = re.sub(r"(?is)<(script|style).*?>.*?</\1\s*>", " ", body)
    # Preserve common email line breaks and block boundaries.
    body = re.sub(r"(?i)<br\s*/?>", "\n", body)
    body = re.sub(
        r"(?i)</(p|div|tr|li|h[1-6]|blockquote|table)\s*>",
        "\n",
        body,
    )
    # Remove remaining HTML tags and decode entities such as &amp; and &nbsp;.
    body = re.sub(r"(?s)<[^>]+>", " ", body)
    body = html.unescape(body)
    # Normalize whitespace without destroying paragraphs.
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in body.splitlines()]
    return "\n".join(line for line in lines if line).strip()


# ---------------------------------------------------------
# 3. API HELPERS
# ---------------------------------------------------------
@st.cache_data(ttl=60, show_spinner=False)
def fetch_gmail_messages(mailbox="inbox", max_results=10, page_token=None):
    """Fetch one cached page of classified messages from Flask."""
    params = {"mailbox": mailbox, "maxResults": max_results}
    if page_token:
        params["pageToken"] = page_token
    response = requests.get(
        f"{API_URL}/gmail/messages",
        params=params,
        timeout=REQUEST_TIMEOUT,
    )
    response.raise_for_status()
    return response.json()


def fetch_email_details(message_id):
    """Ask Flask to re-check classification before returning email details."""
    response = requests.get(
        f"{API_URL}/gmail/messages/{message_id}",
        timeout=REQUEST_TIMEOUT,
    )
    if response.status_code == 403:
        return None, "This email was classified as spam and cannot be opened."
    response.raise_for_status()
    return response.json(), None


# ---------------------------------------------------------
# 4. BACKEND HEALTH AND GMAIL CONNECTION
# ---------------------------------------------------------
try:
    health_response = requests.get(f"{API_URL}/health", timeout=5)
    health_response.raise_for_status()
    health = health_response.json()
    if not health.get("model_loaded", False):
        st.error("The Flask backend is running, but the ML model is not loaded.")
        st.stop()
    st.success("Backend connected")
except requests.RequestException:
    st.error(
        "Cannot connect to the Flask backend. Start it in Terminal 1 using:\n\n"
        "`python backend\\app.py`"
    )
    st.stop()

# Ask the backend for messages. If OAuth is missing, show the connect link.
try:
    connection_response = requests.get(
        f"{API_URL}/gmail/messages",
        params={"mailbox": "inbox", "maxResults": 1},
        timeout=REQUEST_TIMEOUT,
    )
    if connection_response.status_code == 401:
        st.warning("Gmail is not connected. Connect your account first.")
        st.link_button("🔗 Connect Gmail", f"{API_URL}/auth/google")
        st.stop()
    if connection_response.status_code == 502:
        st.error(
            "Gmail API returned an error. Check the Flask terminal for quota "
            "or authorization details, then wait before retrying."
        )
        st.stop()
    connection_response.raise_for_status()
except requests.RequestException as exc:
    st.error(f"Could not check Gmail connection: {exc}")
    st.stop()


# ---------------------------------------------------------
# 5. MAILBOX CONTROLS
# ---------------------------------------------------------
col_mailbox, col_refresh = st.columns([3, 1])
with col_mailbox:
    mailbox_label = st.selectbox(
        "Mailbox",
        options=["Inbox", "All mail", "Spam", "Trash"],
        index=["inbox", "all", "spam", "trash"].index(st.session_state.mailbox),
        key="mailbox_selector",
    )
    st.session_state.mailbox = {
        "Inbox": "inbox",
        "All mail": "all",
        "Spam": "spam",
        "Trash": "trash",
    }[mailbox_label]

with col_refresh:
    st.write("")
    st.write("")
    if st.button("🔄 Refresh", use_container_width=True):
        fetch_gmail_messages.clear()
        st.session_state.opened_email_id = None
        st.session_state.loaded_messages = []
        st.session_state.next_page_token = None
        st.session_state.loaded_mailbox = None
        st.rerun()


# ---------------------------------------------------------
# 6. LOAD CLASSIFIED MESSAGES IN PAGES
# ---------------------------------------------------------
# Reset the visible list when the user changes mailbox.
if st.session_state.loaded_mailbox != st.session_state.mailbox:
    st.session_state.loaded_messages = []
    st.session_state.next_page_token = None
    st.session_state.loaded_mailbox = st.session_state.mailbox

# Load the first batch automatically. The backend caps each batch at 10.
if not st.session_state.loaded_messages:
    try:
        with st.spinner("Loading and classifying the first batch of emails..."):
            data = fetch_gmail_messages(
                mailbox=st.session_state.mailbox,
                max_results=10,
                page_token=None,
            )
        st.session_state.loaded_messages = data.get("messages", [])
        st.session_state.next_page_token = data.get("nextPageToken")
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        st.error(f"Could not retrieve Gmail messages (HTTP {status}).")
        st.stop()
    except requests.RequestException as exc:
        st.error(f"Could not retrieve Gmail messages: {exc}")
        st.stop()

messages = st.session_state.loaded_messages

if st.session_state.next_page_token:
    if st.button("Load more emails", type="primary"):
        try:
            with st.spinner("Loading the next batch of emails..."):
                data = fetch_gmail_messages(
                    mailbox=st.session_state.mailbox,
                    max_results=10,
                    page_token=st.session_state.next_page_token,
                )
            existing_ids = {m.get("id") for m in st.session_state.loaded_messages}
            for message in data.get("messages", []):
                if message.get("id") not in existing_ids:
                    st.session_state.loaded_messages.append(message)
            st.session_state.next_page_token = data.get("nextPageToken")
            st.rerun()
        except requests.HTTPError as exc:
            status = exc.response.status_code if exc.response is not None else "unknown"
            st.error(f"Could not retrieve the next page (HTTP {status}).")
        except requests.RequestException as exc:
            st.error(f"Could not retrieve the next page: {exc}")
else:
    st.success("All messages returned for this mailbox have been loaded.")

spam_count = sum(1 for message in messages if message.get("is_spam", False))
ham_count = len(messages) - spam_count

metric1, metric2, metric3 = st.columns(3)
metric1.metric("Emails loaded", len(messages))
metric2.metric("Suspected spam", spam_count)
metric3.metric("Non-spam", ham_count)

st.divider()
st.subheader(f"{mailbox_label} messages")


# ---------------------------------------------------------
# 7. DISPLAY MESSAGE CARDS AND OPEN ONLY HAM
# ---------------------------------------------------------
if not messages:
    st.info("No messages were returned for this mailbox.")

for message in messages:
    message_id = message.get("id")
    subject = message.get("subject") or "(No subject)"
    sender = message.get("from") or "Unknown sender"
    date = message.get("date") or "Unknown date"
    is_spam = bool(message.get("is_spam", False))
    can_open = bool(message.get("can_open", False))

    with st.container(border=True):
        title_col, status_col = st.columns([4, 1])
        with title_col:
            st.markdown(f"**{subject}**")
            st.caption(f"From: {sender} · {date}")
        with status_col:
            if is_spam:
                st.error("SPAM")
            else:
                st.success("HAM")

        if is_spam or not can_open:
            st.error(
                message.get(
                    "warning",
                    "🚨 Spam detected. Opening is disabled in this dashboard.",
                )
            )
            st.button(
                "🔒 Opening disabled",
                key=f"blocked_{message_id}",
                disabled=True,
                use_container_width=True,
            )
        elif message_id:
            if st.button(
                "📩 Open email",
                key=f"open_{message_id}",
                use_container_width=True,
            ):
                st.session_state.opened_email_id = message_id
                st.rerun()

        # Re-fetch from Flask when opened; backend reclassifies and blocks spam.
        if (
            message_id
            and st.session_state.opened_email_id == message_id
        ):
            if is_spam or not can_open:
                st.session_state.opened_email_id = None
                st.error("This email cannot be opened in the dashboard.")
            else:
                try:
                    with st.spinner("Verifying email classification..."):
                        details, read_error = fetch_email_details(message_id)

                    if read_error:
                        st.session_state.opened_email_id = None
                        st.error(read_error)
                    elif details and details.get("is_spam", False):
                        st.session_state.opened_email_id = None
                        st.error(
                            "The backend classified this email as spam. "
                            "Its content will not be shown."
                        )
                    elif details and details.get("can_open", False):
                        st.markdown("#### Email details")
                        st.write(f"**Subject:** {details.get('subject', subject)}")
                        st.write(f"**From:** {details.get('from', sender)}")
                        st.write(f"**Date:** {details.get('date', date)}")

                        body = email_body_to_readable_text(details.get("body", ""))
                        if body:
                            st.text_area(
                                "Email body",
                                value=body,
                                height=250,
                                disabled=True,
                                key=f"body_{message_id}",
                            )
                        else:
                            st.info("No readable email body was returned.")
                    else:
                        st.error("The backend did not authorize opening this email.")

                except requests.HTTPError as exc:
                    status = exc.response.status_code if exc.response is not None else "unknown"
                    if status == 403:
                        st.error(
                            "This email is classified as spam and cannot be opened."
                        )
                    else:
                        st.error(f"Could not open this email (HTTP {status}).")
                except requests.RequestException as exc:
                    st.error(f"Could not open this email: {exc}")

                if st.button(
                    "✖ Close email",
                    key=f"close_{message_id}",
                ):
                    st.session_state.opened_email_id = None
                    st.rerun()


# ---------------------------------------------------------
# 8. FOOTER
# ---------------------------------------------------------
st.divider()
st.caption(
    "This dashboard uses Gmail read-only access. It does not delete, move, "
    "mark as spam, or modify your original Gmail messages. Spam blocking "
    "applies inside this dashboard only."
)

