import os
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

from bill_parser.common.paths import CLIENT_SECRET_PATH, TOKEN_PATH

SCOPES = ["https://www.googleapis.com/auth/drive.readonly"]



def create_token() -> None:

    client_secret_path = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET_PATH")
    if client_secret_path:
        client_secret_path = Path(client_secret_path)
    else:
        client_secret_path = CLIENT_SECRET_PATH    

    if not client_secret_path.exists():
        raise RuntimeError(
            f"Client secret not found: {client_secret_path}\n"
            "Download an OAuth client secret JSON from Google Cloud Console and "
            "place it at that path or set GOOGLE_OAUTH_CLIENT_SECRET_PATH."
        )

    token_out = os.getenv("GOOGLE_OAUTH_TOKEN_OUTPUT_PATH")
    if token_out:
        token_out = Path(token_out)
    else:
        token_out = TOKEN_PATH

    flow = InstalledAppFlow.from_client_secrets_file(
        str(client_secret_path), SCOPES
    )
    creds = flow.run_local_server(port=0)


    token_out.write_text(creds.to_json(), encoding="utf-8")
    print(f"Wrote token to: {token_out}")


if __name__ == "__main__":
    create_token()