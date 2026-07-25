from google import genai
from google.genai import types
from backend.config import settings
import os
import asyncio
import re as _re
import json as _json
import time
import json
from google.genai import errors

# Extract all keys securely via Pydantic settings
raw_keys = settings.GEMINI_API_KEYS or settings.GEMINI_API_KEY or ""
API_KEYS = [k.strip() for k in raw_keys.split(",") if k.strip()]

DEFAULT_FALLBACK_JSON = json.dumps({
    "verdict": "UNDETERMINED",
    "confidence": 0.5,
    "summary": "Cloud AI analysis currently unavailable due to severe high-volume server limits. Local deep learning signatures remain operational.",
    "biometric_anomalies": ["Cloud track offline"]
})

# High-availability dynamic model routing
MODELS = ['gemini-flash-latest']

PROMPTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'prompts')

def load_prompt(prompt_filename: str, **kwargs) -> str:
    path = os.path.join(PROMPTS_DIR, prompt_filename)
    if not os.path.exists(path):
        raise FileNotFoundError(f"Prompt template {prompt_filename} not found.")
    with open(path, 'r', encoding='utf-8') as f:
        template = f.read()
    
    # Defense in Depth: Only format if kwargs are actually provided.
    # This prevents str.format() from crashing on raw JSON braces if no variables are being injected.
    if kwargs:
        return template.format(**kwargs)
    return template

# ============================================================
# JSON Extraction Utility
# ============================================================
def extract_gemini_json(raw_text: str) -> dict | None:
    """Safely extracts JSON using a Two-Pass strategy with strict=False."""
    try:
        # 1. Strip markdown code blocks
        clean_text = _re.sub(r'```json\s*', '', raw_text, flags=_re.IGNORECASE)
        clean_text = _re.sub(r'```\s*', '', clean_text)
        clean_text = clean_text.strip()
        
        # 2. Find the start of the JSON object
        start_idx = clean_text.find('{')
        if start_idx == -1:
            print("[JSON SANITIZER ERROR] No JSON brackets found.")
            return None
            
        # Slice off any leading conversational text before the first bracket
        clean_text = clean_text[start_idx:]

        # PASS 1: Native parsing using raw_decode to ignore trailing garbage
        try:
            import json
            
            decoder = json.JSONDecoder(strict=False)
            obj, _ = decoder.raw_decode(clean_text)
            return obj
        except _json.JSONDecodeError as e1:
            print(f"[JSON SANITIZER DEBUG] Pass 1 failed: {e1}. Attempting Pass 2 Fallback.")
            
            # PASS 2: Surgical escape ONLY if Pass 1 fails. 
            # We explicitly do NOT blindly replace '\n' as it destroys structural formatting.
            clean_text_fallback = clean_text.replace('\r', '').replace('\t', '    ')
            return _json.loads(clean_text_fallback, strict=False)
            
    except Exception as e:
        print(f"[JSON SANITIZER ERROR] Final parsing failure: {e}")
        return None
# ============================================================
# Module 1 & 2: Image Analysis
# ============================================================
async def analyze_with_gemini(prompt: str, image_path: str | None = None) -> str:
    if settings.LOCAL_ONLY or not API_KEYS:
        return DEFAULT_FALLBACK_JSON

    for model_name in MODELS:
        for key in API_KEYS:
            client = genai.Client(api_key=key)
            # Prepare contents per client instance since upload is client-specific
            contents: list = [prompt]
            if image_path:
                try:
                    with open(image_path, "rb") as f:
                        image_bytes = f.read()
                    
                    mime_type = "image/png" if image_path.lower().endswith(".png") else "image/jpeg"
                    
                    contents.append(
                        types.Part.from_bytes(
                            data=image_bytes,
                            mime_type=mime_type
                        )
                    )
                except Exception as e:
                    print(f"File loading failed for key: {e}")
                    continue

            for attempt in range(3):
                try:
                    response = await asyncio.wait_for(
                        asyncio.to_thread(
                            client.models.generate_content,
                            model=model_name,
                            contents=contents,
                            config=types.GenerateContentConfig(
                                response_mime_type="application/json"
                            )
                        ),
                        timeout=60.0
                    )
                    return response.text if response.text else DEFAULT_FALLBACK_JSON
                except asyncio.TimeoutError:
                    print(f"[TRY FAIL] API Key {key[:10]}... timed out after 20 seconds (Zombie Connection severed). Rotating...")
                    await asyncio.sleep(1.0)
                    continue
                except Exception as e:
                    error_msg = str(e).upper()
                    print(f"[TRY FAIL] Key starting {key[:8]} failed on {model_name} (Attempt {attempt+1}/3): {error_msg[:100]}")
                    if "SAFETY" in error_msg or "STOPCANDIDATE" in error_msg or "400" in error_msg:
                        return DEFAULT_FALLBACK_JSON
                    await asyncio.sleep(1.5)
                    continue

    return DEFAULT_FALLBACK_JSON

# ============================================================
# Module 3: Text/NLP Analysis
# ============================================================
async def analyze_text_with_gemini(prompt: str, text_body: str) -> str:
    if settings.LOCAL_ONLY or not API_KEYS:
        return DEFAULT_FALLBACK_JSON

    full_prompt = f"{prompt}\n\n--- TEXT PAYLOAD ---\n{text_body}"
    contents: list = [full_prompt]

    # True exhaustive fallback loop across all assets
    for model_name in MODELS:
        for key in API_KEYS:
            client = genai.Client(api_key=key)
            for attempt in range(3):
                try:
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
                    if response and response.text:
                        return response.text
                    
                except asyncio.TimeoutError:
                    print(f"[TRY FAIL] API Key {key[:10]}... timed out after 20 seconds (Zombie Connection severed). Rotating...")
                    await asyncio.sleep(1.0)
                    continue
                except Exception as e:
                    error_msg = str(e).upper()
                    print(f"[TRY FAIL] Key starting {key[:8]} failed on {model_name} (Attempt {attempt+1}/3): {error_msg[:100]}")
                    
                    # Handle severe safety triggers directly as fallback JSON strings
                    if "SAFETY" in error_msg or "STOPCANDIDATE" in error_msg:
                        print("[WARNING] Gemini Safety Filter explicitly triggered. Aborting this target track.")
                        return '{"confidence": 0.5, "reasoning": "Gemini safety filter triggered due to sensitive content. Relying entirely on local NLP signatures."}'
                    
                    # For all connection/quota issues (503, 429, etc.), log it and wait asynchronously
                    # CRITICAL: We do NOT return fallback data here. We await and allow the loop to continue to the next key!
                    await asyncio.sleep(1.5)
                    continue

    # Ultimate fallback ONLY reached when every model and key has completely failed
    print("[CRITICAL] All Gemini API keys and backup models are officially exhausted.")
    return DEFAULT_FALLBACK_JSON

# ============================================================
# Module 4: Audio Forensics (spectrogram PNG bytes)
# ============================================================
async def analyze_audio_with_gemini(prompt: str, png_bytes: bytes) -> str:
    if settings.LOCAL_ONLY or not API_KEYS:
        return DEFAULT_FALLBACK_JSON

    # Use the new inline byte-data syntax for raw image bytes
    contents: list = [
        prompt,
        types.Part.from_bytes(
            data=png_bytes,
            mime_type="image/png"
        )
    ]

    for model_name in MODELS:
        for key in API_KEYS:
            client = genai.Client(api_key=key)
            for attempt in range(3):
                try:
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
                    return response.text if response.text else DEFAULT_FALLBACK_JSON
                except asyncio.TimeoutError:
                    print(f"[TRY FAIL] API Key {key[:10]}... timed out after 20 seconds (Zombie Connection severed). Rotating...")
                    await asyncio.sleep(1.0)
                    continue
                except Exception as e:
                    error_msg = str(e).upper()
                    print(f"[TRY FAIL] Key starting {key[:8]} failed on {model_name} (Attempt {attempt+1}/3): {error_msg[:100]}")
                    
                    if "SAFETY" in error_msg or "STOPCANDIDATE" in error_msg:
                        print("[WARNING] Gemini Safety Filter explicitly triggered. Aborting this target track.")
                        return DEFAULT_FALLBACK_JSON
                    
                    await asyncio.sleep(1.5)
                    continue

    return DEFAULT_FALLBACK_JSON

# ============================================================
# Module 5: Document Forensics (PDF pages + text)
# ============================================================
async def analyze_document_with_gemini(prompt: str, page_image_paths: list[str] | None = None, text_payload: str | None = None) -> str:
    """Analyze document pages (images or text) with Gemini for forensic audit."""
    if settings.LOCAL_ONLY or not API_KEYS:
        return DEFAULT_FALLBACK_JSON

    for model_name in MODELS:
        for key in API_KEYS:
            client = genai.Client(api_key=key)
            contents: list = [prompt]
            if page_image_paths:
                upload_failed = False
                for img_path in page_image_paths:
                    try:
                        uploaded = await asyncio.to_thread(client.files.upload, file=img_path)
                        contents.append(uploaded)
                    except Exception as e:
                        print(f"File upload failed for key: {e}")
                        upload_failed = True
                        break
                if upload_failed:
                    continue

            if text_payload:
                contents.append(f"\n\n--- DOCUMENT TEXT PAYLOAD ---\n{text_payload}")

            for attempt in range(3):
                try:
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
                    return response.text if response.text else DEFAULT_FALLBACK_JSON
                except asyncio.TimeoutError:
                    print(f"[TRY FAIL] API Key {key[:10]}... timed out after 20 seconds (Zombie Connection severed). Rotating...")
                    await asyncio.sleep(1.0)
                    continue
                except Exception as e:
                    error_msg = str(e).upper()
                    print(f"[TRY FAIL] Key starting {key[:8]} failed on {model_name} (Attempt {attempt+1}/3): {error_msg[:100]}")
                    
                    if "SAFETY" in error_msg or "STOPCANDIDATE" in error_msg:
                        print("[WARNING] Gemini Safety Filter explicitly triggered. Aborting this target track.")
                        return DEFAULT_FALLBACK_JSON
                    
                    await asyncio.sleep(1.5)
                    continue

    return DEFAULT_FALLBACK_JSON

# ============================================================
# Module 2: Video Analysis (frame images)
# ============================================================
async def analyze_video_with_gemini(prompt: str, video_path: str) -> str:
    if settings.LOCAL_ONLY or not API_KEYS:
        return DEFAULT_FALLBACK_JSON

    for model_name in MODELS:
        for key in API_KEYS:
            client = genai.Client(api_key=key)
            try:
                # 1. Native Video Upload
                video_file = await asyncio.to_thread(client.files.upload, file=video_path)
                
                # 2. Polling Loop (Google takes time to process audio/video streams)
                while video_file.state and video_file.state.name == "PROCESSING":
                    await asyncio.sleep(2)
                    # Refresh the file state
                    video_file = await asyncio.to_thread(client.files.get, name=str(video_file.name))
                    
                if video_file.state and video_file.state.name == "FAILED":
                    raise ValueError("Gemini backend failed to process the video file.")
                    
                # 3. Model Execution
                for attempt in range(3):
                    try:
                        response = await asyncio.wait_for(
                            asyncio.to_thread(
                                client.models.generate_content,
                                model=model_name,
                                contents=[prompt, video_file], # type: ignore
                                config=types.GenerateContentConfig(
                                    response_mime_type="application/json"
                                )
                            ),
                            timeout=60.0
                        )
                        return response.text if response.text else DEFAULT_FALLBACK_JSON
                    except asyncio.TimeoutError:
                        print(f"[TRY FAIL] API Key {key[:10]}... timed out. Rotating...")
                        await asyncio.sleep(1.0)
                        continue
                    except Exception as e:
                        error_msg = str(e).upper()
                        if "429" in error_msg or "503" in error_msg or "404" in error_msg:
                            print(f"[FALLBACK] Model {model_name} unavailable ({error_msg[:80]}), retrying... attempt {attempt+1}/3")
                            await asyncio.sleep(1.5)
                            continue
                        if "SAFETY" in error_msg or "400" in error_msg:
                            print("[WARNING] Gemini Safety Filter triggered. Bypassing to local CNN...")
                            return DEFAULT_FALLBACK_JSON
                        return DEFAULT_FALLBACK_JSON
            finally:
                # 4. Mandatory Cloud Cleanup to prevent storage leaks
                try:
                    if 'video_file' in locals():
                        await asyncio.to_thread(client.files.delete, name=str(video_file.name))
                except Exception:
                    pass

    return DEFAULT_FALLBACK_JSON
