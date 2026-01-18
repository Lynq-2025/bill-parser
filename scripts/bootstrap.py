import os

from dotenv import load_dotenv

from bill_parser.common.paths import (
    CLIENT_SECRET_PATH,
    ENV_EXAMPLE_FILE,
    ENV_FILE,
    SECRETS_DIR,
    STATE_DIR,
    TOKEN_PATH,
)
from bill_parser.drive_watcher.auth import create_token
from bill_parser.drive_watcher.create_watch import create_watch


def ensure_dirs():
    SECRETS_DIR.mkdir(exist_ok=True)
    STATE_DIR.mkdir(exist_ok=True)
    print("Ensured .secrets/ and .state/")


def ensure_env():
    if not ENV_FILE.exists():
        if not ENV_EXAMPLE_FILE.exists():
            raise RuntimeError("Missing .env.example")

        ENV_FILE.write_text(ENV_EXAMPLE_FILE.read_text())
        print("Created .env from .env.example")
        print("Edit .env with your values, then re-run this script.")
        raise SystemExit(1)


def ensure_client_secret():
    if not CLIENT_SECRET_PATH.exists():
        print("\nMissing OAuth client secret:")
        print(f"  {CLIENT_SECRET_PATH}")
        print("\nYou must:")
        print("1) Go to https://console.cloud.google.com")
        print("2) Create a project")
        print("3) Enable Google Drive API")
        print("4) Configure OAuth consent screen (External)")
        print("   - Add scope: https://www.googleapis.com/auth/drive.readonly")
        print("   - Add yourself as a Test User")
        print("5) Create OAuth Client ID → Desktop App")
        print("6) Download the JSON and save it as:")
        print(f"    {CLIENT_SECRET_PATH}\n")
        raise SystemExit(1)


def ensure_token_file():
    if not TOKEN_PATH.exists():
        print("No token.json found. Running OAuth flow...")
        create_token()
    else:
        print("token.json already exists")


def ensure_webhook_url():
    webhook_url = os.getenv("DRIVE_WATCHER_WEBHOOK_URL")
    if not webhook_url:
        print("\nMissing DRIVE_WATCHER_WEBHOOK_URL in .env")
        print("1) Run: ngrok http 8080")
        print("2) Copy the https://... URL and append /drive-webhook")
        print("3) Put it in .env as DRIVE_WATCHER_WEBHOOK_URL=...")
        print("4) Re-run this script\n")
        raise SystemExit(1)
    return webhook_url


def main():
    ensure_dirs()
    ensure_env()
    load_dotenv(ENV_FILE)
    ensure_client_secret()
    ensure_token_file()

    webhook_url = ensure_webhook_url()

    print("Creating Drive watch...")
    resp = create_watch(webhook_address=webhook_url)
    print("Watch created:", resp.get("expiration"))


if __name__ == "__main__":
    main()
