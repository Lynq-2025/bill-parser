from bill_parser.common.paths import PROJECT_ROOT


def process_bill_file(*, file_name: str, file_bytes: bytes, mime_type: str | None = None):
    """Process a bill file.

    `file_bytes` are the raw contents downloaded from Drive.
    For now we persist them to disk so downstream OCR/LLM code can work with a file path.
    """
    #TODO: Implement actual processing logic here.

    bills_dir = PROJECT_ROOT / "bills"
    bills_dir.mkdir(exist_ok=True)
    file_path = bills_dir / file_name
    with open(file_path, "wb") as f:
        f.write(file_bytes)
    print(f"Saved bill file to {file_path}")
    