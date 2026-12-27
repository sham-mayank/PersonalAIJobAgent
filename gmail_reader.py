
import os
import base64

from pathlib import Path
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


BASE_DIR = Path(__file__).parent

CREDENTIALS_FILE = BASE_DIR / "credentials.json"
TOKEN_FILE = BASE_DIR / "token.json"

SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly"
]


def authenticate_gmail():

    creds = None

    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(
            str(TOKEN_FILE), SCOPES
        )

    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())

    if not creds or not creds.valid:

        flow = InstalledAppFlow.from_client_secrets_file(
            str(CREDENTIALS_FILE), SCOPES
        )

        creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    service = build("gmail", "v1", credentials=creds)

    return service


def get_job_alert_emails(service, max_results=10):

    query = (
        "newer_than:30d "
        "{job OR jobs OR career OR vacancy OR hiring OR opportunity}"
    )

    results = service.users().messages().list(
        userId="me",
        q=query,
        maxResults=max_results
    ).execute()

    messages = results.get("messages", [])

    print(f"\nFound {len(messages)} matching emails.\n")

    for message in messages:

        email_data = service.users().messages().get(
            userId="me",
            id=message["id"],
            format="full"
        ).execute()

        headers = email_data.get("payload", {}).get("headers", [])

        subject = ""
        sender = ""
        date = ""

        for header in headers:

            name = header["name"].lower()

            if name == "subject":
                subject = header["value"]

            elif name == "from":
                sender = header["value"]

            elif name == "date":
                date = header["value"]

        print("----------------------------------")
        print("From:", sender)
        print("Subject:", subject)
        print("Date:", date)
        print("Snippet:", email_data.get("snippet", ""))
        print("----------------------------------")


if __name__ == "__main__":

    if not CREDENTIALS_FILE.exists():
        raise FileNotFoundError(
            "credentials.json not found in project folder."
        )

    gmail_service = authenticate_gmail()

    print("Gmail authentication successful!")

    get_job_alert_emails(gmail_service)
