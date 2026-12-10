
import base64
from html.parser import HTMLParser

from googleapiclient.discovery import build


class EmailHTMLParser(HTMLParser):
    """Convert HTML email content into readable text."""

    def __init__(self):
        super().__init__()
        self.text_parts = []
        self.skip_tags = set()

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()

        if tag in ("script", "style"):
            self.skip_tags.add(tag)

        elif tag in ("br", "p", "div", "tr"):
            self.text_parts.append("\n")

    def handle_endtag(self, tag):
        tag = tag.lower()

        if tag in ("script", "style"):
            self.skip_tags.discard(tag)

        elif tag in ("p", "div", "tr"):
            self.text_parts.append("\n")

    def handle_data(self, data):
        if not self.skip_tags:
            text = data.strip()

            if text:
                self.text_parts.append(text)

    def get_text(self):
        return "\n".join(
            part for part in self.text_parts if part.strip()
        )


def decode_body(payload):
    """Extract readable text from plain-text or HTML email parts."""

    plain_parts = []
    html_parts = []

    def process_part(part):
        mime_type = part.get("mimeType", "").lower()

        body_data = part.get(
            "body", {}
        ).get("data")

        if body_data:
            try:
                decoded = base64.urlsafe_b64decode(
                    body_data + "=" * (-len(body_data) % 4)
                ).decode(
                    "utf-8",
                    errors="replace"
                )

                if mime_type == "text/plain":
                    plain_parts.append(decoded)

                elif mime_type == "text/html":
                    html_parts.append(decoded)

            except Exception:
                pass

        for child in part.get("parts", []):
            process_part(child)

    process_part(payload)

    # Prefer plain text.
    if plain_parts:
        return "\n".join(plain_parts).strip()

    # Fall back to HTML.
    if html_parts:
        parser = EmailHTMLParser()
        parser.feed("\n".join(html_parts))
        return parser.get_text().strip()

    return ""


def get_gmail_messages(credentials, max_results=10):
    """
    Fetch a limited number of Inbox messages.

    Each email contains its ID, sender, subject, date,
    snippet and decoded body.
    """

    service = build(
        "gmail",
        "v1",
        credentials=credentials,
        cache_discovery=False
    )

    # Never fetch more than 10 messages in one scan.
    max_results = min(max(int(max_results), 1), 10)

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

        payload = details.get("payload", {})

        headers = payload.get("headers", [])

        header_map = {
            h["name"].lower(): h["value"]
            for h in headers
        }

        body = decode_body(payload)

        # Use Gmail snippet only if the decoded body is empty.
        if not body:
            body = details.get("snippet", "")

        email_list.append({

            "id": details["id"],

            "sender": header_map.get("from", "Unknown"),

            "subject": header_map.get("subject", "No Subject"),

            "date": header_map.get("date", ""),

            "snippet": details.get("snippet", ""),

            "body": body

        })

    return email_list
