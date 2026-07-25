from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from backend.schemas.jobs import JobResponse
from backend.utils.db import get_db_connection
from backend.utils.file_validator import validate_file
from backend.utils.emit_log import get_job_logs
import uuid
import os
import shutil
import hashlib
from datetime import datetime, timezone
from fastapi import BackgroundTasks
from fastapi.responses import StreamingResponse
from fastapi import Request
from backend.ml.mod1_pipeline import run_module1_pipeline
from backend.ml.mod2_pipeline import run_module2_pipeline
from backend.ml.mod3_pipeline import run_module3_pipeline
from backend.ml.mod4_pipeline import run_module4_pipeline
from backend.ml.mod5_pipeline import run_module5_pipeline

router = APIRouter(prefix="/api/jobs", tags=["jobs"])
upload_router = APIRouter(prefix="/api/upload", tags=["upload"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 'data', 'uploads')
os.makedirs(UPLOAD_DIR, exist_ok=True)

@upload_router.post("", response_model=JobResponse)
async def upload_file(module_type: int, background_tasks: BackgroundTasks, file: UploadFile = File(...)):
    if module_type not in [1, 2, 3, 4, 5]:
        raise HTTPException(status_code=400, detail="Invalid module type.")
    
    job_id = str(uuid.uuid4())
    file_extension = os.path.splitext(file.filename or "")[1]
    file_path = os.path.join(UPLOAD_DIR, f"{job_id}{file_extension}")
    
    sha256_hash = hashlib.sha256()
    with open(file_path, "wb") as buffer:
        while chunk := file.file.read(8192):
            sha256_hash.update(chunk)
            buffer.write(chunk)
            
    file_hash = sha256_hash.hexdigest()
        
    try:
        validate_file(file_path, module_type)
    except ValueError as e:
        os.remove(file_path)
        raise HTTPException(status_code=400, detail=str(e))
        
    conn = get_db_connection()
    cursor = conn.cursor()
    created_at = datetime.now(timezone.utc)
    cursor.execute(
        "INSERT INTO jobs (id, module_type, status, created_at, file_hash, file_path) VALUES (?, ?, ?, ?, ?, ?)",
        (job_id, module_type, 'PENDING', created_at, file_hash, file_path)
    )
    conn.commit()
    conn.close()
    
    # Dispatch processing task
    if module_type == 1:
        background_tasks.add_task(run_module1_pipeline, job_id, file_path)
    elif module_type == 2:
        background_tasks.add_task(run_module2_pipeline, job_id, file_path)
    elif module_type == 3:
        background_tasks.add_task(run_module3_pipeline, job_id, file_path)
    elif module_type == 4:
        background_tasks.add_task(run_module4_pipeline, job_id, file_path)
    elif module_type == 5:
        background_tasks.add_task(run_module5_pipeline, job_id, file_path)
    
    return JobResponse(id=job_id, module_type=module_type, status='PENDING', created_at=created_at)

@router.get("/{job_id}", response_model=JobResponse)
async def get_job(job_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row:
        raise HTTPException(status_code=404, detail="Job not found")
        
    return JobResponse(
        id=row['id'],
        module_type=row['module_type'],
        status=row['status'],
        created_at=row['created_at'],
        error_log=row['error_log']
    )

@router.get("/{job_id}/logs")
async def get_logs(job_id: str):
    logs = get_job_logs(job_id)
    return {"logs": logs}
    
@router.get("/{job_id}/result")
async def get_result(job_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Check if job is module 2 or 3
    cursor.execute("SELECT module_type, status FROM jobs WHERE id = ?", (job_id,))
    job_row = cursor.fetchone()
    
    if not job_row:
        conn.close()
        raise HTTPException(status_code=404, detail="Job not found")
        
    if job_row['status'] != 'COMPLETE':
        conn.close()
        raise HTTPException(status_code=400, detail="Job not complete")
        
    if job_row['module_type'] == 1:
        cursor.execute("SELECT * FROM video_results WHERE job_id = ?", (job_id,))
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="Result not found")
            
        cursor.execute("SELECT * FROM video_frames WHERE job_id = ? ORDER BY frame_index ASC", (job_id,))
        frames_rows = cursor.fetchall()
        
        cursor.execute("SELECT * FROM audio_anomaly_windows WHERE job_id = ?", (job_id,))
        windows_rows = cursor.fetchall()
        conn.close()
        
        import json
        frames = []
        for r in frames_rows:
            frames.append({
                "frame_index": r["frame_index"],
                "timestamp_ms": r["timestamp_ms"],
                "bbox_x": r["bbox_x"],
                "bbox_y": r["bbox_y"],
                "bbox_w": r["bbox_w"],
                "bbox_h": r["bbox_h"],
                "face_detected": bool(r["face_detected"]),
                "confidence": r["confidence"],
                "face_score": r["face_score"],
                "scene_score": r["scene_score"],
                "heatmap": json.loads(r["heatmap_json"]) if r["heatmap_json"] else []
            })
            
        audio_anomaly_windows = []
        for r in windows_rows:
            audio_anomaly_windows.append({
                "start_ms": r["start_ms"],
                "end_ms": r["end_ms"],
                "anomaly_type": r["anomaly_type"],
                "confidence": r["confidence"],
                "color": r["color"]
            })
            
        return {
            "job_id": row['job_id'],
            "file_hash": row['file_hash'],
            "duration_ms": row['duration_ms'],
            "fps_extracted": row['fps_extracted'],
            "total_frames": row['total_frames'],
            "audio_available": bool(row['audio_available']),
            "visual_confidence": row['visual_confidence'],
            "audio_confidence": row['audio_confidence'],
            "gemini_confidence": row['gemini_confidence'],
            "fused_confidence": row['fused_confidence'],
            "verdict": row['verdict'],
            "frames": frames,
            "audio_anomaly_windows": audio_anomaly_windows,
            "gemini_findings": json.loads(row['gemini_findings_json']) if row['gemini_findings_json'] else []
        }
    elif job_row['module_type'] == 2:
        cursor.execute("SELECT * FROM image_results WHERE job_id = ?", (job_id,))
        row = cursor.fetchone()
        conn.close()
        
        if not row:
            raise HTTPException(status_code=404, detail="Result not found")
            
        import json
        return {
            "job_id": row['job_id'],
            "file_hash": row['file_hash'],
            "freq_anomaly_grid": json.loads(row['freq_anomaly_json']) if row['freq_anomaly_json'] else [],
            "semantic_findings": json.loads(row['semantic_anomaly_json']) if row['semantic_anomaly_json'] else [],
            "local_confidence": row['local_confidence'],
            "gemini_confidence": row['gemini_confidence'],
            "fused_confidence": row['fused_confidence'],
            "verdict": row['verdict'],
            "exif_data": json.loads(row['exif_json']) if row['exif_json'] else None
        }
    elif job_row['module_type'] == 3:
        cursor.execute("SELECT * FROM text_results WHERE job_id = ?", (job_id,))
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="Result not found")
            
        cursor.execute("SELECT * FROM text_token_flags WHERE job_id = ?", (job_id,))
        flags_rows = cursor.fetchall()
        conn.close()
        
        import json
        token_flags = []
        for r in flags_rows:
            token_flags.append({
                "char_start": r["char_start"],
                "char_end": r["char_end"],
                "flag_type": r["flag_type"],
                "severity": r["severity"],
                "explanation": r["explanation"],
                "color": r["color"]
            })
            
        return {
            "job_id": row['job_id'],
            "file_hash": row['file_hash'],
            "input_type": row['input_type'],
            "body_text": row['body_text'],
            "perplexity": row['perplexity'],
            "burstiness": row['burstiness'],
            "boilerplate_score": row['boilerplate_score'],
            "local_confidence": row['local_confidence'],
            "gemini_confidence": row['gemini_confidence'],
            "fused_confidence": row['fused_confidence'],
            "verdict": row['verdict'],
            "token_flags": token_flags,
            "gemini_findings": json.loads(row['gemini_findings_json']) if row['gemini_findings_json'] else [],
            "email_headers": json.loads(row['email_headers_json']) if row['email_headers_json'] else None
        }
    elif job_row['module_type'] == 4:
        cursor.execute("SELECT * FROM audio_results WHERE job_id = ?", (job_id,))
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="Result not found")
            
        cursor.execute("SELECT * FROM audio_anomaly_windows WHERE job_id = ?", (job_id,))
        windows_rows = cursor.fetchall()
        conn.close()
        
        import json
        anomaly_windows = []
        for r in windows_rows:
            anomaly_windows.append({
                "start_ms": r["start_ms"],
                "end_ms": r["end_ms"],
                "anomaly_type": r["anomaly_type"],
                "confidence": r["confidence"],
                "color": r["color"]
            })
            
        return {
            "job_id": row['job_id'],
            "file_hash": row['file_hash'],
            "duration_ms": row['duration_ms'],
            "sample_rate": row['sample_rate'],
            "spectral_flux": row['spectral_flux'],
            "formant_discrepancy": row['formant_discrepancy'],
            "silence_ratio": row['silence_ratio'],
            "local_confidence": row['local_confidence'],
            "gemini_confidence": row['gemini_confidence'],
            "fused_confidence": row['fused_confidence'],
            "verdict": row['verdict'],
            "anomaly_windows": anomaly_windows,
            "gemini_findings": json.loads(row['gemini_findings_json']) if row['gemini_findings_json'] else [],
            "gemini_reasoning": "Forensic baseline consensus achieved."
        }
    elif job_row['module_type'] == 5:
        cursor.execute("SELECT * FROM documents WHERE job_id = ?", (job_id,))
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="Result not found")
            
        cursor.execute("SELECT * FROM doc_asset_checks WHERE job_id = ?", (job_id,))
        asset_rows = cursor.fetchall()
        
        cursor.execute("SELECT * FROM doc_math_discrepancies WHERE job_id = ?", (job_id,))
        math_rows = cursor.fetchall()
        
        cursor.execute("SELECT * FROM doc_layout_anomalies WHERE job_id = ?", (job_id,))
        layout_rows = cursor.fetchall()
        conn.close()
        
        import json
        asset_checks = []
        for r in asset_rows:
            asset_checks.append({
                "asset_index": r["asset_index"],
                "page_number": r["page_number"],
                "width": r["width"],
                "height": r["height"],
                "dct_score": r["dct_score"],
                "is_pasted": bool(r["is_pasted"])
            })
            
        math_discrepancies = []
        for r in math_rows:
            math_discrepancies.append({
                "page": r["page"],
                "location": r["location"],
                "expected_value": r["expected_value"],
                "found_value": r["found_value"],
                "severity": r["severity"]
            })
            
        layout_anomalies = []
        for r in layout_rows:
            layout_anomalies.append({
                "page": r["page"],
                "description": r["description"],
                "severity": r["severity"]
            })
            
        return {
            "job_id": row['job_id'],
            "file_hash": row['file_hash'],
            "file_type": row['file_type'],
            "page_count": row['page_count'],
            "text_layer_hash": row['text_layer_hash'],
            "local_confidence": row['local_confidence'],
            "gemini_confidence": row['gemini_confidence'],
            "fused_confidence": row['fused_confidence'],
            "nlp_perplexity": row['nlp_perplexity'] if 'nlp_perplexity' in row.keys() else None,
            "nlp_burstiness": row['nlp_burstiness'] if 'nlp_burstiness' in row.keys() else None,
            "verdict": row['verdict'],
            "asset_checks": asset_checks,
            "math_discrepancies": math_discrepancies,
            "layout_anomalies": layout_anomalies,
            "gemini_reasoning": row['gemini_reasoning'] or "Document forensic baseline consensus achieved."
        }
    else:
        conn.close()
        raise HTTPException(status_code=501, detail="Result schema not implemented for this module")
        
from fastapi.responses import FileResponse

@router.get("/{job_id}/image")
async def get_image(job_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT file_path FROM jobs WHERE id = ?", (job_id,))
    job_row = cursor.fetchone()
    conn.close()
    
    if not job_row or not job_row['file_path']:
        raise HTTPException(status_code=404, detail="Image not found")
        
    return FileResponse(job_row['file_path'])

@router.get("/{job_id}/audio")
async def get_audio(job_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT file_path FROM jobs WHERE id = ?", (job_id,))
    job_row = cursor.fetchone()
    conn.close()
    
    if not job_row or not job_row['file_path']:
        raise HTTPException(status_code=404, detail="Audio not found")
        
    return FileResponse(job_row['file_path'])

def send_bytes_range_requests(file_path: str, start: int, end: int, chunk_size: int = 8192):
    with open(file_path, mode="rb") as f:
        f.seek(start)
        while (pos := f.tell()) <= end:
            read_size = min(chunk_size, end + 1 - pos)
            yield f.read(read_size)

@router.get("/{job_id}/video")
async def get_video(job_id: str, request: Request):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT file_path FROM jobs WHERE id = ?", (job_id,))
    job_row = cursor.fetchone()
    conn.close()
    
    if not job_row or not job_row['file_path']:
        raise HTTPException(status_code=404, detail="Video not found")
        
    file_path = job_row['file_path']
    file_size = os.stat(file_path).st_size
    
    range_header = request.headers.get("Range", "")
    
    if range_header:
        # e.g., bytes=0-
        byte_range = range_header.replace("bytes=", "").split("-")
        start = int(byte_range[0])
        end = int(byte_range[1]) if byte_range[1] else file_size - 1
        
        headers = {
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Accept-Ranges": "bytes",
            "Content-Length": str(end - start + 1),
            "Content-Type": "video/mp4",
        }
        
        return StreamingResponse(
            send_bytes_range_requests(file_path, start, end),
            status_code=206,
            headers=headers
        )
    else:
        headers = {
            "Accept-Ranges": "bytes",
            "Content-Length": str(file_size),
            "Content-Type": "video/mp4",
        }
        return StreamingResponse(
            open(file_path, "rb"),
            headers=headers
        )
