import os
from pathlib import Path

from dotenv import load_dotenv


def find_project_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "pyproject.toml").is_file():
            return parent
    raise FileNotFoundError("Project root not found.")


PROJECT_ROOT = find_project_root()
SECRETS_DIR = PROJECT_ROOT / ".secrets"
STATE_DIR = PROJECT_ROOT / ".state"

ENV_FILE = PROJECT_ROOT / ".env"
ENV_EXAMPLE_FILE = PROJECT_ROOT / ".env.example"

load_dotenv(ENV_FILE)

token_path = os.getenv("GOOGLE_OAUTH_TOKEN_OUTPUT_PATH")
if token_path:
    TOKEN_PATH = Path(token_path)
else:
    TOKEN_PATH = SECRETS_DIR / "token.json"

client_secret_path = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET_PATH")
if client_secret_path:
    CLIENT_SECRET_PATH = Path(client_secret_path)
else:
    CLIENT_SECRET_PATH = SECRETS_DIR / "client_secret.json"

if __name__ == "__main__":
    print(PROJECT_ROOT)
