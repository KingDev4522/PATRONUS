import os
import time
import hashlib
import json
import re
import asyncio
import cv2
import glob
from datetime import datetime, timezone
from backend.utils.db import get_db_connection
from backend.utils.emit_log import emit_log, emit_ws_message
from backend.config import settings
from backend.utils.vram_manager import gpu_lock, unload_all, load_model

from backend.ml.video_frame_extractor import extract_audio_track, extract_frames, get_video_duration_ms
from backend.ml.face_detector import load_yolo_face_model, detect_faces_batch, crop_and_resize_faces, resize_full_frames
from backend.ml.convnext_video import get_convnext_model, run_batched_inference, extract_gradcam
from backend.ml.resnet50_classifier import get_resnet_model
import torch
from torchvision import transforms
from backend.utils.gemini_client import analyze_video_with_gemini, load_prompt

# Reuse audio pipeline components
from backend.ml.audio_forensics_engine import (
    load_and_normalize,
    compute_spectral_flux, compute_formant_discrepancy, compute_silence_ratio
)
from backend.ml.wav2vec2_audio import get_wav2vec2_model, get_vad_model, run_wav2vec2_inference

PROMPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'prompts')
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'data', 'uploads')
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEIGHTS_DIR = os.path.join(BASE_DIR, "weights")
deepfake_weights_path = os.path.join(WEIGHTS_DIR, "resnet50_face_deepfake.pth")

async def run_module1_pipeline(job_id: str, file_path: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # Step 5.1: Job Initialization
        cursor.execute("UPDATE jobs SET status = 'RUNNING' WHERE id = ?", (job_id,))
        conn.commit()
        await emit_log(job_id, "SYSTEM", "[STATUS: RUNNING] Module 1: Video Forensics initialized.", color="cyan")
        
        # Step 5.2: Duration Check
        file_basename = os.path.basename(file_path)
        
        # Cryptographic Chain-of-Custody Hashing
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for byte_block in iter(lambda: f.read(65536), b""):
                sha256_hash.update(byte_block)
        actual_file_hash = sha256_hash.hexdigest()
        
        duration_ms = await asyncio.to_thread(get_video_duration_ms, file_path)
        
        await emit_log(job_id, "INGEST", f"Loading video: {file_basename} ({duration_ms/1000.0:.1f}s)", color="gray")
        
        if duration_ms > 300 * 1000:
            await emit_log(job_id, "SYSTEM", "[WARNING] Video exceeds 300s limit. Truncating extraction.", color="yellow")
            duration_ms = 300 * 1000
        
        if duration_ms < 1000:
            await emit_log(job_id, "SYSTEM", "[STATUS: INSUFFICIENT VIDEO DATA]", color="yellow")
            # Write safe INCONCLUSIVE record
            cursor.execute('''
                INSERT INTO video_results (
                    job_id, file_hash, duration_ms, fps_extracted, total_frames, audio_available,
                    visual_confidence, audio_confidence, gemini_confidence, fused_confidence,
                    verdict, gemini_findings_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (job_id, actual_file_hash, duration_ms, settings.VIDEO_EXTRACT_FPS, 0, 0,
                  0.5, 0.5, 0.5, 0.5, "INCONCLUSIVE", "[]", datetime.now(timezone.utc)))
            cursor.execute("UPDATE jobs SET status = 'COMPLETE' WHERE id = ?", (job_id,))
            conn.commit()
            await emit_ws_message(job_id, "status", {"status": "COMPLETE"})
            return

        # Step 5.3: FFmpeg Extraction
        frames_dir = os.path.join(UPLOAD_DIR, f"{job_id}_frames")
        audio_wav_path = os.path.join(UPLOAD_DIR, f"{job_id}_audio.wav")
        
        await emit_log(job_id, "INGEST", f"Extracting frames at {settings.VIDEO_EXTRACT_FPS} FPS using FFmpeg (-vsync cfr)...", color="gray")
        frames_meta = await asyncio.to_thread(extract_frames, file_path, frames_dir, settings.VIDEO_EXTRACT_FPS)
        await emit_log(job_id, "INGEST", f"Extracted {len(frames_meta)} frames to processing buffer.", color="gray")
        
        await emit_log(job_id, "INGEST", "Extracting audio track (16kHz mono PCM)...", color="gray")
        audio_available = await asyncio.to_thread(extract_audio_track, file_path, audio_wav_path)
        
        if audio_available:
            await emit_log(job_id, "INGEST", "Audio track extracted successfully.", color="gray")
        else:
            await emit_log(job_id, "INGEST", "[AUDIO TRACK: UNAVAILABLE]", color="yellow")
            
        # Step 5.4: Acquire Single GPU Lock
        await emit_log(job_id, "CUDA: RTX 4060", "Acquiring VRAM lock...", color="#00BFFF")
        async with gpu_lock:
            await emit_log(job_id, "SYSTEM", f"[{job_id}] GPU Lock acquired. Commencing Dynamic Hot-Swap Matrix.", color="gray")

            # ==========================================
            # BLOCK A: AUDIO ISOLATION
            # ==========================================
            audio_confidence = 0.5
            merged_windows = []
            audio_anomaly_windows = []
            spectral_flux, formant_disc, silence = 0.0, 0.0, 0.0
            
            if audio_available:
                await emit_log(job_id, "SYSTEM", "Loading CPU Silero VAD Model...", color="gray")
                vad_model, get_speech_timestamps = await asyncio.to_thread(get_vad_model)

                await emit_log(job_id, "CUDA: RTX 4060", "Hot-swapping to Wav2Vec2 Audio Transformer (~380MB FP16)...", color="#FFD700")
                wav2vec2_model = await load_model("wav2vec2_audio", get_wav2vec2_model, job_id)
                
                await emit_log(job_id, "SYSTEM", "Normalizing audio to 16kHz mono PCM...", color="gray")
                waveform, sr = load_and_normalize(audio_wav_path, target_sr=16000)
                
                await emit_log(job_id, "SYSTEM", "Executing Wav2Vec2 inference with VAD filtering...", color="green")
                audio_confidence = await asyncio.to_thread(
                    run_wav2vec2_inference, waveform, vad_model, get_speech_timestamps, wav2vec2_model
                )
                
                await emit_log(job_id, "CUDA: RTX 4060", "Purging Wav2Vec2 from VRAM...", color="#FF8C00")
                await unload_all(job_id) # 🛑 PURGE VRAM
                
                # CPU Audio metrics (Kept for frontend backward compatibility)
                merged_windows = []
                audio_anomaly_windows = []
                waveform_np = waveform.squeeze().cpu().numpy()
                spectral_flux = compute_spectral_flux(waveform_np, sr)
                formant_disc = compute_formant_discrepancy(waveform_np, sr)
                silence = compute_silence_ratio(waveform_np, sr)
                
                await emit_log(job_id, "Track A", f"Audio confidence computed: {audio_confidence:.3f}", color="green")
            else:
                audio_confidence = 0.0
                audio_anomaly_windows = []
                merged_windows = []

            # ==========================================
            # BLOCK B: THE FACE MATRIX (YOLO + ResNet50)
            # ==========================================
            await emit_log(job_id, "CUDA: RTX 4060", "Loading YOLOv8n-face (5MB)...", color="#FFD700")
            yolo_model = await load_model("yolov8n_face", load_yolo_face_model, job_id)
            
            await emit_log(job_id, "CUDA: RTX 4060", "Loading ResNet50 Face Model (297MB FP16)...", color="#FFD700")
            resnet50_model = await load_model(
                "resnet50_face", 
                lambda: get_resnet_model(deepfake_weights_path), 
                job_id
            )
            
            await emit_log(job_id, "SYSTEM", f"Detecting faces across {len(frames_meta)} frames...", color="gray")
            
            # Load frames into memory (cv2 reads as BGR)
            frames_bgr = []
            for meta in frames_meta:
                frames_bgr.append(cv2.imread(meta["path"]))
                
            detections = await asyncio.to_thread(detect_faces_batch, frames_bgr, yolo_model)
            
            faces_found = sum(1 for d in detections if d["face_detected"])
            await emit_log(job_id, "SYSTEM", f"Faces detected in {faces_found}/{len(frames_meta)} frames. {len(frames_meta) - faces_found} center-crop fallbacks.", color="gray")
            
            batch_tensor = await asyncio.to_thread(crop_and_resize_faces, frames_bgr, detections)
            scene_tensor = await asyncio.to_thread(resize_full_frames, frames_bgr)
            
            await emit_log(job_id, "SYSTEM", "Evaluating cropped faces with ResNet50...", color="gray")
            with torch.no_grad():
                resnet_input = batch_tensor.cuda()
                if settings.USE_FP16:
                    resnet_input = resnet_input.half()
                resnet_outputs = resnet50_model(resnet_input)
                if resnet_outputs.shape[1] == 1:
                    resnet_probs = torch.sigmoid(resnet_outputs).squeeze(1).cpu().numpy()
                else:
                    resnet_probs = torch.nn.functional.softmax(resnet_outputs, dim=1)[:, 1].cpu().numpy()
                    
            if resnet_probs.ndim == 0:
                resnet_probs = [float(resnet_probs)]
            else:
                resnet_probs = resnet_probs.tolist()
                
            resnet_per_frame = resnet_probs
            resnet_face_score = max(resnet_per_frame) if resnet_per_frame else 0.0
            await emit_log(job_id, "Track B", f"ResNet50 face score computed: {resnet_face_score:.3f}", color="green")
            
            await emit_log(job_id, "CUDA: RTX 4060", "Purging YOLO and ResNet50 from VRAM...", color="#FF8C00")
            del batch_tensor
            await unload_all(job_id) # 🛑 PURGE VRAM

            # ==========================================
            # BLOCK C: GLOBAL SCENE ISOLATION (ConvNeXt)
            # ==========================================
            await emit_log(job_id, "CUDA: RTX 4060", "Hot-swapping to ConvNeXt V2 Base (350MB FP16)...", color="#FFD700")
            convnext_model = await load_model("convnextv2", get_convnext_model, job_id)
            
            # Batching logic
            batch_size = settings.VIDEO_BATCH_SIZE
            num_batches = (len(frames_meta) + batch_size - 1) // batch_size
            
            await emit_log(job_id, "CUDA: RTX 4060", f"Running batched inference (batch={batch_size}, {num_batches} batches)...", color="#00BFFF")
            
            all_scores = []
            for b in range(num_batches):
                start_idx = b * batch_size
                end_idx = min((b + 1) * batch_size, len(frames_meta))
                batch_slice = scene_tensor[start_idx:end_idx]
                
                scores = await asyncio.to_thread(run_batched_inference, batch_slice, convnext_model)
                all_scores.extend(scores)
                
                sus_count = sum(1 for s in scores if s > settings.THRESHOLD_AUTHENTIC)
                await emit_log(job_id, "SYSTEM", f"Batch {b+1}/{num_batches} complete. {sus_count} suspicious frames detected.", color="gray")
                
            for i, meta in enumerate(frames_meta):
                meta["face_score"] = resnet_per_frame[i]
                meta["scene_score"] = all_scores[i]
                meta["confidence"] = all_scores[i]
                meta.update(detections[i])
                meta["heatmap"] = [[0.0]*28 for _ in range(28)] # Zero-filled by default
                
            # Selective Grad-CAM
            sorted_frames = sorted(frames_meta, key=lambda x: x["confidence"], reverse=True)
            top_n = min(settings.VIDEO_GRADCAM_TOP_N, len(frames_meta))
            
            await emit_log(job_id, "SYSTEM", f"Extracting Grad-CAM heatmaps for top {top_n} suspicious frames...", color="gray")
            
            for i in range(top_n):
                frame_idx = sorted_frames[i]["frame_index"]
                if sorted_frames[i]["confidence"] > settings.THRESHOLD_AUTHENTIC:
                    # Run Grad-CAM
                    single_frame_tensor = scene_tensor[frame_idx]
                    heatmap = await asyncio.to_thread(extract_gradcam, single_frame_tensor, convnext_model)
                    frames_meta[frame_idx]["heatmap"] = heatmap
            
            convnext_global_score = sum(f["confidence"] for f in sorted_frames[:3]) / min(3, len(sorted_frames))
            visual_confidence = max(resnet_face_score, convnext_global_score)
            
            await emit_log(job_id, "Track C", f"ConvNeXt global score computed: {convnext_global_score:.3f}", color="green")
            await emit_log(job_id, "FUSION", f"Visual confidence (max of Face & Global): {visual_confidence:.3f}", color="white")
            
            await emit_log(job_id, "CUDA: RTX 4060", "Purging ConvNeXt V2 from VRAM...", color="#FF8C00")
            await unload_all(job_id) # 🛑 PURGE VRAM
            
            await emit_log(job_id, "SYSTEM", f"[{job_id}] Local GPU execution complete. Lock releasing.", color="gray")

    # ---------------------------------------------------------
    # 🛑 HARD ISOLATION BOUNDARY: GPU LOCK RELEASED
    # ---------------------------------------------------------
    # Phase D — Gemini Vision Cloud Execution starts here...
        await emit_log(job_id, "API BOUND", "Rendering top 3 threat frames as JPEG...", color="#BB86FC")
        gemini_frames = sorted_frames[:settings.VIDEO_GEMINI_TOP_FRAMES]
        
        await emit_log(job_id, "API BOUND", "Dispatching to Gemini 2.5 Flash Vision...", color="#BB86FC")
        
        if visual_confidence < 0.45:
            prompt = load_prompt("mod1_confirm_authentic.txt")
        else:
            timestamps = ", ".join([f"T={f['timestamp_ms']/1000.0:.1f}s (conf: {f['confidence']:.2f})" for f in gemini_frames])
            audio_verdict = "Unavailable" if not audio_available else ("Synthetic" if audio_confidence > 0.55 else "Authentic")
            audio_windows_str = "None" if not merged_windows else ", ".join([f"{w['start_ms']}-{w['end_ms']}ms" for w in merged_windows])
            
            prompt_template = load_prompt("mod1_find_flaws.txt")
            prompt = prompt_template.format(
                timestamps=timestamps, 
                audio_verdict=audio_verdict,
                audio_windows=audio_windows_str
            )
            
            prompt += f"\n\n[SYSTEM AUDIO OVERRIDE]\nAudio Track Synthetic Probability: {audio_confidence:.3f}\n"
            prompt += "STRICT RULE: You must explicitly dedicate one section of your response to analyzing the provided Audio Track probability. State whether the audio aligns with the visual findings, or if it appears to be a cloned/synthetic voice track."
            
        gemini_resp_text = await analyze_video_with_gemini(prompt, file_path)
        
        gemini_data = {}
        try:
            json_match = re.search(r"\{.*\}", gemini_resp_text, re.DOTALL)
            if json_match:
                gemini_data = json.loads(json_match.group(0))
            else:
                raise ValueError("No valid JSON found")
            gemini_conf = float(gemini_data.get("confidence", 0.5))
            gemini_reasoning = gemini_data.get("reasoning", "No reasoning provided.")
            gemini_findings = gemini_data.get("findings", [])
        except Exception as e:
            await emit_log(job_id, "SYSTEM", f"[WARNING] Failed to parse Gemini response: {e}", color="yellow")
            gemini_conf = 0.5
            gemini_reasoning = "Analysis failed. No reasoning provided."
            gemini_findings = []
            
        if len(gemini_findings) > 0:
            await emit_log(job_id, "API RESPONSE", f"Semantic audit complete. {len(gemini_findings)} visual anomalies flagged.", color="#FF0266")
        else:
            await emit_log(job_id, "API RESPONSE", "Semantic audit complete. No anomalies flagged.", color="#00E676")
            
        # Anti-hallucination clamp
        if visual_confidence < 0.45 and len(gemini_findings) > 0:
            await emit_log(job_id, "SYSTEM", "[SYSTEM] Clamping Gemini hallucinations based on local authenticity.", color="yellow")
            gemini_conf = min(gemini_conf, 0.45)
            
        # Step 5.11: Fusion
        # Audio confidence is intentionally excluded from the mathematical fused average 
        # to prevent it from dragging down the visual/semantic scores.
        fused = (settings.VIDEO_FUSION_VISUAL_NO_AUDIO * visual_confidence) + \
                (settings.VIDEO_FUSION_GEMINI_NO_AUDIO * gemini_conf)
                    
        await emit_log(job_id, "FUSION", f"Visual: {visual_confidence:.3f} | Audio: {audio_confidence:.3f} | Gemini: {gemini_conf:.3f}", color="white")
        
        override_status = "NONE"
        if visual_confidence > 0.70 and gemini_conf < 0.25:
            await emit_log(job_id, "SUPREME ARBITER", "Visual false-positive detected. Gemini veto activated.", color="#00E5FF")
            fused = float(gemini_conf)
            verdict = "AUTHENTIC"
            override_status = "VERDICT_OVERRIDDEN_BY_SEMANTICS"
        else:
            if fused < 0.45: verdict = "AUTHENTIC"
            elif fused <= 0.55: verdict = "INCONCLUSIVE"
            else: verdict = "SYNTHETIC"
        
        await emit_log(job_id, "FUSION", f"Fused Confidence: {fused:.3f} | Verdict: {verdict}", color="white")
        
        # Step 5.12: Database Write
        cursor.execute('''
            INSERT INTO video_results (
                job_id, file_hash, duration_ms, fps_extracted, total_frames, audio_available,
                visual_confidence, audio_confidence, gemini_confidence, fused_confidence,
                verdict, gemini_findings_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            job_id, actual_file_hash, duration_ms, settings.VIDEO_EXTRACT_FPS, len(frames_meta), 1 if audio_available else 0,
            visual_confidence, audio_confidence, gemini_conf, fused,
            verdict, json.dumps(gemini_findings), datetime.now(timezone.utc)
        ))
        
        for f in frames_meta:
            cursor.execute('''
                INSERT INTO video_frames (
                    job_id, frame_index, timestamp_ms, bbox_x, bbox_y, bbox_w, bbox_h,
                    face_detected, confidence, face_score, scene_score, heatmap_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                job_id, f["frame_index"], f["timestamp_ms"], f["bbox_x"], f["bbox_y"], f["bbox_w"], f["bbox_h"],
                1 if f["face_detected"] else 0, f["confidence"], f.get("face_score", 0.0), f.get("scene_score", 0.0), json.dumps(f["heatmap"])
            ))
            
        for w in merged_windows:
            cursor.execute('''
                INSERT INTO audio_anomaly_windows (
                    job_id, start_ms, end_ms, anomaly_type, confidence, color
                ) VALUES (?, ?, ?, ?, ?, ?)
            ''', (
                job_id, w["start_ms"], w["end_ms"], w["anomaly_type"], w["confidence"], w["color"]
            ))
            
        cursor.execute("UPDATE jobs SET status = 'COMPLETE' WHERE id = ?", (job_id,))
        conn.commit()
        
        # Step 5.13: WebSocket Emit
        await emit_log(job_id, "SUCCESS", "Module 1 Analysis Complete.", color="#FFD700")
        
        # Prepare result payload
        frames_payload = []
        for f in frames_meta:
            frames_payload.append({
                "frame_index": f["frame_index"],
                "timestamp_ms": f["timestamp_ms"],
                "bbox_x": f["bbox_x"],
                "bbox_y": f["bbox_y"],
                "bbox_w": f["bbox_w"],
                "bbox_h": f["bbox_h"],
                "face_detected": f["face_detected"],
                "face_score": f["face_score"],
                "scene_score": f["scene_score"],
                "confidence": f["confidence"],
                "heatmap": f["heatmap"]
            })
            
        # --- INJECTION: PHOTOMETRIC LUMINESCENCE FORENSICS (VIDEO KEYFRAMES) ---
        try:
            from backend.ml.luminescence_engine import analyze_video_photometrics
            
            if "frames_bgr" in locals() and frames_bgr and "frames_meta" in locals() and frames_meta:
                photo_res = await asyncio.to_thread(analyze_video_photometrics, frames_bgr, frames_meta)
            else:
                photo_res = {"status": "disabled", "anomaly_score_pct": -1.0}
        except Exception as e:
            await emit_log(job_id, "SYSTEM", f"[WARNING] Photometric sidecar bypassed: {str(e)}", color="yellow")
            photo_res = {"status": "disabled", "anomaly_score_pct": -1.0}

        result_payload = {
            "photometric_forensics": photo_res,
            "module_type": 1,
            "file_hash": actual_file_hash,
            "duration_ms": duration_ms,
            "fps_extracted": settings.VIDEO_EXTRACT_FPS,
            "total_frames": len(frames_meta),
            "audio_available": audio_available,
            
            # The Split 3-Gauge Metrics
            "resnet_face_score": resnet_face_score,
            "convnext_global_score": convnext_global_score,
            "gemini_semantic_score": gemini_conf,
            "gemini_reasoning": gemini_reasoning,
            
            # Legacy Fusion (Kept for DB compatibility)
            "visual_confidence": visual_confidence,
            "audio_confidence": audio_confidence,
            "gemini_confidence": gemini_conf,
            "fused_confidence": fused,
            "verdict": verdict,
            "override_status": override_status,
            
            # Sub-payloads
            "frames": frames_payload,
            "audio_anomaly_windows": merged_windows,
            "gemini_findings": gemini_findings
        }
        
        await emit_ws_message(job_id, "result", result_payload)
        await emit_ws_message(job_id, "status", {"status": "COMPLETE"})
        
        # Step 5.14: Cleanup (Remove temporary frames, keep audio for UI)
        for f in frames_meta:
            try:
                os.remove(f["path"])
            except:
                pass
        try:
            os.rmdir(frames_dir)
        except:
            pass

    except Exception as e:
        await emit_log(job_id, "SYSTEM", f"[ERROR] Agent crashed: {str(e)}", color="red")
        cursor.execute("UPDATE jobs SET status = 'FAILED', error_log = ? WHERE id = ?", (str(e), job_id))
        conn.commit()
    finally:
        conn.close()
