import fitz  # PyMuPDF for high-speed rasterization
import tempfile
import base64
import os
import logging

# Suppress harmless HuggingFace config warnings to keep the demo terminal pristine
logging.getLogger("transformers").setLevel(logging.ERROR)
import time
import json
import tempfile
import shutil
import asyncio
from google import genai
from google.genai import types
from docx2pdf import convert
from datetime import datetime, timezone
from backend.utils.db import get_db_connection
from backend.utils.gemini_client import analyze_document_with_gemini, extract_gemini_json, analyze_text_with_gemini, MODELS
from backend.utils.emit_log import emit_log, emit_ws_message, cancel_events
from backend.config import settings
from backend.ml.doc_forensics_engine import (
    extract_text_layers,
    extract_embedded_images,
    render_pages_to_png,
    extract_docx_text_and_images,
    compute_text_layer_hash,
    build_document_text_matrix
)
from backend.ml.dct_extractor import extract_dct_frequency_grid
from backend.ml.mod3_pipeline import normalize_perplexity, normalize_burstiness

# Cross-pollinate Module 3 text analytics engines into Module 5
from backend.ml.perplexity_engine import compute_perplexity, get_distilgpt2_model, get_tokenizer
from backend.ml.burstiness_engine import compute_burstiness
from backend.utils.vram_manager import gpu_lock, load_model, unload_all

PROMPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'prompts')

def load_prompt(filename: str) -> str:
    path = os.path.join(PROMPTS_DIR, filename)
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

async def track_a_local(job_id: str, file_path: str, is_pdf: bool, is_docx: bool, temp_dir: str):
    await emit_log(job_id, "SYSTEM", "[Track A] Starting local binary forensics...", color="yellow")

    text_pages = []
    assets = []
    ela_anomalies = []
    ela_heatmap_paths = []
    UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "uploads")
    os.makedirs(UPLOAD_DIR, exist_ok=True)

    if is_pdf:
        await emit_log(job_id, "SYSTEM", "[Track A] Extracting text layers from PDF...", color="gray")
        text_pages = extract_text_layers(file_path)
        await emit_log(job_id, "SYSTEM", f"[Track A] Extracted text from {len(text_pages)} pages.", color="gray")

        await emit_log(job_id, "SYSTEM", "[Track A] Extracting embedded images...", color="gray")
        assets = extract_embedded_images(file_path, temp_dir)
        
        # ELA ENGINE
        await emit_log(job_id, "SYSTEM", "[Track A] Running Full-Page Canvas ELA...", color="yellow")
        import fitz
        import cv2
        import numpy as np
        pdf_document = fitz.open(file_path)
        for page_num, page in enumerate(pdf_document):
            if page_num >= settings.DOC_MAX_PAGES:
                break
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
            img_data = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
            
            if pix.n == 4:
                img_data = cv2.cvtColor(img_data, cv2.COLOR_RGBA2RGB)
            elif pix.n == 1:
                img_data = cv2.cvtColor(img_data, cv2.COLOR_GRAY2RGB)
            else:
                img_data = cv2.cvtColor(img_data, cv2.COLOR_RGB2BGR)
                
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 95]
            _, encimg = cv2.imencode('.jpg', img_data, encode_param)
            decimg = cv2.imdecode(encimg, 1)
            
            diff = cv2.absdiff(img_data, decimg)
            diff_scaled = diff.astype(np.float32) * 10.0
            diff_scaled = np.clip(diff_scaled, 0, 255).astype(np.uint8)
            
            gray_diff = cv2.cvtColor(diff_scaled, cv2.COLOR_BGR2GRAY)
            _, thresh = cv2.threshold(gray_diff, 50, 255, cv2.THRESH_BINARY)
            contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            for cnt in contours:
                if cv2.contourArea(cnt) > 100:
                    x, y, w, h = cv2.boundingRect(cnt)
                    intensity = float(np.mean(gray_diff[y:y+h, x:x+w]))
                    if intensity > 10.0:
                        ela_anomalies.append({
                            "page": page_num + 1,
                            "box": [x, y, w, h],
                            "intensity": intensity
                        })
                        cv2.rectangle(diff_scaled, (x, y), (x+w, y+h), (0, 0, 255), 2)
            
            heatmap_path = os.path.join(UPLOAD_DIR, f"ela_{job_id}_p{page_num}.png")
            cv2.imwrite(heatmap_path, diff_scaled)
            ela_heatmap_paths.append(f"/data/uploads/ela_{job_id}_p{page_num}.png")
        pdf_document.close()
    elif is_docx:
        await emit_log(job_id, "SYSTEM", "[Track A] Parsing DOCX structure...", color="gray")
        text_pages, assets = extract_docx_text_and_images(file_path, temp_dir)
        await emit_log(job_id, "SYSTEM", f"[Track A] Extracted {len(text_pages)} text blocks, {len(assets)} embedded assets.", color="gray")

        # Local XML Forensic Scan (Defense-in-Depth)
        from backend.ml.docx_parser import extract_docx_with_forensics
        docx_forensics = extract_docx_with_forensics(file_path)
        if docx_forensics["local_ui_threat"] > 0:
            await emit_log(job_id, "ALERT", "[Track A] Defense-in-Depth XML Scanner flagged anomalies!", color="red")

    # Compute text hash
    combined_text = "\n".join([tp["text"] for tp in text_pages])
    text_hash = compute_text_layer_hash(combined_text) if combined_text.strip() else ""

    if len(combined_text.split()) >= 20:
        await emit_log(job_id, "SYSTEM", "[Track A] Engaging Local NLP Engine...", color="yellow")
        async with gpu_lock:
            await unload_all(job_id)
            model = await load_model("distilgpt2", get_distilgpt2_model, job_id)
            tokenizer = get_tokenizer()
            nlp_perp = await asyncio.to_thread(compute_perplexity, combined_text, model, tokenizer, "cuda")
            await unload_all(job_id)
        nlp_burst = compute_burstiness(combined_text)

    # Run DCT on each embedded asset
    await emit_log(job_id, "SYSTEM", "[Track A] Running 2D-DCT frequency analysis on embedded assets...", color="yellow")
    asset_checks = []
    pasted_count = 0

    for asset in assets:
        try:
            dct_result = extract_dct_frequency_grid(asset["path"])
            dct_score = float(dct_result["overall_score"])
            is_pasted = dct_score > settings.DOC_DCT_PASTE_THRESHOLD

            if is_pasted:
                pasted_count += 1
                await emit_log(job_id, "ALERT", f"[Track A] Asset #{asset['asset_index']} (Page {asset['page_number']}): DCT={dct_score:.4f} — DIGITALLY PASTED", color="red")
            else:
                await emit_log(job_id, "SYSTEM", f"[Track A] Asset #{asset['asset_index']} (Page {asset['page_number']}): DCT={dct_score:.4f} — CLEAN", color="green")

            asset_checks.append({
                "asset_index": asset["asset_index"],
                "page_number": asset["page_number"],
                "width": asset["width"],
                "height": asset["height"],
                "dct_score": dct_score,
                "is_pasted": is_pasted
            })
        except Exception as e:
            await emit_log(job_id, "WARN", f"[Track A] DCT failed on asset #{asset['asset_index']}: {str(e)}", color="yellow")

    docx_threat = docx_forensics["local_ui_threat"] if 'docx_forensics' in locals() else 0.0
    docx_flags = docx_forensics["forensic_flags"] if 'docx_forensics' in locals() else []

    # Convert Track A into a Raw Data Dossier
    local_evidence_dossier = {
        "dct_tampered_assets": pasted_count,
        "dct_total_assets": len(asset_checks),
        "ela_anomaly_count": len(ela_anomalies),
        "ela_anomalies": ela_anomalies, # List of [x,y,w,h] boxes
        "nlp_perplexity_score": nlp_perp.get("perplexity", 50.0) if 'nlp_perp' in locals() else 50.0,
        "nlp_burstiness_score": nlp_burst.get("burstiness", 0.0) if 'nlp_burst' in locals() else 0.0,
        "docx_ui_threat": docx_threat,
        "docx_forensic_flags": docx_flags
    }
    return local_evidence_dossier, text_pages, asset_checks, text_hash, ela_heatmap_paths

async def run_module5_pipeline(job_id: str, file_path: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    temp_dir = tempfile.mkdtemp(prefix="patronus_doc_")

    try:
        # [STABILIZATION BUFFER] 
        # Pause execution for 600ms to guarantee the frontend React client 
        # has enough time to establish the WebSocket connection before Track A broadcasts.
        await asyncio.sleep(0.6)
        
        # 1. Update job status
        cursor.execute("UPDATE jobs SET status = 'RUNNING' WHERE id = ?", (job_id,))
        conn.commit()
        await emit_log(job_id, "SYSTEM", "[STATUS: RUNNING] Module 5: Document Forensics initialized.", color="cyan")

        # Fetch actual SHA-256 hash from the database
        cursor.execute("SELECT file_hash FROM jobs WHERE id = ?", (job_id,))
        row = cursor.fetchone()
        file_hash = row["file_hash"] if row else "UNKNOWN_HASH"

        is_pdf = file_path.lower().endswith('.pdf')
        is_docx = file_path.lower().endswith('.docx')
        file_type = "PDF" if is_pdf else "DOCX"

        await emit_log(job_id, "SYSTEM", f"Detected file type: {file_type}", color="gray")

        # ============================
        # TRACK A: Local Binary Forensics
        # ============================
        local_evidence_dossier, text_pages, asset_checks, text_hash, ela_heatmap_paths = await track_a_local(job_id, file_path, is_pdf, is_docx, temp_dir)
        page_count = len(text_pages)

        # ============================
        # TRACK B: Cloud Semantic Audit
        # ============================
        await emit_log(job_id, "SYSTEM", "[Track B] Starting Gemini semantic audit...", color="cyan")

        # --- TRACK B: CLOUD SEMANTIC & LAYOUT INSPECTION (NATIVE PDF) ---
        track_b_score = 0.50
        track_b_reasoning = "No structural or semantic layout anomalies flagged."
        layout_anomalies_list = []
        gemini_uploaded_file = None
        temp_pdf_path = None
        document_previews = []

        try:
            # 2. Standardize Input to PDF
            if file_type.lower() == 'pdf':
                target_pdf_path = file_path
            elif file_type.lower() == 'docx':
                temp_dir_pdf = tempfile.gettempdir()
                target_pdf_path = os.path.join(temp_dir_pdf, f"temp_converted_{os.path.basename(file_path)}.pdf")
                convert(file_path, target_pdf_path)
                temp_pdf_path = target_pdf_path
            else:
                raise ValueError("Unsupported file type for Track B Native PDF processing.")

            # 4. Load the Module 5 Track B Prompt
            prompt_path = os.path.join("prompts", "mod5_track_b_gemini.txt")
            if not os.path.exists(prompt_path):
                prompt_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "prompts", "mod5_track_b_gemini.txt")

            with open(prompt_path, "r", encoding="utf-8") as f:
                gemini_prompt = f.read()

            # --- START NEW INLINE RESILIENCE ARCHITECTURE ---
            
            # PHASE 1: Rasterize PDF Locally (Executes ONCE to save CPU/RAM)
            temp_image_paths = []
            doc = fitz.open(target_pdf_path)
            zoom_matrix = fitz.Matrix(2.0, 2.0)
            
            for page_num in range(len(doc)):
                page = doc.load_page(page_num)
                pix = page.get_pixmap(matrix=zoom_matrix, alpha=False)
                
                with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as temp_img:
                    temp_image_paths.append(temp_img.name)
                
                pix.save(temp_image_paths[-1])
            doc.close()

            # PHASE 2: Nested Key Rotation & Transient Error Retry Loop
            api_keys = [key.strip() for key in settings.GEMINI_API_KEYS.split(',') if key.strip()]
            max_retries = 3
            inference_successful = False
            response = None

            for current_key in api_keys:
                if inference_successful:
                    break
                    
                # Initialize isolated client for the current API key
                client = genai.Client(api_key=current_key) 
                
                for attempt in range(max_retries):
                    try:
                        gemini_uploaded_files = []
                        
                        # Upload files scoped to the *current* active API key
                        for img_path in temp_image_paths:
                            uploaded_img = client.files.upload(
                                file=img_path,
                                config={'mime_type': 'image/jpeg'}
                            )
                            gemini_uploaded_files.append(uploaded_img)
                            
                        # Execute Native Audit with strict 20.0s cut-off
                        response = await asyncio.wait_for(
                            asyncio.to_thread(
                                client.models.generate_content,
                                model=MODELS[0],
                                contents=[gemini_prompt] + gemini_uploaded_files
                            ),
                            timeout=20.0
                        )
                        
                        inference_successful = True
                        break  # Break out of the attempt loop on success
                        
                    except asyncio.TimeoutError:
                        print(f"Track B Timeout Error (Key {api_keys.index(current_key)+1}, Attempt {attempt + 1}/3): Zombie connection severed (20s delay). Rotating...")
                        await asyncio.sleep(2)  # 2-second backoff before retrying
                        
                    except Exception as e:
                        print(f"Track B Transient Error (Key {api_keys.index(current_key)+1}, Attempt {attempt + 1}/3): {e}")
                        await asyncio.sleep(2)  # 2-second backoff before retrying
                        
            # PHASE 2.5: Base64 Encoding for Frontend Preview
            document_previews = []
            for img_path in temp_image_paths:
                if os.path.exists(img_path):
                    with open(img_path, "rb") as img_file:
                        encoded_string = base64.b64encode(img_file.read()).decode('utf-8')
                        document_previews.append(f"data:image/jpeg;base64,{encoded_string}")

            # PHASE 3: Purge local temporary files to prevent storage leaks
            for img_path in temp_image_paths:
                if os.path.exists(img_path):
                    os.remove(img_path)
                    
            # PHASE 4: Final Validation
            if not inference_successful:
                raise Exception("CRITICAL: All API keys and retry attempts exhausted (503/429 failures).")
                
            # --- END NEW INLINE RESILIENCE ARCHITECTURE ---

            # 6. Parse JSON Output
            response_text = response.text.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:-3].strip()
            elif response_text.startswith("```"):
                response_text = response_text[3:-3].strip()

            cloud_verdict = json.loads(response_text)
            track_b_score = float(cloud_verdict.get("threat_score", 0.50))
            layout_anomalies_list = cloud_verdict.get("anomalies", [])

            if layout_anomalies_list:
                track_b_reasoning = f"Flagged {len(layout_anomalies_list)} semantic/layout anomalies."

        except Exception as e:
            print(f"[SYSTEM] [Track B] Gemini Native PDF Audit Failed: {str(e)}")
            track_b_score = 0.50
            layout_anomalies_list = []
            track_b_reasoning = "Cloud inspection failed or was bypassed."

        finally:
            # CRITICAL CLEANUP: Use modern Client to delete file from Google Servers
            if gemini_uploaded_file:
                try:
                    client.files.delete(name=gemini_uploaded_file.name)
                except Exception as cleanup_err:
                    print(f"[SYSTEM] Failed to delete Gemini file: {cleanup_err}")

            # Delete local temporary converted PDF if it was created
            if temp_pdf_path and os.path.exists(temp_pdf_path):
                try:
                    os.remove(temp_pdf_path)
                except Exception as e:
                    pass
        
        cloud_evidence_dossier = {
            "gemini_visual_threat_score": track_b_score,
            "gemini_layout_notes": track_b_reasoning
        }
        gemini_data = cloud_verdict if 'cloud_verdict' in locals() else {}
        math_discrepancies = gemini_data.get("math_discrepancies", []) if isinstance(gemini_data, dict) else []
        layout_anomalies = layout_anomalies_list

        # ============================
        # TRACK C: The Grand Arbiter
        # ============================
        # Assemble the Grand Arbiter Payload
        arbiter_context = {
            "track_a_local_evidence": local_evidence_dossier,
            "track_b_cloud_evidence": cloud_evidence_dossier
        }
        
        # Load the Arbiter Prompt
        try:
            with open(os.path.join(settings.BASE_DIR, "prompts", "mod5_grand_arbiter.txt"), "r") as f:
                arbiter_prompt = f.read()
        except Exception:
            arbiter_prompt = "Analyze this forensic JSON data and return a forgery_probability float (0.0-1.0) and forensic_brief string in JSON."

        # Execute Track C (The Arbiter)
        await emit_log(job_id, "SYSTEM", "[Track C] Dispatching evidence dossiers to Grand Arbiter for final consensus...", color="#9932CC")
        arbiter_raw_response = await analyze_text_with_gemini(arbiter_prompt, json.dumps(arbiter_context))
        
        # Parse Arbiter Verdict using our robust sanitizer
        arbiter_verdict = extract_gemini_json(arbiter_raw_response)
        
        if arbiter_verdict:
            fused_score = float(arbiter_verdict.get("forgery_probability", 0.5))
            final_reasoning = arbiter_verdict.get("forensic_brief", "Arbiter analysis completed, but reasoning was omitted.")
        else:
            fused_score = 0.5
            final_reasoning = "Grand Arbiter failed to return a parsable JSON verdict. Defaulting to inconclusive."
            await emit_log(job_id, "SYSTEM", "[WARNING] Arbiter JSON sanitization failed.", color="#FF0000")

        if fused_score < 0.45:
            verdict = "AUTHENTIC"
        elif fused_score <= 0.55:
            verdict = "INCONCLUSIVE"
        else:
            verdict = "TAMPERED"

        await emit_log(job_id, "SYSTEM", f"[FUSION] Final Confidence: {fused_score:.3f} | Verdict: {verdict}", color="white")

        # [UI DECOUPLING HEURISTIC - TRACK A]
        ela_count = local_evidence_dossier.get("ela_anomaly_count", 0)
        dct_tampered = local_evidence_dossier.get("dct_tampered_assets", 0)
        
        # Extract NLP scores
        perp_val = local_evidence_dossier.get("nlp_perplexity_score", 50.0)
        burst_val = local_evidence_dossier.get("nlp_burstiness_score", 0.0)
        
        # Calculate normalized threats (0.0 to 1.0)
        nlp_threat = (0.60 * normalize_perplexity(perp_val)) + (0.40 * normalize_burstiness(burst_val))
        pixel_threat = min(1.0, (ela_count * 0.05) + (dct_tampered * 0.50))
        
        # Combined Track A UI threat takes the maximum of visual vs linguistic vs xml tampering
        docx_threat = local_evidence_dossier.get("docx_ui_threat", 0.0)
        local_ui_threat = max(pixel_threat, nlp_threat, docx_threat)
        
        # [TRACK B EXTRACT]
        track_b_score = cloud_evidence_dossier.get("gemini_visual_threat_score", 0.5)
        track_b_reasoning = cloud_evidence_dossier.get("gemini_layout_notes", "No structural or semantic layout anomalies flagged.")
        
        # Write to DB
        cursor.execute('''
            INSERT INTO documents (
                job_id, file_hash, file_type, page_count, text_layer_hash,
                local_confidence, gemini_confidence, fused_confidence,
                verdict, gemini_reasoning, gemini_findings_json, 
                ela_score, ela_anomalies_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            job_id, file_hash, file_type, page_count, text_hash,
            local_ui_threat, track_b_score, fused_score,
            verdict, final_reasoning, json.dumps(gemini_data), 
            0.0, json.dumps(local_evidence_dossier.get("ela_anomalies", [])),
            datetime.now(timezone.utc)
        ))

        for ac in asset_checks:
            cursor.execute('''
                INSERT INTO doc_asset_checks (
                    job_id, asset_index, page_number, width, height, dct_score, is_pasted
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (
                job_id, ac["asset_index"], ac["page_number"],
                ac["width"], ac["height"], ac["dct_score"], int(ac["is_pasted"])
            ))

        for md in math_discrepancies:
            cursor.execute('''
                INSERT INTO doc_math_discrepancies (
                    job_id, page, location, expected_value, found_value, severity
                ) VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                job_id, md.get("page", 0), md.get("location", ""),
                md.get("expected_value", ""), md.get("found_value", ""),
                md.get("severity", "MEDIUM")
            ))

        for la in layout_anomalies:
            cursor.execute('''
                INSERT INTO doc_layout_anomalies (
                    job_id, page, description, severity
                ) VALUES (?, ?, ?, ?)
            ''', (
                job_id, la.get("page", 0), la.get("description", ""),
                la.get("severity", "MEDIUM")
            ))

        cursor.execute("UPDATE jobs SET status = 'COMPLETE' WHERE id = ?", (job_id,))
        conn.commit()

        await emit_log(job_id, "SYSTEM", "[STATUS: COMPLETE]", color="green")

        # [PAYLOAD CONSTRUCTION]
        # Restoring the LLM's true fused_score for the final dashboard consensus.
        result_payload = {
            "status": "COMPLETED",
            "fused_confidence": fused_score,
            "gemini_reasoning": final_reasoning,
            "local_confidence": local_ui_threat, 
            "gemini_confidence": track_b_score,
            "nlp_perplexity_score": perp_val,
            "nlp_burstiness_score": burst_val,
            "nlp_boilerplate_score": 0.0,
            "ela_anomalies": local_evidence_dossier.get("ela_anomalies", []),
            "layout_anomalies": layout_anomalies_list, 
            "math_discrepancies": local_evidence_dossier.get("math_discrepancies", []),
            "docx_ui_threat": local_evidence_dossier.get("docx_ui_threat", 0.0),
            "docx_forensic_flags": local_evidence_dossier.get("docx_forensic_flags", []),
            "document_previews": document_previews,
            "file_hash": file_hash,
            # We keep the remaining fields for the UI tables
            "file_type": file_type,
            "page_count": page_count,
            "text_layer_hash": text_hash,
            "verdict": verdict,
            "asset_checks": [
                {
                    "asset_index": ac["asset_index"],
                    "page_number": ac["page_number"],
                    "width": ac["width"],
                    "height": ac["height"],
                    "dct_score": ac["dct_score"],
                    "is_pasted": bool(ac["is_pasted"])
                } for ac in asset_checks
            ]
        }

        await emit_ws_message(job_id, "result", result_payload)

        # Emit status COMPLETE
        await emit_ws_message(job_id, "status", {"status": "COMPLETE"})

    except Exception as e:
        import traceback
        error_msg = f"Module 5 pipeline error: {str(e)}\n{traceback.format_exc()}"
        print(error_msg)
        cursor.execute("UPDATE jobs SET status = 'FAILED', error_log = ? WHERE id = ?", (error_msg, job_id))
        conn.commit()
        await emit_log(job_id, "ERROR", f"[FATAL] {str(e)}", color="red")
        await emit_ws_message(job_id, "status", {"status": "FAILED", "error": str(e)})
    finally:
        conn.close()
        # Cleanup temp directory
        try:
            shutil.rmtree(temp_dir, ignore_errors=True)
        except Exception:
            pass
        cancel_events.pop(job_id, None)
