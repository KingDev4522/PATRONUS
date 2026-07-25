import fitz  # PyMuPDF
import hashlib
import os
import tempfile
import cv2
import numpy as np
from backend.config import settings

def extract_text_layers(file_path: str) -> list[dict]:
    """
    Extracts visible text from each page of a PDF.
    Returns a list of dicts with page_number and text.
    """
    doc = fitz.open(file_path)
    pages = []
    for i, page in enumerate(doc):
        if i >= settings.DOC_MAX_PAGES:
            break
        text = page.get_text("text")
        pages.append({
            "page_number": i + 1,
            "text": text.strip()
        })
    doc.close()
    return pages

def extract_embedded_images(file_path: str, temp_dir: str) -> list[dict]:
    """
    Extracts all embedded images from a PDF that exceed the minimum size threshold.
    Saves them to temp_dir and returns metadata.
    """
    doc = fitz.open(file_path)
    assets = []
    asset_index = 0
    
    for page_num, page in enumerate(doc):
        if page_num >= settings.DOC_MAX_PAGES:
            break
        image_list = page.get_images(full=True)
        
        for img_info in image_list:
            xref = img_info[0]
            try:
                base_image = doc.extract_image(xref)
                if not base_image:
                    continue
                    
                img_bytes = base_image["image"]
                w = base_image.get("width", 0)
                h = base_image.get("height", 0)
                ext = base_image.get("ext", "png")
                
                # Skip tiny images (icons, bullets, etc.)
                if w < settings.DOC_MIN_ASSET_SIZE_PX or h < settings.DOC_MIN_ASSET_SIZE_PX:
                    continue
                
                img_path = os.path.join(temp_dir, f"asset_{asset_index}.{ext}")
                with open(img_path, "wb") as f:
                    f.write(img_bytes)
                
                assets.append({
                    "asset_index": asset_index,
                    "page_number": page_num + 1,
                    "width": w,
                    "height": h,
                    "path": img_path
                })
                asset_index += 1
            except Exception:
                continue
    
    doc.close()
    return assets

def render_pages_to_png(file_path: str, temp_dir: str, max_pages: int = None) -> list[str]:
    """
    Renders each PDF page and heavily compresses it into a JPEG (Track B optimization).
    Returns list of file paths.
    """
    if max_pages is None:
        max_pages = settings.DOC_MAX_PAGES
        
    doc = fitz.open(file_path)
    paths = []
    
    for i, page in enumerate(doc):
        if i >= max_pages:
            break
        
        # Downscale matrix to drastically reduce token payload (approx 800px width limit)
        zoom_matrix = fitz.Matrix(1.0, 1.0) 
        pix = page.get_pixmap(matrix=zoom_matrix, alpha=False)
        
        # Convert to OpenCV format for aggressive JPEG compression
        img_data = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
        
        # Encode as JPEG with 60% quality to bypass payload limits
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 60]
        success, encoded_img = cv2.imencode('.jpg', img_data, encode_param)
        
        if success:
            # We must save it to disk because gemini client uploads via client.files.upload
            jpg_path = os.path.join(temp_dir, f"page_{i+1}.jpg")
            with open(jpg_path, "wb") as f:
                f.write(encoded_img.tobytes())
            paths.append(jpg_path)
    
    doc.close()
    return paths

def extract_docx_text_and_images(file_path: str, temp_dir: str) -> tuple[list[dict], list[dict]]:
    """
    Extracts text paragraphs and embedded images from a .docx file.
    Returns (text_pages, assets).
    """
    from docx import Document
    
    doc = Document(file_path)
    
    # Extract text as a single "page" (DOCX has no real page concept)
    full_text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
    text_pages = [{"page_number": 1, "text": full_text}]
    
    # Extract embedded images
    assets = []
    asset_index = 0
    for rel in doc.part.rels.values():
        if "image" in rel.reltype:
            try:
                img_data = rel.target_part.blob
                ext = rel.target_ref.split(".")[-1] if "." in rel.target_ref else "png"
                img_path = os.path.join(temp_dir, f"docx_asset_{asset_index}.{ext}")
                with open(img_path, "wb") as f:
                    f.write(img_data)
                
                # Read dimensions
                img = cv2.imread(img_path)
                if img is not None:
                    h, w = img.shape[:2]
                    if w >= settings.DOC_MIN_ASSET_SIZE_PX and h >= settings.DOC_MIN_ASSET_SIZE_PX:
                        assets.append({
                            "asset_index": asset_index,
                            "page_number": 1,
                            "width": w,
                            "height": h,
                            "path": img_path
                        })
                        asset_index += 1
            except Exception:
                continue
    
    return text_pages, assets

def compute_text_layer_hash(text: str) -> str:
    """SHA-256 hash of the combined extracted text for integrity fingerprinting."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def build_document_text_matrix(text_pages: list[dict], asset_checks: list[dict]) -> str:
    """
    Builds a structured text payload of the document's forensic data
    for Gemini text-based analysis.
    """
    lines = ["--- DOCUMENT FORENSIC DATA MATRIX ---"]
    lines.append(f"[DOCUMENT STRUCTURE]")
    lines.append(f"- Total Pages Analyzed: {len(text_pages)}")
    lines.append(f"- Total Embedded Assets: {len(asset_checks)}")
    
    pasted_count = sum(1 for a in asset_checks if a.get("is_pasted"))
    lines.append(f"- Digitally Pasted Assets (DCT > {settings.DOC_DCT_PASTE_THRESHOLD}): {pasted_count}")
    lines.append("")
    
    if asset_checks:
        lines.append("[EMBEDDED ASSET DCT ANALYSIS]")
        for ac in asset_checks:
            status = "PASTED" if ac.get("is_pasted") else "CLEAN"
            lines.append(f"- Asset #{ac['asset_index']} (Page {ac['page_number']}, {ac['width']}x{ac['height']}px): DCT={ac['dct_score']:.4f} [{status}]")
        lines.append("")
    
    lines.append("[EXTRACTED TEXT CONTENT]")
    for tp in text_pages[:5]:  # Limit to first 5 pages of text to avoid token overflow
        text_preview = tp["text"][:2000] if tp["text"] else "(empty page)"
        lines.append(f"--- Page {tp['page_number']} ---")
        lines.append(text_preview)
        lines.append("")
    
    lines.append("---------------------------------------")
    return "\n".join(lines)
