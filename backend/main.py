from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from backend.routers import jobs, system
from backend.utils.emit_log import register_ws, unregister_ws
from backend.utils.db import mark_orphaned_jobs_failed
import torch
import shutil
import sys
import logging
import json
import asyncio
import os
from fastapi.staticfiles import StaticFiles
from backend.utils.emit_log import cancel_events
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Check FFmpeg
    if not shutil.which("ffmpeg"):
        logging.critical("CRITICAL: FFmpeg is not installed or not in PATH. Fast-failing.")
        sys.exit(1)
        
    # 2. Check CUDA
    if not torch.cuda.is_available():
        logging.critical("CRITICAL: CUDA is not available. Fast-failing. PATRONUS requires a GPU.")
        sys.exit(1)
        
    # 3. Clean up orphaned jobs
    mark_orphaned_jobs_failed()
    
    logging.info("Startup checks passed. System ready.")
    yield

app = FastAPI(title="PATRONUS API", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # For dev. In prod restrict to frontend domain.
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)
app.mount("/data/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

app.include_router(jobs.upload_router)
app.include_router(jobs.router)
app.include_router(system.router)



@app.websocket("/ws/live/{job_id}")
async def websocket_endpoint(websocket: WebSocket, job_id: str):
    await websocket.accept()
    register_ws(job_id, websocket)
    from backend.utils.emit_log import cancel_events
    import json
    import asyncio
    try:
        while True:
            data = await websocket.receive_text()
            try:
                parsed = json.loads(data)
                if parsed.get("action") == "cancel":
                    if job_id not in cancel_events:
                        cancel_events[job_id] = asyncio.Event()
                    cancel_events[job_id].set()
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        unregister_ws(job_id, websocket)
