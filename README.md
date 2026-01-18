# Bill Parser

This project watches your Google Drive in real time and automatically processes uploaded bills.

Each developer has to run this with **their own credentials**.
No secrets should be committed.

## What you get

- A local Flask server that receives Google Drive webhooks
- Drive changes “watch” registration (webhook subscription)
- Automatic detection of new image uploads
- Filtering by filename (must contain `bill` or `invoice`) and extension (`png/jpg/jpeg`)
- Event-driven processing (no polling)

## Repo layout (current)

```
bill-parser/
├─ src/
│  └─ bill_parser/
│     ├─ bill_analyzer/
│     ├─ drive_watcher/
│     ├─ ocr_core/
│     └─ common/
├─ scripts/
│  └─ bootstrap.py
├─ .env.example                 # template config (committed)
├─ .env                         # your local config (gitignored)
├─ .secrets/                    # local-only secrets (gitignored)
│  ├─ client_secret.json
│  └─ token.json
└─ .state/                      # local runtime state (gitignored)
   └─ page_token.txt
```

## Requirements

- Python **3.12+**
- [`uv`](https://docs.astral.sh/uv/) installed
- A publicly reachable webhook URL (using `ngrok`)
- Google Drive API enabled in a Google Cloud project
- Gemini API key

## Environment variables

Create a `.env` file in the repo root (start from `.env.example`).

Required:

- `DRIVE_WATCHER_WEBHOOK_URL` – the public URL that Google Drive will POST to (must end with `/drive-webhook`)
- `GEMINI_API_KEY` (or `GOOGLE_API_KEY`) – Gemini Developer API key used by `langchain-google-genai`

## One-time setup

### 1) Install deps

```bash
uv sync
```

### 2) Run `bootstrap.py`
Run:

```bash
uv run python scripts/bootstrap.py
```

This will:

- Create `.secrets/` and `.state/`
- Create `.env` from `.env.example`
- Verify `.secrets/client_secret.json`
- Run OAuth to create `.secrets/token.json`
- Create the Drive watch using `DRIVE_WATCHER_WEBHOOK_URL`

At this point, you should get errors from `bootstrap.py` and directions to fix them

### 3) Create a Google Cloud project + OAuth client secret

In Google Cloud Console:

1. Create a project
2. Enable **Google Drive API**
3. Configure OAuth consent screen
   - Add scope: `https://www.googleapis.com/auth/drive.readonly`
   - Add your account as a Test User
4. Create credentials: **OAuth Client ID** → **Desktop app**
5. Download the client secret JSON to `.secrets/client_secret.json`


## Start the webhook server

In one terminal:

```bash
uv run python -m bill_parser.drive_watcher.server
```

In another terminal expose it publicly (with ngrok):

```bash
ngrok http 8080
```

Copy the HTTPS URL from ngrok and append `/drive-webhook`, then put it in `.env` 


```bash
DRIVE_WATCHER_WEBHOOK_URL=https://YOUR-NGROK-URL.ngrok-free.dev/drive-webhook
```

Re-run bootstrap to register the new watch:

```bash
uv run python scripts/bootstrap.py
```

## Try it

Upload a file like:

```
atmos_bill.jpg
```

You should see logs like:

```
Image bill detected: atmos_bill.jpg
```

## Notes

- Webhook channels expire. Re-run `scripts/bootstrap.py` if events stop.
- ngrok URLs change during development—update `.env` and re-run bootstrap.
- Secrets are stored in `.secrets/` and state in `.state/`; do not commit them.
