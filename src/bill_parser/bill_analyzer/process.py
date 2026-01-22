import json
from pathlib import Path
import time

from bill_parser.common.paths import PROJECT_ROOT
from bill_parser.ocr_core.extractor import extract_text_from_image
from bill_parser.bill_analyzer.agent import process_bill_with_llm


def process_bill_file(*, file_name: str, file_bytes: bytes, mime_type: str | None = None):

    print("Starting bill processing pipeline")

    bills_dir = PROJECT_ROOT / "bills"
    bills_dir.mkdir(exist_ok=True)

    image_path = bills_dir / file_name
    result_path = image_path.with_suffix(".result.json")
    
    if result_path.exists():
        print(f"Bill already processed: {file_name}")
        print(f"Result exists at: {result_path}")
        return
    
    image_path.write_bytes(file_bytes)

    if not image_path.exists():
        print(f"Failed to save file: {image_path}")
        return
    
    file_size = image_path.stat().st_size
    if file_size == 0:
        print(f"File is empty: {image_path}")
        return
    
    print(f"Saved bill image: {image_path} (size: {file_size} bytes)")
    
    # Small delay to ensure file system sync (Windows issue)
    time.sleep(0.3)

    print("Running OCR...")
    try:
        ocr_text = extract_text_from_image(str(image_path))
    except Exception as e:
        print(f" OCR failed: {e}")
        import traceback
        traceback.print_exc()
        return

    if not ocr_text.strip():
        print("OCR returned empty text")
        print(f"Debug: Check if {image_path} is a valid image file")
 
        try:
            from PIL import Image
            img = Image.open(image_path)
            print(f"Debug: Image opened successfully - Format: {img.format}, Size: {img.size}, Mode: {img.mode}")
        except Exception as e:
            print(f"Debug: Cannot open image with PIL: {e}")
        
        return

    print(f"OCR complete - extracted {len(ocr_text)} characters")


    print("Sending OCR text to Gemini")
    
    try:

        import signal
        
        def timeout_handler(signum, frame):
            raise TimeoutError("Gemini API call timed out after 30 seconds")
        
        # Set timeout for Gemini call (only works on Unix, skip on Windows)
        try:
            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(30)  # 30 second timeout
        except AttributeError:
            pass  # Windows doesn't support SIGALRM
        
        final_output = process_bill_with_llm(ocr_text)
        
        try:
            signal.alarm(0)  # Cancel timeout
        except AttributeError:
            pass
        
        print("Gemini processing complete")

    except TimeoutError as e:
        print(f"Gemini processing timed out: {e}")
        final_output = "Error: Gemini API call timed out"
        
    except Exception as e:
        print(f"Gemini processing failed: {e}")
        import traceback
        traceback.print_exc()
        final_output = f"Error processing with Gemini: {str(e)}"

    output_path = image_path.with_suffix(".result.json")
    
    try:
        output_path.write_text(
            json.dumps(
                {
                    "file": file_name,
                    "ocr_text": ocr_text,
                    "gemini_output": final_output,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        print(f"Final result saved to: {output_path}")
    except Exception as e:
        print(f"Failed to save result: {e}")

    print("Bill processing DONE\n")