import io
import time
from pathlib import Path

import flask
from flask import Flask, abort, current_app
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload

from bill_parser.bill_analyzer.process import process_bill_file
from bill_parser.common.paths import STATE_DIR, TOKEN_PATH

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]

STATE_DIR.mkdir(exist_ok=True)
PAGE_TOKEN_PATH = STATE_DIR / "page_token.txt"
PROCESSED_FILES_PATH = STATE_DIR / "processed_files.txt"


def load_page_token():
    try:
        with open(PAGE_TOKEN_PATH) as f:
            return f.read().strip()
    except FileNotFoundError:
        return None


def save_page_token(token: str):
    with open(PAGE_TOKEN_PATH, "w") as f:
        f.write(token)


def load_processed_files() -> set[str]:
    """Load set of already processed file IDs with timestamps."""
    try:
        with open(PROCESSED_FILES_PATH) as f:
            processed = {}
            for line in f:
                parts = line.strip().split(",")
                if len(parts) == 2:
                    file_id, timestamp = parts
                    processed[file_id] = float(timestamp)
            return processed
    except FileNotFoundError:
        return {}


def save_processed_file(file_id: str):
    """Add file ID to processed list with current timestamp."""
    processed = load_processed_files()
    
    # Clean old entries (older than 1 hour)
    current_time = time.time()
    processed = {
        fid: ts for fid, ts in processed.items() 
        if current_time - ts < 3600
    }
    
    # Add new file
    processed[file_id] = current_time
    
    with open(PROCESSED_FILES_PATH, "w") as f:
        for file_id, timestamp in processed.items():
            f.write(f"{file_id},{timestamp}\n")


def is_file_processed(file_id: str) -> bool:
    """Check if file was recently processed (within last hour)."""
    processed = load_processed_files()
    if file_id not in processed:
        return False
    
    current_time = time.time()
    return current_time - processed[file_id] < 3600


def download_file_bytes(service, file_id: str) -> bytes:
    """Download file contents from Drive.

    This app only processes images. Non-image Google Workspace files are skipped.
    """
    request = service.files().get_media(fileId=file_id)

    buffer = io.BytesIO()
    downloader = MediaIoBaseDownload(buffer, request)
    done = False
    while not done:
        _, done = downloader.next_chunk()
    return buffer.getvalue()


def handle_drive_changes(service, page_token):
    resp = (
        service.changes()
        .list(
            pageToken=page_token,
            fields="newStartPageToken, changes(fileId, file(name, mimeType))",
        )
        .execute()
    )

    for change in resp.get("changes", []):
        file = change.get("file")
        if not file:
            continue

        file_id = change["fileId"]
        mime_type = file.get("mimeType")
        filename = file["name"]
        
        if is_file_processed(file_id):
            print(f"⏭️  Skipping already processed file: {filename}")
            continue

        # Filter for bill images
        lower_name = filename.lower()
        allowed_ext = (".png", ".jpg", ".jpeg")
        is_allowed_ext = any(lower_name.endswith(ext) for ext in allowed_ext)
        has_bill_name = "bill" in lower_name or "invoice" in lower_name
        
        if not (is_allowed_ext and has_bill_name):
            continue

        print(f"📄 New bill detected: {filename}")

        try:
            file_bytes = download_file_bytes(service, file_id)
            process_bill_file(file_name=filename, file_bytes=file_bytes, mime_type=mime_type)
            
            # Mark as processed
            save_processed_file(file_id)
            
        except Exception as e:
            print(f" Error processing {filename}: {e}")
            import traceback
            traceback.print_exc()
        
    return resp.get("newStartPageToken", page_token)


def create_app():
    app = Flask(__name__)

    creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
    app.extensions["drive_watcher"] = {
        "drive_service": build("drive", "v3", credentials=creds),
    }

    @app.route("/drive-webhook", methods=["POST"])
    def drive_webhook():
        channel_id = flask.request.headers.get("X-Goog-Channel-ID")
        if not channel_id:
            abort(400)

        try:
            ext = current_app.extensions["drive_watcher"] 
            service = ext["drive_service"]

            page_token = load_page_token()
            if not page_token:
                page_token = service.changes().getStartPageToken().execute()["startPageToken"]
                save_page_token(page_token)

            new_token = handle_drive_changes(service, page_token)
            save_page_token(new_token)
            
        except Exception as e:
            current_app.logger.exception(f"Error handling Drive changes: {e}")
        
        return "", 200

    return app


if __name__ == "__main__":
    app = create_app()
    print(" Bill Parser Server Starting...")
    print(" Watching for bills in Google Drive")
    print("Webhook endpoint: http://localhost:8080/drive-webhook")
    app.run(port=8080)