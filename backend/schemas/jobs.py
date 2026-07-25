from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class JobResponse(BaseModel):
    id: str
    module_type: int
    status: str
    created_at: datetime
    error_log: Optional[str] = None

class TextTokenFlag(BaseModel):
    char_start: int
    char_end: int
    flag_type: str        # 'low_perplexity' | 'phishing_urgency' | 'boilerplate' | 'credential_harvest'
    severity: str         # 'HIGH' | 'MEDIUM' | 'LOW'
    explanation: str
    color: str

class EmailHeaders(BaseModel):
    from_addr: Optional[str]
    reply_to: Optional[str]
    return_path: Optional[str]
    subject: Optional[str]
    spf: Optional[str]       # 'PASS' | 'FAIL' | 'NONE'
    dkim: Optional[str]
    dmarc: Optional[str]
    domain_mismatch: bool

class TextAnalysisResult(BaseModel):
    job_id: str
    file_hash: str
    input_type: str           # 'plaintext' | 'eml'
    body_text: str            
    perplexity: float
    burstiness: float
    boilerplate_score: float
    local_confidence: float
    gemini_confidence: float
    fused_confidence: float
    verdict: str
    token_flags: list[TextTokenFlag]
    gemini_findings: list[dict]
    email_headers: Optional[EmailHeaders]

class AudioAnomalyWindow(BaseModel):
    start_ms: float
    end_ms: float
    anomaly_type: str       # 'phase_discontinuity' | 'vocoder_fingerprint' | 'unnatural_silence' | 'pitch_anomaly'
    confidence: float
    color: str

class AudioAnalysisResult(BaseModel):
    job_id: str
    file_hash: str
    duration_ms: float
    sample_rate: int
    spectral_flux: float
    formant_discrepancy: float
    silence_ratio: float
    local_confidence: float
    gemini_confidence: float
    fused_confidence: float
    verdict: str
    anomaly_windows: list[AudioAnomalyWindow]
    gemini_findings: list[dict]
