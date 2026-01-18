import os
import uuid

from dotenv import load_dotenv
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from bill_parser.common.paths import PROJECT_ROOT, TOKEN_PATH

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]


def create_watch(
    *,
    webhook_address: str,
) -> dict:
    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    service = build("drive", "v3", credentials=creds)

    start_page_token = service.changes().getStartPageToken().execute().get("startPageToken")
    
    body = {
        "id": str(uuid.uuid4()),
        "type": "web_hook",
        "address": webhook_address,
    }

    return (
        service.changes()
        .watch(
            pageToken=start_page_token,
            body=body,
        )
        .execute()
    )


def main():
    load_dotenv(PROJECT_ROOT / ".env")

    webhook_address = os.environ.get("DRIVE_WATCHER_WEBHOOK_URL")
    if not webhook_address:
        raise SystemExit(
            "Missing DRIVE_WATCHER_WEBHOOK_URL in environment (.env supported)"
        )

    try:    
        resp = create_watch(webhook_address=webhook_address)
        print("Watch created:", resp)
    except Exception as e:
        print("Error creating watch:", e)
        return 


if __name__ == "__main__":
    main()