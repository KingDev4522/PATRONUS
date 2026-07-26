import asyncio
import os
import fitz
import json
import re
from datetime import datetime, timezone
from PIL import Image
from PIL.ExifTags import TAGS
from backend.utils.emit_log import emit_log, emit_ws_message, cancel_events
from backend.utils.db import get_db_connection
import cv2
from backend.utils.vram_manager import gpu_lock, load_model, unload_all
from backend.ml.ela_extractor import extract_ela_grid
from backend.ml.dct_extractor import extract_dct_score
from backend.ml.resnet50_classifier import get_resnet_model, run_resnet50_inference, extract_resnet_gradcam
from backend.ml.face_detector import load_yolo_face_model
from backend.utils.gemini_client import analyze_with_gemini, load_prompt, extract_gemini_json, DEFAULT_FALLBACK_JSON
from backend.config import settings

def extract_exif(image_path: str):
    try:
        img = Image.open(image_path)
        exif_data = img.getexif()
        if not exif_data:
            return None
        return {TAGS.get(key, key): str(val) for key, val in exif_data.items() if key in TAGS}
    except Exception:
        return None

async def run_module2_pipeline(job_id: str, image_path: str):
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    WEIGHTS_DIR = os.path.join(BASE_DIR, "weights")
    diffusion_weights_path = os.path.join(WEIGHTS_DIR, "resnet50_diffusion.pth")
    deepfake_weights_path = os.path.join(WEIGHTS_DIR, "resnet50_face_deepfake.pth")

    try:
        # Update status
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE jobs SET status = 'RUNNING' WHERE id = ?", (job_id,))
        conn.commit()

        # [PDF INTERCEPTOR]
        # If the file is a PDF, render Page 1 to a high-res PNG to feed the image pipeline.
        if image_path.lower().endswith('.pdf'):
            await emit_log(job_id, "SYSTEM", "PDF detected. Rasterizing Page 1 to PNG for visual forensics...", color="#00FF41")
            pdf_document = fitz.open(image_path)
            first_page = pdf_document.load_page(0)
            pix = first_page.get_pixmap(dpi=300)  # High resolution for ML
            
            # Overwrite file_path with the new PNG
            new_file_path = image_path.replace('.pdf', '_rendered.png')
            pix.save(new_file_path)
            pdf_document.close()
            
            # Reassign file_path so the rest of Track A and B processes the image seamlessly
            image_path = new_file_path
            cursor.execute("UPDATE jobs SET file_path = ? WHERE id = ?", (image_path, job_id))
            conn.commit()
            await emit_log(job_id, "SYSTEM", "Rasterization complete. Initiating forensic tracks.", color="#00FF41")
        
        # Fetch file hash for context
        cursor.execute("SELECT file_hash FROM jobs WHERE id = ?", (job_id,))
        file_hash = cursor.fetchone()["file_hash"]
        conn.close()
        
        await emit_ws_message(job_id, "status", {"status": "RUNNING"})
        await emit_log(job_id, "INGEST", f"Image payload received. SHA-256: {file_hash[:8]}...", color="#00E676")
        
        # Cancellation check point
        if job_id in cancel_events and cancel_events[job_id].is_set():
            raise asyncio.CancelledError()
            
        await emit_log(job_id, "AGENT 2", "Extracting EXIF Metadata...", color="#E0E0E0")
        exif_data = await asyncio.to_thread(extract_exif, image_path)
        if exif_data:
            await emit_log(job_id, "AGENT 2", f"EXIF metadata extracted: {exif_data.get('Make', 'Unknown')} {exif_data.get('Model', '')}")
        else:
            await emit_log(job_id, "AGENT 2", "No EXIF data found (High risk of synthetic origin)", color="#FF9100")
            
        await emit_log(job_id, "AGENT 1", "Initializing Local AI Physics Engines...")
        
        # 1. Error Level Analysis (ELA)
        ela_result = await asyncio.to_thread(extract_ela_grid, image_path)
        ela_grid = ela_result["ela_grid"]
        ela_score = ela_result["ela_score"]
        await emit_log(job_id, "CPU Task", "Running Error Level Analysis (ELA)... Grid extracted.", color="#00E5FF")
        
        await emit_log(job_id, "CPU Task", "Running 2D DCT Frequency Analysis...", color="#00E5FF")
        dct_score = await asyncio.to_thread(extract_dct_score, image_path)
        
        await emit_log(job_id, "CUDA: RTX 4060", "Loading YOLOv8 Face Gatekeeper...", color="#00E5FF")
        async with gpu_lock:
            yolo_model = await load_model("yolo_face", load_yolo_face_model, job_id)
            img_bgr = cv2.imread(image_path)
            if img_bgr is None:
                raise ValueError(f"OpenCV failed to decode the image at: {image_path}")
            img_h, img_w = img_bgr.shape[:2]
            results = yolo_model([img_bgr], verbose=False)
            has_face = len(results[0].boxes) > 0
            await unload_all(job_id)
            
        if has_face:
            await emit_log(job_id, "SYSTEM", "Human face detected. Routing to Track A (Face + Scene).", color="#00FF41")
        else:
            await emit_log(job_id, "SYSTEM", "No face detected. Routing to Track B (Scene Forensics).", color="#FFD700")

        # 2. Dual-CNN Execution
        async with gpu_lock:
            # Latent Diffusion Inference
            await unload_all(job_id)
            await emit_log(job_id, "CUDA: RTX 4060", "Loading Latent Diffusion Model...", color="#00E5FF")
            model_diff = await load_model("resnet50_diffusion", lambda: get_resnet_model(diffusion_weights_path), job_id)
            cnn_result_diff = await asyncio.to_thread(run_resnet50_inference, image_path, model_diff)
            diffusion_score = cnn_result_diff["score"]
            
            # Face Deepfake Inference
            await unload_all(job_id)
            
            if has_face:
                # Run the local face deepfake inference track on the CROPPED face
                await emit_log(job_id, "CUDA: RTX 4060", "Loading Spatial Face Deepfake Model...", color="#00E5FF")
                
                # Extract the first face bounding box
                x1, y1, x2, y2 = results[0].boxes.xyxy[0].cpu().numpy().astype(int)
                face_crop = img_bgr[y1:y2, x1:x2]
                
                # Save temporary crop for the model
                temp_face_path = f"data/uploads/temp_face_{job_id}.png"
                cv2.imwrite(temp_face_path, face_crop)
                
                try:
                    model_face = await load_model("resnet50_face", lambda: get_resnet_model(deepfake_weights_path), job_id)
                    cnn_result_face = await asyncio.to_thread(run_resnet50_inference, temp_face_path, model_face)
                    deepfake_score = cnn_result_face["score"]
                    
                    # Calculate normalized bounding box
                    face_box = [x1 / img_w, y1 / img_h, (x2 - x1) / img_w, (y2 - y1) / img_h]
                    
                    # Extract Deepfake Spatial Heatmap with Fallback Safety
                    try:
                        await emit_log(job_id, "CUDA: RTX 4060", "Extracting GradCAM Spatial Features...", color="#00E5FF")
                        active_thermal_grid = await asyncio.to_thread(extract_resnet_gradcam, temp_face_path, model_face)
                        thermal_type = "deepfake"
                    except Exception as gradcam_err:
                        await emit_log(job_id, "SYSTEM", f"GradCAM extraction failed: {gradcam_err}. Falling back to ELA.", level="WARNING", color="#FFD700")
                        active_thermal_grid = ela_grid
                        thermal_type = "ela"
                        face_box = None
                finally:
                    # Zero storage leak guarantee
                    if os.path.exists(temp_face_path):
                        os.remove(temp_face_path)
            else:
                await emit_log(job_id, "SYSTEM", "Bypassing Spatial Face CNN (No face detected)...", color="#E0E0E0")
                deepfake_score = 0.0
                active_thermal_grid = ela_grid
                thermal_type = "ela"
                face_box = None
            
            await unload_all(job_id)
        
        # Check cancellation again
        if job_id in cancel_events and cancel_events[job_id].is_set():
            raise asyncio.CancelledError()
            
        await emit_log(job_id, "AGENT 3", "Invoking Grand Arbiter with Local Context...")
        
        # 3. Dynamic Grand Arbiter
        arbiter_prompt = load_prompt("mod2_dynamic_arbiter.txt")
        
        # Route all hardware data into the Gemini Context Prompt
        formatted_prompt = arbiter_prompt.format(
            ela_score=round(ela_score * 100, 1),
            dct_score=round(dct_score * 100, 1),
            diffusion_score=round(diffusion_score * 100, 1),
            deepfake_score=round(deepfake_score * 100, 1)
        )
        if has_face:
            formatted_prompt += "\n\nContext: A human face has been positively identified in this image by the local YOLOv8 sensor.\n"
        
        await emit_log(job_id, "API BOUND", "Dispatching payload to Gemini 2.5 Flash...", color="#BB86FC")
        gemini_resp_text = await analyze_with_gemini(formatted_prompt, image_path)
        
        try:
            # Robust JSON extraction
            cloud_data = extract_gemini_json(gemini_resp_text)
            if not cloud_data or "gemini_score" not in cloud_data:
                await emit_log(job_id, "SYSTEM", "JSON schema violation. Applying safe fallback dictionary.", color="#FFD700")
                cloud_data = {
                    "image_category": "UNKNOWN",
                    "semantic_findings": [],
                    "gemini_score": 0.5,
                    "verdict": "UNDETERMINED",
                    "final_reasoning": "Cloud AI analysis currently unavailable due to severe high-volume server limits. Local deep learning signatures remain operational."
                }
        except Exception as e:
            cloud_data = {
                "image_category": "Unknown",
                "semantic_findings": [], 
                "gemini_score": 0.5, 
                "verdict": "INCONCLUSIVE",
                "final_reasoning": f"Failed to parse Arbiter JSON: {e}"
            }
            
        # Enforce strict string casting to prevent text manipulation crashes if the LLM returns an unexpected type
        image_category_raw = cloud_data.get("image_category", "Unknown")
        semantic_findings = cloud_data.get("semantic_findings", [])
        
        # Defend against LLM Hallucinations and appease the strict Static Type Checker
        raw_gemini_score = cloud_data.get("gemini_score", 0.5)
        
        if isinstance(raw_gemini_score, (float, int, str)):
            try:
                gemini_score = float(raw_gemini_score)
            except ValueError:
                gemini_score = 0.5
        else:
            gemini_score = 0.5
        verdict = cloud_data.get("verdict", "INCONCLUSIVE")
        final_reasoning = cloud_data.get("final_reasoning", "No reasoning provided.")

        # [DYNAMIC SEMANTIC FUSION - MATHEMATICAL OVERRIDE]
        category = str(image_category_raw).upper()
        
        # Calculate true Fused Score based on valid AI models (excluding ELA/DCT)
        active_scores = [diffusion_score, gemini_score]
        if has_face and deepfake_score > 0:
            active_scores.append(deepfake_score)
            
        fused_score = sum(active_scores) / len(active_scores)
        
        # Override the LLM's verdict with our strict thresholds
        from backend.config import settings
        if fused_score < settings.THRESHOLD_AUTHENTIC:
            verdict = "AUTHENTIC"
        elif fused_score > settings.THRESHOLD_SUSPICIOUS:
            verdict = "SYNTHETIC"
        else:
            verdict = "INCONCLUSIVE"
        
        if verdict == "AUTHENTIC":
            v_color = "#00E676"
        elif verdict == "INCONCLUSIVE":
            v_color = "#FFD700"
        else:
            v_color = "#FF0266"
            
        await emit_log(job_id, "SUCCESS", f"Analysis complete. Verdict: {verdict}", color=v_color)
        
        # Save to DB
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO image_results (
                job_id, file_hash, image_category, ela_grid_json, semantic_findings_json, 
                ela_score, dct_score, diffusion_score, deepfake_score, gemini_score, verdict, final_reasoning, exif_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            job_id, file_hash, category, json.dumps(ela_grid), json.dumps(semantic_findings),
            ela_score, dct_score, diffusion_score, deepfake_score, gemini_score, verdict, final_reasoning,
            json.dumps(exif_data) if exif_data else None, datetime.now(timezone.utc)
        ))
        cursor.execute("UPDATE jobs SET status = 'COMPLETE' WHERE id = ?", (job_id,))
        conn.commit()
        conn.close()
        
        # Ensure the 2D DCT score is completely bundled into the outgoing pipeline response object
        # --- INJECTION: PHOTOMETRIC LUMINESCENCE FORENSICS (SINGLE IMAGE) ---
        try:
            from backend.ml.luminescence_engine import analyze_photometrics
            
            # YOLO Context Hand-Off
            bbox = None
            if has_face and 'x1' in locals():
                bbox = [int(x1), int(y1), int(x2 - x1), int(y2 - y1)]
                
            photo_res = await asyncio.to_thread(analyze_photometrics, image_path, bbox)
        except Exception as e:
            await emit_log(job_id, "SYSTEM", f"[WARNING] Photometric sidecar bypassed: {str(e)}", color="yellow")
            photo_res = {"status": "disabled", "anomaly_score_pct": -1.0}

        result_payload = {
            "photometric_forensics": photo_res,
            "job_id": job_id,
            "file_hash": file_hash,
            "has_face": has_face,
            "image_category": category,
            "ela_grid": ela_grid,
            "active_thermal_grid": active_thermal_grid,
            "thermal_type": thermal_type,
            "face_box": face_box,
            "semantic_findings": semantic_findings,
            "ela_score": ela_score,
            "dct_score": dct_score,
            "diffusion_score": diffusion_score,
            "deepfake_score": deepfake_score,
            "gemini_score": gemini_score,
            "fused_score": fused_score,
            "verdict": verdict,
            "final_reasoning": final_reasoning,
            "exif_data": exif_data
        }
        await emit_ws_message(job_id, "result", result_payload)
        await emit_ws_message(job_id, "status", {"status": "COMPLETE"})
        
    except asyncio.CancelledError:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE jobs SET status = 'CANCELLED' WHERE id = ?", (job_id,))
        conn.commit()
        conn.close()
        await emit_log(job_id, "SYSTEM", "Job cancelled by user.", level="WARNING", color="#FFD700")
        await emit_ws_message(job_id, "status", {"status": "CANCELLED"})
        
    except Exception as e:
        sanitized_reason = str(e)
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE jobs SET status = 'FAILED', error_log = ? WHERE id = ?", (sanitized_reason, job_id))
        conn.commit()
        conn.close()
        await emit_log(job_id, "SYSTEM", f"Agent crashed: {sanitized_reason}", level="ERROR", color="#ff003c")
        await emit_ws_message(job_id, "error", {"message": sanitized_reason})
        await emit_ws_message(job_id, "status", {"status": "FAILED"})
