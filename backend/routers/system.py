from fastapi import APIRouter
from backend.utils.vram_manager import get_vram_status

router = APIRouter(prefix="/api/system", tags=["system"])

@router.get("/gpu")
async def gpu_status():
    return get_vram_status()
