
import base64
from googleapiclient.discovery import build


def decode_body(payload):
    """Extract readable text from a Gmail message."""

    body = ""

    if payload.get("mimeType") == "text/plain":
        data = payload.get("body", {}).get("data")
        if data:
            body = base64.urlsafe_b64decode(
                data + "=" * (-len(data) % 4)
            ).decode("utf-8", errors="replace")

    for part in payload.get("parts", []):
        body += "\n" + decode_body(part)

    return body


def get_gmail_messages(credentials, max_results=50):
    service = build("gmail", "v1", credentials=credentials)

    response = service.users().messages().list(
        userId="me",
        labelIds=["INBOX"],
        maxResults=max_results
    ).execute()

    messages = response.get("messages", [])
    email_list = []

    for message in messages:
        details = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="full"
        ).execute()

        headers = details.get("payload", {}).get("headers", [])

        header_map = {
            h["name"].lower(): h["value"]
            for h in headers
        }

        email_list.append({
            "id": details["id"],
            "sender": header_map.get("from", "Unknown"),
            "subject": header_map.get("subject", "No Subject"),
            "date": header_map.get("date", ""),
            "snippet": details.get("snippet", ""),
            "body": decode_body(details.get("payload", {}))
        })

    return email_list
