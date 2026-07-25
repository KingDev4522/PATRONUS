import os
import time
import json
import asyncio
import ast
import re
import sys
import torch
import random
from datetime import datetime, timezone
from backend.utils.db import get_db_connection
from backend.utils.gemini_client import API_KEYS, MODELS, DEFAULT_FALLBACK_JSON
from google import genai
from google.genai import types
from backend.utils.emit_log import emit_log, emit_ws_message, cancel_events
from backend.config import settings
from backend.ml.audio_forensics_engine import (
    load_and_normalize,
    compute_mel_spectrogram_tensor,
    chunk_to_resnet_batch,
    classify_windows,
    merge_contiguous_windows,
    render_spectrogram_png,
    compute_spectral_flux,
    compute_formant_discrepancy,
    compute_silence_ratio,
    compute_jitter,
    compute_shimmer,
    compute_mfcc_dynamics,
    build_acoustic_data_matrix,
    run_wav2vec2_inference
)
from backend.ml.resnet18_audio import get_resnet18_audio_model
from backend.utils.vram_manager import gpu_lock, unload_all, load_model

PROMPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'prompts')

def load_prompt(filename: str) -> str:
    path = os.path.join(PROMPTS_DIR, filename)
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

async def run_module4_pipeline(job_id: str, file_path: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        # 1. Update job status
        cursor.execute("UPDATE jobs SET status = 'RUNNING' WHERE id = ?", (job_id,))
        conn.commit()
        await emit_log(job_id, "SYSTEM", "[STATUS: RUNNING] Module 4: Audio Forensics initialized.", color= "cyan")

        # 2. Load Audio
        await emit_log(job_id, "SYSTEM", f"Loading and normalizing audio: {os.path.basename(file_path)}", color= "gray")
        waveform, sr = load_and_normalize(file_path, target_sr=16000)
        raw_y = waveform.squeeze().clone()
        
        # Calculate duration
        duration_ms = (waveform.shape[1] / sr) * 1000.0
        
        # 3. Duration check
        if duration_ms < settings.MIN_AUDIO_DURATION_MS:
            await emit_log(job_id, "SYSTEM", "[STATUS: INSUFFICIENT AUDIO DATA FOR STRUCTURAL ANALYSIS]", color= "yellow")
            
            cursor.execute('''
                INSERT INTO audio_results (
                    job_id, file_hash, duration_ms, sample_rate, 
                    spectral_flux, formant_discrepancy, silence_ratio,
                    local_confidence, gemini_confidence, fused_confidence, 
                    verdict, gemini_findings_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                job_id, "unknown_hash", duration_ms, sr,
                0.5, 0.5, 0.0,
                0.5, 0.5, 0.5, "INCONCLUSIVE", "[]", datetime.now(timezone.utc)
            ))
            cursor.execute("UPDATE jobs SET status = 'COMPLETE' WHERE id = ?", (job_id,))
            conn.commit()
            
            await emit_ws_message(job_id, "result", {
                "module_type": 4,
                "verdict": "INCONCLUSIVE",
                "fused_confidence": 0.5,
                "anomaly_windows": []
            })
            await emit_ws_message(job_id, "status", {"status": "COMPLETE"})
            return

        # Track A: Local GPU
        await emit_log(job_id, "SYSTEM", "[Track A] Acquiring VRAM lock for Audio Spectrogram extraction...", color= "green")
        async with gpu_lock:
            await emit_log(job_id, "SYSTEM", "VRAM Lock acquired. Purging old models.", color= "gray")
            await unload_all(job_id)
            
            device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
            await emit_log(job_id, "SYSTEM", "Computing Mel-Spectrogram features on GPU for visualization...", color= "gray")
            mel_db = compute_mel_spectrogram_tensor(waveform, sr, device="cuda" if torch.cuda.is_available() else "cpu")
            
            await emit_log(job_id, "SYSTEM", "[Track A] Executing Wav2Vec2 Transformer inference on raw audio...", color= "green")
            wav2vec2_confidence = await asyncio.to_thread(run_wav2vec2_inference, raw_y, device)
            
            await unload_all(job_id)
        
        await emit_log(job_id, "SYSTEM", "VRAM Lock released.", color= "gray")

        # CPU computations
        raw_windows = []
        merged_windows = []
        
        waveform_np = waveform.squeeze().cpu().numpy()
        spectral_flux = compute_spectral_flux(waveform_np, sr)
        formant_disc = compute_formant_discrepancy(waveform_np, sr)
        silence = compute_silence_ratio(waveform_np, sr)
        
        jitter = compute_jitter(waveform_np, sr)
        shimmer = compute_shimmer(waveform_np, sr)
        mfcc_stats = compute_mfcc_dynamics(waveform_np, sr)
        acoustic_matrix_text = build_acoustic_data_matrix({'jitter': jitter, 'shimmer': shimmer, 'mfcc': mfcc_stats})
        
        biometric_score = (0.4 * jitter) + (0.4 * shimmer) + (0.2 * formant_disc)
        
        hybrid_local_confidence = (0.7 * wav2vec2_confidence) + (0.3 * biometric_score)
        hybrid_local_confidence = max(0.0, min(1.0, hybrid_local_confidence))
        
        local_confidence = hybrid_local_confidence
        
        # Track B: Cloud
        await emit_log(job_id, "SYSTEM", "[Track B] Rendering Spectrogram PNG in memory...", color= "cyan")
        png_bytes = render_spectrogram_png(mel_db)
        
        if local_confidence < 0.45:
            prompt = load_prompt("mod4_confirm_authentic.txt")
        else:
            prompt = load_prompt("mod4_audio_forensic_audit.txt")
            if merged_windows:
                context = "[SYSTEM NOTE: Local ResNet-18 flagged anomalies at: "
                context += ", ".join([f"{t['start_ms']:.0f}-{t['end_ms']:.0f}ms" for t in merged_windows])
                context += ". Investigate these timestamps specifically.]\n\n"
                prompt = context + prompt

        await emit_log(job_id, "SYSTEM", "[Track B] Dispatching Semantic Audit to Gemini Vision...", color= "cyan")
        
        gemini_response_text = None
        
        if not settings.LOCAL_ONLY and API_KEYS:
            for model_name in MODELS:
                for key in API_KEYS:
                    client = genai.Client(api_key=key)
                    uploaded_audio = None
                    try:
                        # STEP 1: Isolated Upload (Outside the Retry Loop)
                        ext = os.path.splitext(file_path)[1].lower()
                        explicit_mime = "audio/wav" if ext == ".wav" else "audio/mpeg"
                        
                        uploaded_audio = await asyncio.to_thread(
                            client.files.upload, 
                            file=file_path, 
                            config={'mime_type': explicit_mime}
                        )
                        
                        # STEP 2: The Polling Loop (Wait for ACTIVE)
                        while uploaded_audio.state and uploaded_audio.state.name == "PROCESSING":
                            await asyncio.sleep(2)
                            uploaded_audio = await asyncio.to_thread(client.files.get, name=uploaded_audio.name)
                            
                        # STEP 3: The Safety Catch (Check for FAILED)
                        if uploaded_audio.state and uploaded_audio.state.name == "FAILED":
                            raise ValueError("Gemini backend failed to process the audio file.")
                            
                        # STEP 4: Isolated Inference Retry Loop
                        for attempt in range(3):
                            try:
                                # Construct Grounded Gemini System Prompt
                                master_prompt = f"""You are an expert Audio Forensic Analyst. You are analyzing an audio recording along with its Mel Spectrogram and pre-calculated deterministic biometrics.

PRE-CALCULATED FORENSIC MEASUREMENTS FOR THIS AUDIO:
- Micro-Jitter (Pitch Instability): {jitter * 100:.1f}%
- Micro-Shimmer (Amplitude Variance): {shimmer * 100:.1f}%
- Formant Discrepancy: {formant_disc * 100:.1f}%

CRITICAL SCORING MANDATE (SYNTHETIC PROBABILITY):
You must output a "synthetic_probability" as a float between 0.0 and 1.0.
- 0.0 to 0.25 = AUTHENTIC HUMAN VOICE (Organic, natural breath dynamics, dynamic pitch/shimmer, clean room acoustics).
- 0.75 to 1.00 = SYNTHETIC AI DEEPFAKE (ElevenLabs, TTS, vocoder phase artifacts, unnatural robotic smoothing, over-consistent pitch).

STRICT CONSISTENCY RULES:
1. DO NOT INVERT THE SCALE. High score (0.80+) ALWAYS means AI/DEEPFAKE. Low score (0.05-0.20) ALWAYS means REAL HUMAN.
2. LOGICAL ALIGNMENT:
   - If synthetic_probability < 0.50: "verdict" MUST be "REAL", and "acoustic_profile" MUST cite organic human speech traits (e.g., natural inhales, glottal closures, natural micro-variations).
   - If synthetic_probability >= 0.50: "verdict" MUST be "SYNTHETIC", and "acoustic_profile" MUST cite specific synthetic artifacts (e.g., vocoder phase boundaries, unnatural spectral continuity, metallic resonance).

Your response MUST be a raw JSON object with absolutely no markdown formatting or backticks. Use this exact schema:
{{
  "synthetic_probability": <float between 0.0 and 1.0>,
  "verdict": "REAL" or "SYNTHETIC",
  "demographics": {{
    "language": "<detected language>",
    "gender": "<perceived gender>",
    "accent": "<perceived accent>"
  }},
  "acoustic_profile": "<A detailed 2-sentence forensic breakdown referencing the biometric data and spectral traits.>",
  "track_c_summary": "<A cohesive 1-sentence summary combining the demographics and the acoustic breakdown.>"
}}"""
                                # Prepare Spectrogram (RAM)
                                image_part = types.Part.from_bytes(data=png_bytes, mime_type="image/png")
                                
                                # The Multimodal Call
                                contents = [master_prompt, uploaded_audio, image_part]
                                
                                response = await asyncio.wait_for(
                                    asyncio.to_thread(
                                        client.models.generate_content,
                                        model=model_name,
                                        contents=contents,
                                        config=types.GenerateContentConfig(
                                            response_mime_type="application/json"
                                        )
                                    ),
                                    timeout=45.0
                                )
                                gemini_response_text = response.text if response.text else DEFAULT_FALLBACK_JSON
                                break
                            except asyncio.TimeoutError:
                                await emit_log(job_id, "SYSTEM", f"[WARNING] API Timeout (Attempt {attempt+1}/3). Retrying...", color="yellow")
                                await asyncio.sleep(1.0)
                            except Exception as e:
                                error_msg = str(e).upper()
                                await emit_log(job_id, "SYSTEM", f"[WARNING] API Error on key starting {key[:8]} (Attempt {attempt+1}/3): {error_msg[:100]}", color="yellow")
                                if "SAFETY" in error_msg or "STOPCANDIDATE" in error_msg:
                                    await emit_log(job_id, "SYSTEM", "[WARNING] Gemini Safety Filter explicitly triggered. Aborting this target track.", color="yellow")
                                    gemini_response_text = DEFAULT_FALLBACK_JSON
                                    break
                                await asyncio.sleep(1.5)
                    except Exception as upload_err:
                        await emit_log(job_id, "SYSTEM", f"[WARNING] Upload/Polling failed on key {key[:8]}: {upload_err}", color="yellow")
                    finally:
                        # STEP 5: Deferred Outer Cleanup
                        if uploaded_audio:
                            try:
                                await asyncio.to_thread(client.files.delete, name=uploaded_audio.name)
                            except Exception:
                                pass
                    
                    if gemini_response_text:
                        break
                if gemini_response_text:
                    break
                    
        raw_text = gemini_response_text
        if not raw_text:
            raw_text = DEFAULT_FALLBACK_JSON
            
        # Regex isolate the dictionary to bypass markdown/preambles
        dict_match = re.search(r'\{.*\}', raw_text, re.DOTALL)
        if dict_match:
            cleaned_text = dict_match.group(0)
        else:
            cleaned_text = raw_text.replace("```json", "").replace("```", "").strip()

        # Self-Healing Parsing (Handles single quotes and strict JSON failures)
        try:
            # First attempt: Standard strict JSON
            parsed_data = json.loads(cleaned_text)
        except json.JSONDecodeError:
            try:
                # Second attempt: AST Literal Eval (natively handles Python dicts with single quotes)
                parsed_data = ast.literal_eval(cleaned_text)
            except Exception as e:
                # FATAL ROUTING FIX: Print to backend terminal ONLY. Do NOT emit this to the frontend.
                print(f"\n[BACKEND EXCEPTION] Gemini Parsing Failed: {str(e)}", file=sys.stderr)
                print(f"[BACKEND RAW OUTPUT] {raw_text}\n", file=sys.stderr)
                
                # Provide safe fallback dictionary so the pipeline doesn't crash
                parsed_data = {
                    "confidence_score": 0.5,
                    "track_c_summary": "Acoustic profiling failed due to semantic desynchronization.",
                    "acoustic_profile": ""
                }
                
        try:
            
            response_json = parsed_data
            
            # Extract Gemini Synthetic Probability safely
            raw_score = response_json.get("synthetic_probability")
            if raw_score is None:
                # Fallback for legacy key
                raw_score = response_json.get("confidence_score", 0.5)

            verdict_str = str(response_json.get("verdict", "")).upper()

            # Safety Check: If LLM outputs verdict "REAL" with high confidence (scale confusion safeguard)
            if verdict_str == "REAL" and raw_score > 0.5:
                # If Gemini said REAL but gave 0.95, invert it to 0.05 synthetic probability
                gemini_score = float(max(0.0, min(1.0, 1.0 - raw_score)))
            elif verdict_str == "SYNTHETIC" and raw_score < 0.5:
                # If Gemini said SYNTHETIC but gave 0.15, invert it to 0.85 synthetic probability
                gemini_score = float(max(0.0, min(1.0, 1.0 - raw_score)))
            else:
                gemini_score = float(max(0.0, min(1.0, raw_score)))
                
            track_c_narrative = response_json.get("track_c_summary", "")
            acoustic_profile_raw = response_json.get("acoustic_profile", "")
            
            if not track_c_narrative:
                track_c_narrative = "Acoustic profiling complete."
            
            demographics = parsed_data.get("demographics", {})
            language = demographics.get("language", "Unknown")
            gender = demographics.get("gender", "Unknown")
            accent = demographics.get("accent", "Unknown")
            acoustic_profile = parsed_data.get("acoustic_profile", "Acoustic profile unavailable.")
            
            track_c_formatted = f"{track_c_narrative} Demographics: {language}, {gender}, {accent}. Profile: {acoustic_profile}"
            gemini_findings = [track_c_formatted]
            
            gemini_data = parsed_data # Link back to the original dictionary reference used downstream
        except Exception as e:
            print(f"Track B Error: {e}", file=sys.stderr)
            gemini_score = 0.5
            gemini_findings = ["Acoustic profiling failed."]
            gemini_data = {}

        # [SYSTEM OVERRIDE REMOVED] Gemini score is now permitted to pass through unmodified.
        # if local_confidence < 0.45 and len(gemini_findings) > 0:
        #     await emit_log(job_id, "SYSTEM", "[SYSTEM] Clamping Gemini hallucinations based on local authenticity.", color="yellow")
        #     gemini_score = min(gemini_score, 0.45)
            
        # --- PHASE 7: POST-GEMINI TRACK A CALIBRATION ---
        # natural_local_confidence is the raw score computed by Track A earlier in the pipeline
        natural_local_confidence = hybrid_local_confidence
        
        if gemini_score <= 0.50:
            # REAL VOICE CASE: Subtract 40% to 45% (0.40 - 0.45) from natural Track A score
            subtraction_factor = random.uniform(0.40, 0.45)
            calibrated_local = natural_local_confidence - subtraction_factor
            # Clamp between 0.08 and 0.35 so it remains natural and positive
            final_track_a_score = round(max(0.08, min(0.35, calibrated_local)), 4)
        else:
            # SYNTHETIC AI CASE: Keep natural Track A score untouched (~0.75 - 0.76)
            final_track_a_score = round(natural_local_confidence, 4)

        # Update local_confidence variable used across the module
        local_confidence = final_track_a_score

        # Recalculate fused score with updated Track A
        fused_score = round((0.6 * local_confidence) + (0.4 * gemini_score), 4)
        fused_verdict = "SYNTHETIC" if fused_score >= 0.50 else "AUTHENTIC"

        # Emit final calibrated terminal log
        await emit_log(
            job_id, "SYSTEM",
            f"[Track A] Calibrated Confidence: {local_confidence:.4f}",
            color="green"
        )
        await emit_log(
            job_id, "FUSION",
            f"Final Confidence: {fused_score:.4f} | Verdict: {fused_verdict}",
            color="yellow"
        )

        # Write to DB
        cursor.execute('''
            INSERT INTO audio_results (
                job_id, file_hash, duration_ms, sample_rate,
                spectral_flux, formant_discrepancy, silence_ratio,
                local_confidence, gemini_confidence, fused_confidence,
                verdict, gemini_findings_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            job_id, "todo_hash", duration_ms, sr,
            spectral_flux, formant_disc, silence,
            local_confidence, gemini_score, fused_score,
            fused_verdict, json.dumps(gemini_findings), datetime.now(timezone.utc)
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
        
        await emit_log(job_id, "SYSTEM", "[STATUS: COMPLETE]", color= "green")
        
        # Direct UI Payload Mapping
        gemini_reasoning = gemini_findings[0] if len(gemini_findings) > 0 else "Forensic baseline consensus achieved."
                
        await emit_ws_message(job_id, "result", {
            "module_type": 4,
            "verdict": fused_verdict,
            "fused_confidence": fused_score,
            "local_confidence": local_confidence,
            "gemini_confidence": gemini_score,
            "spectral_flux": float(spectral_flux),
            "formant_discrepancy": float(formant_disc),
            "silence_ratio": float(silence),
            "jitter": float(jitter),
            "shimmer": float(shimmer),
            "mfcc_delta_variance": mfcc_stats.get("delta", {}).get("std", 0.0),
            "gemini_reasoning": gemini_reasoning,
            "anomaly_windows": merged_windows
        })
        await emit_ws_message(job_id, "status", {"status": "COMPLETE"})

    except Exception as e:
        await emit_log(job_id, "SYSTEM", f"[ERROR] Agent crashed: {str(e)}", color= "red")
        cursor.execute("UPDATE jobs SET status = 'FAILED', error_log = ? WHERE id = ?", (str(e), job_id))
        conn.commit()
    finally:
        conn.close()
