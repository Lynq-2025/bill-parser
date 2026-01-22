
import cv2
import pytesseract
import numpy as np
from PIL import Image

# Configuration
MIN_CONFIDENCE = 50
Y_THRESHOLD = 10


pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# Verify Tesseract is available
try:
    tesseract_version = pytesseract.get_tesseract_version()
    print(f"Tesseract version: {tesseract_version}")
except Exception as e:
    print(f"Tesseract not found or not configured properly: {e}")
    print("Please install Tesseract OCR and set the path if needed.")
    print("Download from: https://github.com/UB-Mannheim/tesseract/wiki")


def robust_imread(path: str):
    import time
    from pathlib import Path
    
    path = Path(path)
    
    max_attempts = 5
    for attempt in range(max_attempts):
        try:
            if not path.exists():
                if attempt < max_attempts - 1:
                    time.sleep(0.2)
                    continue
                raise FileNotFoundError(f"File not found: {path}")
            
            # Check if file has content
            if path.stat().st_size == 0:
                if attempt < max_attempts - 1:
                    time.sleep(0.2)
                    continue
                raise ValueError(f"File is empty: {path}")
            
            # Try to open with PIL
            img = Image.open(path).convert("RGB")
            return cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
            
        except (IOError, OSError) as e:
            if attempt < max_attempts - 1:
                time.sleep(0.2)
                continue
            raise ValueError(f"Cannot read image file {path}: {e}")
    
    raise ValueError(f"Failed to read image after {max_attempts} attempts: {path}")


class OCRExtractor:
    """Enhanced OCR extraction for invoices with colored backgrounds"""
    
    def preprocess_image(self, image):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8))
        enhanced_gray = clahe.apply(gray)
        
        return enhanced_gray, enhanced_gray, enhanced_gray
    
    def deduplicate_ocr(self, ocr_data, position_threshold=10):
        if not ocr_data:
            return []
        
        sorted_data = sorted(ocr_data, key=lambda x: x["confidence"], reverse=True)
        unique_entries = []
        
        for entry in sorted_data:
            is_duplicate = False
            
            for existing in unique_entries:
                same_text = entry["text"].lower() == existing["text"].lower()
                similar_position = (
                    abs(entry["x"] - existing["x"]) < position_threshold and
                    abs(entry["y"] - existing["y"]) < position_threshold
                )
                
                if same_text and similar_position:
                    is_duplicate = True
                    existing["confidence"] = max(existing["confidence"], entry["confidence"])
                    break
            
            if not is_duplicate:
                unique_entries.append(entry)
        
        return unique_entries
    
    def extract(self, image_path):
        """Extract OCR data from image"""
        print(f"Loading image: {image_path}")
        image = robust_imread(str(image_path))
        if image is None:
            raise ValueError(f"Could not load image: {image_path}")
        
        print(f"Image shape: {image.shape}")
        
        print("Preprocessing image...")
        processed, enhanced, thresh1 = self.preprocess_image(image)
        
        all_ocr_data = []
        
        # Multiple OCR configurations for better accuracy
        configs = [
            '--oem 3 --psm 6',
            '--oem 3 --psm 4',
            '--oem 3 --psm 11',
        ]
        
        images_to_process = [
            ("processed", processed),
            ("enhanced", enhanced),
            ("thresh1", thresh1),
        ]
        
        print("Running Tesseract OCR...")
        for img_name, img in images_to_process:
            for config_idx, config in enumerate(configs):
                try:
                    data = pytesseract.image_to_data(
                        img,
                        output_type=pytesseract.Output.DICT,
                        config=config
                    )
                    
                    count_before = len(all_ocr_data)
                    
                    for i in range(len(data["text"])):
                        text = data["text"][i].strip()
                        try:
                            conf = int(data["conf"][i])
                        except ValueError:
                            conf = -1
                        
                        if conf > 0 and text:
                            entry = {
                                "text": text,
                                "confidence": conf,
                                "x": data["left"][i],
                                "y": data["top"][i],
                                "width": data["width"][i],
                                "height": data["height"][i],
                                "source": f"{img_name}_config{config_idx+1}"
                            }
                            all_ocr_data.append(entry)
                    
                    count_after = len(all_ocr_data)
                    added = count_after - count_before
                    print(f"{img_name} config{config_idx+1}: +{added} entries")
                    
                except Exception as e:
                    print(f" {img_name} config{config_idx+1}: ERROR - {e}")
        
        print(f"Total raw OCR entries: {len(all_ocr_data)}")
        
        # Deduplicate and filter
        print("Deduplicating...")
        ocr_results = self.deduplicate_ocr(all_ocr_data)
        print(f" After deduplication: {len(ocr_results)}")
        
        print(f"Filtering by confidence (>={MIN_CONFIDENCE})...")
        ocr_results = [e for e in ocr_results if e["confidence"] >= MIN_CONFIDENCE]
        print(f"After confidence filter: {len(ocr_results)}")
        
        ocr_results = sorted(ocr_results, key=lambda x: (x["y"], x["x"]))
        
        if ocr_results:
            print(f"OCR successful: {len(ocr_results)} text entries found")
        else:
            print("No OCR results after filtering!")
        
        return ocr_results


class OCRPreprocessor:
    """Preprocess and structure OCR data into rows"""
    
    def parse_ocr_data(self, ocr_results):
        """Filter OCR entries by confidence"""
        return [entry for entry in ocr_results if entry["confidence"] >= MIN_CONFIDENCE]
    
    def group_rows_by_y(self, ocr_rows):
        """Group OCR results by Y position to form logical rows"""
        if not ocr_rows:
            return []
        
        ocr_rows = sorted(ocr_rows, key=lambda r: r["y"])
        grouped = []
        
        for r in ocr_rows:
            placed = False
            for g in grouped:
                if abs(g["y_avg"] - r["y"]) <= Y_THRESHOLD:
                    g["cells"].append(r)
                    g["y_avg"] = sum(c["y"] for c in g["cells"]) / len(g["cells"])
                    placed = True
                    break
            
            if not placed:
                grouped.append({
                    "y_avg": r["y"],
                    "cells": [r]
                })
        
        for g in grouped:
            g["cells"] = sorted(g["cells"], key=lambda c: c["x"])
        
        return grouped
    
    def normalize_rows(self, grouped_rows):
        """Create structured output with merged cells"""
        structured_rows = []
        
        for idx, g in enumerate(grouped_rows, start=1):
            merged_cells = []
            temp_text = ""
            temp_x = None
            temp_conf = []
            
            for i, cell in enumerate(g["cells"]):
                if i == 0:
                    temp_text = cell["text"]
                    temp_x = cell["x"]
                    temp_conf = [cell["confidence"]]
                else:
                    prev_cell = g["cells"][i-1]
                    if cell["x"] - (prev_cell["x"] + prev_cell["width"]) < 15:
                        temp_text += " " + cell["text"]
                        temp_conf.append(cell["confidence"])
                    else:
                        merged_cells.append({
                            "text": temp_text,
                            "x": temp_x,
                            "confidence": sum(temp_conf) // len(temp_conf)
                        })
                        temp_text = cell["text"]
                        temp_x = cell["x"]
                        temp_conf = [cell["confidence"]]
            
            if temp_text:
                merged_cells.append({
                    "text": temp_text,
                    "x": temp_x,
                    "confidence": sum(temp_conf) // len(temp_conf)
                })
            
            structured_rows.append({
                "row_id": idx,
                "y": int(g["y_avg"]),
                "cells": merged_cells
            })
        
        return structured_rows
    
    def create_formatted_output(self, structured_rows):
        """Create JSON and text format for LLM"""
        json_output = {
            "rows": structured_rows,
            "total_rows": len(structured_rows)
        }
        
        text_lines = []
        for row in structured_rows:
            line_parts = []
            for cell in row["cells"]:
                conf_marker = "✓" if cell["confidence"] > 80 else "~" if cell["confidence"] > 60 else "?"
                line_parts.append(f"{cell['text']}{conf_marker}")
            text_lines.append(" | ".join(line_parts))
        
        text_output = "\n".join(text_lines)
        
        return json_output, text_output
    
    def process(self, ocr_results):
        """Process OCR results into structured format"""
        ocr_rows = self.parse_ocr_data(ocr_results)
        grouped = self.group_rows_by_y(ocr_rows)
        structured_rows = self.normalize_rows(grouped)
        return self.create_formatted_output(structured_rows)


def extract_text_from_image(image_path: str) -> str:
    extractor = OCRExtractor()
    ocr_results = extractor.extract(image_path)
    
    preprocessor = OCRPreprocessor()
    _, text_output = preprocessor.process(ocr_results)
    
    return text_output