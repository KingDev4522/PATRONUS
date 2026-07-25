from pydantic import BaseModel
from typing import List, Optional

class GeminiFinding(BaseModel):
    row: int
    col: int
    description: str
    severity: str

class ImageAnalysisResult(BaseModel):
    job_id: str
    file_hash: str
    image_category: Optional[str] = "Unknown"
    ela_grid: list[list[float]]  # 5x5
    semantic_findings: list[GeminiFinding]
    ela_score: float
    dct_score: float
    diffusion_score: float
    deepfake_score: float
    gemini_score: float
    verdict: str
    final_reasoning: str
    exif_data: Optional[dict] = None
