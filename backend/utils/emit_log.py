import json
import numpy as np
import time
from collections import defaultdict

# job_id -> list of log payloads
log_buffers = defaultdict(list)
# job_id -> list of active websocket connections
active_connections = defaultdict(list)
# job_id -> asyncio.Event for cancellation
cancel_events = {}

class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super().default(obj)

async def emit_ws_message(job_id: str, msg_type: str, payload: dict):
    message = {
        "type": msg_type,
        "job_id": job_id,
        "timestamp": time.time(),
        "payload": payload
    }
    
    if msg_type == "log":
        log_buffers[job_id].append(message)
        
    websockets = active_connections.get(job_id, [])
    for ws in websockets:
        try:
            try:
                serialized = json.dumps(message, cls=NumpyEncoder, allow_nan=False)
            except ValueError:
                # Fallback: replace NaN/Inf with 0.0 and re-serialize to prevent frontend JSON.parse crashes
                import math
                def sanitize(obj):
                    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
                        return 0.0
                    if isinstance(obj, dict):
                        return {k: sanitize(v) for k, v in obj.items()}
                    if isinstance(obj, list):
                        return [sanitize(i) for i in obj]
                    return obj
                serialized = json.dumps(sanitize(message), cls=NumpyEncoder)
                
            await ws.send_text(serialized)
        except Exception as e:
            print(f"[WebSocket Transport Error] Broadcast interrupted: {str(e)}")

import asyncio
from backend.config import settings

BLACKLISTED_KEYWORDS = [
    "API Timeout",
    "Retrying",
    "FAILED_PRECONDITION",
    "503",
    "429",
    "Connection Refused",
    "Traceback",
    "API Error",
    "Zombie connection severed",
    "Transient Error"
]

async def emit_log(job_id: str, tag: str, message: str, level: str = "INFO", color: str = "#E0E0E0"):
    # Path A (Backend Only): Firewall Check
    is_operational_warning = any(keyword.lower() in message.lower() for keyword in BLACKLISTED_KEYWORDS)
    if is_operational_warning:
        print(f"[BACKEND WARNING - FILTERED FROM UI] Job {job_id[:8]} | {message}")
        return
        
    # Path B (UI Safe): Route cleanly to WebSocket
    payload = {
        "level": level,
        "tag": tag,
        "message": message,
        "color": color
    }
    await emit_ws_message(job_id, "log", payload)
    
    if settings.THEATRE_MODE:
        await asyncio.sleep(0.08)

def get_job_logs(job_id: str):
    return log_buffers.get(job_id, [])

def register_ws(job_id: str, ws):
    active_connections[job_id].append(ws)

def unregister_ws(job_id: str, ws):
    if ws in active_connections.get(job_id, []):
        active_connections[job_id].remove(ws)
