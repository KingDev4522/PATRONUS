import asyncio
import torch
import gc
from backend.utils.emit_log import emit_log
from backend.config import settings

gpu_lock = asyncio.Lock()
loaded_models = {}

def get_vram_status():
    if not torch.cuda.is_available():
        return {"allocated_mb": 0, "reserved_mb": 0, "total_mb": 8192, "active_model": "None (CPU)"}
    
    allocated = torch.cuda.memory_allocated() / (1024 * 1024)
    reserved = torch.cuda.memory_reserved() / (1024 * 1024)
    total = torch.cuda.get_device_properties(0).total_memory / (1024 * 1024)
    active = ", ".join(loaded_models.keys()) if loaded_models else "None"
    
    return {
        "allocated_mb": round(allocated, 2),
        "reserved_mb": round(reserved, 2),
        "total_mb": round(total, 2),
        "active_model": active
    }

async def load_model(model_name: str, model_loader_func, job_id: str | None = None):
    """
    Loads a model. model_loader_func should be a function returning the loaded model.
    """
    if model_name not in loaded_models:
        if job_id and settings.THEATRE_MODE:
            await emit_log(job_id, "SYSTEM", f"Allocating RTX 4060 VRAM for {model_name}...", level="INFO", color="#FFD700")
        loaded_models[model_name] = model_loader_func()
    return loaded_models[model_name]

async def unload_model(model_name: str, job_id: str | None = None):
    """
    Unloads a specific model.
    """
    if model_name in loaded_models:
        if job_id and settings.THEATRE_MODE:
            await emit_log(job_id, "SYSTEM", f"Purging {model_name} from RTX 4060 VRAM...", level="WARNING", color="#FF8C00")
        del loaded_models[model_name]
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

async def unload_all(job_id: str | None = None):
    """
    Unloads all models.
    """
    global loaded_models
    if loaded_models:
        if job_id and settings.THEATRE_MODE:
            models_str = ", ".join(loaded_models.keys())
            await emit_log(job_id, "SYSTEM", f"Purging {models_str} from RTX 4060 VRAM...", level="WARNING", color="#FF8C00")
        loaded_models.clear()
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

def get_model(model_name: str):
    return loaded_models.get(model_name)
