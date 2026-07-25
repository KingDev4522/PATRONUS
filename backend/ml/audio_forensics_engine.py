import torch
import torchaudio
import librosa
import numpy as np
import io
import os
import gc
import sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import scipy.stats
import scipy.signal
from transformers import AutoFeatureExtractor, AutoModelForAudioClassification
def load_and_normalize(file_path: str, target_sr: int = 16000) -> tuple[torch.Tensor, int]:
    """
    Loads audio from any format, normalizes to target sample rate, mono.
    Uses torchaudio.load() with FFmpeg backend if available.
    """
    waveform, sr = torchaudio.load(file_path)
    if waveform.shape[0] > 1:
        waveform = torch.mean(waveform, dim=0, keepdim=True)
    if sr != target_sr:
        resampler = torchaudio.transforms.Resample(orig_freq=sr, new_freq=target_sr)
        waveform = resampler(waveform)
    return waveform, target_sr

def compute_mel_spectrogram_tensor(
    waveform: torch.Tensor, 
    sr: int, 
    n_mels: int = 128, 
    device: str = "cpu"
) -> torch.Tensor:
    """
    Computes log-scaled Mel-Spectrogram using torchaudio.transforms.MelSpectrogram.
    """
    waveform = waveform.to(device)
    mel_spectrogram = torchaudio.transforms.MelSpectrogram(
        sample_rate=sr,
        n_mels=n_mels,
        n_fft=1024,
        hop_length=512
    ).to(device)
    mel = mel_spectrogram(waveform)
    mel_db = torchaudio.transforms.AmplitudeToDB()(mel)
    return mel_db

def chunk_to_resnet_batch(
    mel_db: torch.Tensor, 
    window_ms: int, 
    sr: int, 
    device: str = "cpu"
) -> tuple[torch.Tensor, list[dict]]:
    """
    Slices the mel-spectrogram into non-overlapping 250ms windows.
    Each window is resized to 224x224, normalized to [0, 1],
    replicated to 3 channels -> [3, 224, 224].
    Returns (batch_tensor, window_metadata_list)
    """
    # Calculate frames per window
    # hop_length was 512.
    hop_length = 512
    frames_per_sec = sr / hop_length
    frames_per_window = int(frames_per_sec * (window_ms / 1000.0))
    
    total_frames = mel_db.shape[2]
    n_windows = total_frames // frames_per_window
    
    if n_windows == 0:
        # Pad if too small
        pad_size = frames_per_window - total_frames
        mel_db = torch.nn.functional.pad(mel_db, (0, 0, 0, pad_size))
        n_windows = 1
        
    batch_list = []
    window_metadata = []
    
    for i in range(n_windows):
        start_frame = i * frames_per_window
        end_frame = min(start_frame + frames_per_window, total_frames)
        
        # Extract the slice for this window
        slice_2d = mel_db[:, :, start_frame:end_frame]
        
        # Pad if the final window is too short
        if slice_2d.shape[2] < frames_per_window:
            pad_amount = frames_per_window - slice_2d.shape[2]
            slice_2d = torch.nn.functional.pad(slice_2d, (0, pad_amount), mode='constant', value=-80.0)

        # ---------------------------------------------------------
        # FIX 1: Voice Activity Detection (Silence Gate)
        # ---------------------------------------------------------
        # If the average dB of the chunk is below -60, it is dead silence or pure background noise.
        if slice_2d.mean().item() < -60.0:
            continue  # Drop this window entirely; do not feed noise to the CNN

        # Add batch dim [1, 1, 128, frames]
        slice_tensor = slice_2d.unsqueeze(0)
        
        # Resize to 224x224
        slice_resized = torch.nn.functional.interpolate(
            slice_tensor, size=(224, 224), mode='bilinear', align_corners=False
        )

        # ---------------------------------------------------------
        # FIX 2: Fixed dB Normalization (Replaces Min-Max)
        # ---------------------------------------------------------
        # Mel-Spectrograms from AmplitudeToDB generally range from -80.0 dB to 0.0 dB.
        # This maps the absolute scale to [0, 1] securely without destroying variance.
        slice_norm = (slice_resized - (-80.0)) / 80.0
        slice_norm = slice_norm.clamp(0.0, 1.0)
        
        # Ensure 1 channel [1, 1, 224, 224]
        batch_list.append(slice_norm)
        
        start_ms = (start_frame / frames_per_sec) * 1000
        end_ms = (end_frame / frames_per_sec) * 1000
        window_metadata.append({"start_ms": start_ms, "end_ms": end_ms})

    # Post-loop safety check: If ALL windows were silent, provide a neutral zero-tensor fallback
    if not batch_list:
        neutral_tensor = torch.zeros((1, 1, 224, 224), device=mel_db.device)
        batch_list.append(neutral_tensor)
        window_metadata.append({"start_ms": 0.0, "end_ms": float(window_ms)})
        
    batch_tensor = torch.cat(batch_list, dim=0).to(device)
    return batch_tensor, window_metadata

def classify_windows(
    batch_tensor: torch.Tensor, 
    model: torch.nn.Module,
    window_metadata: list[dict]
) -> list[dict]:
    """
    STATELESS - receives model via dependency injection.
    Runs inference on batch tensor.
    Returns merged list of dicts.
    """
    with torch.no_grad():
        outputs = model(batch_tensor)
        probs = torch.nn.functional.softmax(outputs, dim=1)
        
    # Assume class 1 is Synthetic
    synthetic_probs = probs[:, 1].cpu().tolist()
    
    results = []
    for i, meta in enumerate(window_metadata):
        results.append({
            "start_ms": meta["start_ms"],
            "end_ms": meta["end_ms"],
            "confidence": synthetic_probs[i],
            "is_synthetic": synthetic_probs[i] > 0.5
        })
    return results

def merge_contiguous_windows(
    windows: list[dict], 
    anomaly_type: str = "synthetic_artifact"
) -> list[dict]:
    if not windows:
        return []
        
    # Windows are already sorted chronologically
    merged = []
    current = windows[0].copy()
    current["anomaly_type"] = anomaly_type
    
    for i in range(1, len(windows)):
        nxt = windows[i]
        # If contiguous (with small tolerance)
        if abs(nxt["start_ms"] - current["end_ms"]) < 10:
            current["end_ms"] = nxt["end_ms"]
            # track maximum confidence
            current["confidence"] = max(current["confidence"], nxt["confidence"])
        else:
            merged.append(current)
            current = nxt.copy()
            current["anomaly_type"] = anomaly_type
            
    merged.append(current)
    
    # Assign colors
    for m in merged:
        # Default neon-red for synthetic_artifact
        m["color"] = "rgba(255,2,102,0.3)"
        
    return merged

def render_spectrogram_png(mel_db: torch.Tensor) -> bytes:
    """
    Renders mel-spectrogram as PNG byte stream.
    """
    mel_np = mel_db.squeeze().cpu().numpy()
    
    plt.figure(figsize=(10, 4), frameon=False)
    plt.imshow(mel_np, aspect='auto', origin='lower', cmap='magma')
    plt.axis('off')
    
    buf = io.BytesIO()
    plt.savefig(buf, format='png', bbox_inches='tight', pad_inches=0)
    plt.close()
    buf.seek(0)
    return buf.read()

# CPU-only Biometric features
def compute_spectral_flux(waveform_np: np.ndarray, sr: int) -> float:
    onset_env = librosa.onset.onset_strength(y=waveform_np, sr=sr)
    flux = np.mean(onset_env)
    # Normalize heuristically
    norm_flux = min(1.0, max(0.0, flux / 5.0))
    return float(norm_flux)

def compute_formant_discrepancy(waveform_np: np.ndarray, sr: int) -> float:
    try:
        a = librosa.lpc(waveform_np, order=16)
        raw_variance = float(np.var(a))
        capped_variance = min(2.5, raw_variance)
        return capped_variance / 2.5
    except:
        return 0.5

def compute_silence_ratio(waveform_np: np.ndarray, sr: int) -> float:
    rms = librosa.feature.rms(y=waveform_np)[0]
    silence_frames = np.sum(rms < 0.01)
    ratio = silence_frames / len(rms)
    return float(ratio)

def compute_jitter(waveform_np: np.ndarray, sr: int) -> float:
    # Essential boundary fix inside compute_jitter
    f0, voiced_flag, voiced_probs = librosa.pyin(waveform_np, fmin=65, fmax=2093, sr=sr)
    valid_f0 = f0[~np.isnan(f0) & (f0 > 0)]

    if len(valid_f0) < 2:
        return 0.0  # Safe fallback default for short or unvoiced audio entries

    # MP3 Armor: Apply median filter to wipe away MP3 compression spikes
    # before calculating pitch period differences
    kernel = min(5, len(valid_f0)) if len(valid_f0) % 2 == 1 else min(5, len(valid_f0) - 1)
    if kernel < 3:
        kernel = 3 if len(valid_f0) >= 3 else 1
    if kernel >= 3:
        smoothed_f0 = scipy.signal.medfilt(valid_f0, kernel_size=kernel)
    else:
        smoothed_f0 = valid_f0

    periods = 1.0 / smoothed_f0
    raw_jitter = float(np.mean(np.abs(np.diff(periods))) / np.mean(periods))
    capped_jitter = min(0.10, raw_jitter)
    return capped_jitter / 0.10

def compute_shimmer(waveform_np: np.ndarray, sr: int) -> float:
    # Safe boundary extraction for shimmer
    f0, voiced_flag, voiced_probs = librosa.pyin(waveform_np, fmin=65, fmax=2093, sr=sr)
    
    # Calculate amplitude envelope
    rms = librosa.feature.rms(y=waveform_np, frame_length=2048, hop_length=512)[0]
    
    # Align rms to pyin frames length
    min_len = min(len(rms), len(voiced_flag))
    rms = rms[:min_len]
    voiced_flag = voiced_flag[:min_len]
    
    valid_amps = rms[voiced_flag & (rms > 1e-4)]
    if len(valid_amps) < 2:
        return 0.0

    # MP3 Armor: Clip outlier amplitudes caused by lossy compression artifacts
    # IQR-based clipping removes micro-spikes that fake human shimmer
    q1 = np.percentile(valid_amps, 5)
    q3 = np.percentile(valid_amps, 95)
    valid_amps = np.clip(valid_amps, a_min=q1, a_max=q3)
    if len(valid_amps) < 2:
        return 0.0
        
    raw_shimmer = float(np.mean(np.abs(np.diff(valid_amps))) / np.mean(valid_amps))
    capped_shimmer = min(0.20, raw_shimmer)
    return capped_shimmer / 0.20

def compute_mfcc_dynamics(waveform_np: np.ndarray, sr: int) -> dict:
    mfcc = librosa.feature.mfcc(y=waveform_np, sr=sr, n_mfcc=13)
    delta = librosa.feature.delta(mfcc, order=1)
    delta2 = librosa.feature.delta(mfcc, order=2)
    
    def summarize(matrix):
        return {
            "mean": float(np.mean(matrix)),
            "std": float(np.std(matrix)),
            "skew": float(np.mean(scipy.stats.skew(matrix, axis=1, nan_policy='omit'))),
            "kurtosis": float(np.mean(scipy.stats.kurtosis(matrix, axis=1, nan_policy='omit')))
        }
        
    return {
        "mfcc": summarize(mfcc),
        "delta": summarize(delta),
        "delta2": summarize(delta2)
    }

def build_acoustic_data_matrix(metrics: dict) -> str:
    mfcc_dyn = metrics.get("mfcc_dynamics", {})
    mfcc = mfcc_dyn.get("mfcc", {"mean": 0.0, "std": 0.0, "skew": 0.0, "kurtosis": 0.0})
    delta = mfcc_dyn.get("delta", {"mean": 0.0, "std": 0.0, "skew": 0.0, "kurtosis": 0.0})
    delta2 = mfcc_dyn.get("delta2", {"mean": 0.0, "std": 0.0, "skew": 0.0, "kurtosis": 0.0})
    
    payload = f'''--- ACOUSTIC FORENSIC DATA SPECTRUM ---
[BIOLOGICAL INDICATORS]
- Jitter (Pitch Period Perturbation): {metrics.get("jitter", 0.0):.6f}
- Shimmer (Amplitude Intensity Variance): {metrics.get("shimmer", 0.0):.6f}

[MFCC CEPSTRAL COEFFICIENTS MOMENTS]
- MFCC Mean Vector: {mfcc["mean"]:.6f}
- MFCC Standard Deviation: {mfcc["std"]:.6f}
- MFCC Skewness: {mfcc["skew"]:.6f}
- MFCC Kurtosis: {mfcc["kurtosis"]:.6f}

[TRANSITIONAL DYNAMICS (VELOCITY & ACCELERATION)]
- Delta Mean: {delta["mean"]:.6f} | Delta-Delta Mean: {delta2["mean"]:.6f}
- Delta Variance: {delta["std"]:.6f} | Delta-Delta Variance: {delta2["std"]:.6f}
---------------------------------------
'''
    return payload

def run_wav2vec2_inference(raw_y: torch.Tensor, device: torch.device) -> float:
    """
    Dedicated Wav2Vec2 inference method for Track A.
    Slices raw audio into 4.0s chunks, evaluates deepfake probability, and averages top 3 threat scores.
    """
    try:
        # 1. Preprocess audio
        waveform_1d = raw_y
        sr = 16000
        
        chunk_size = int(4.0 * sr) # 64000
        total_samples = waveform_1d.shape[0]
        
        chunks = []
        if total_samples < chunk_size:
            # Dynamically pad single tensor to 64000
            pad_amount = chunk_size - total_samples
            chunk = torch.nn.functional.pad(waveform_1d, (0, pad_amount), mode='constant', value=0.0)
            chunks.append(chunk)
        else:
            for i in range(0, total_samples, chunk_size):
                chunk = waveform_1d[i:i+chunk_size]
                if chunk.shape[0] < chunk_size:
                    # Pad tail
                    pad_amount = chunk_size - chunk.shape[0]
                    chunk = torch.nn.functional.pad(chunk, (0, pad_amount), mode='constant', value=0.0)
                
                chunks.append(chunk)
            
        # 2. Load Model
        weights_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'weights')
        model_path = os.path.join(weights_dir, "wav2vec2_audio")
        
        processor = AutoFeatureExtractor.from_pretrained(model_path, local_files_only=True)
        model = AutoModelForAudioClassification.from_pretrained(model_path, local_files_only=True)
        
        model = model.to(device)
        if device.type == 'cuda':
            model = model.half()
            
        model.eval()
        
        threat_scores = []
        
        with torch.no_grad():
            for chunk in chunks:
                # 3. Inference
                inputs = processor(chunk.numpy(), sampling_rate=16000, return_tensors="pt")
                inputs = {k: v.to(device) for k, v in inputs.items()}
                
                if device.type == 'cuda':
                    for k, v in inputs.items():
                        if v.dtype == torch.float32:
                            inputs[k] = v.half()
                            
                outputs = model(**inputs)
                logits = outputs.logits
                probs = torch.nn.functional.softmax(logits, dim=-1)
                
                # Extract Class 0 (Spoof/Deepfake)
                spoof_prob = probs[0, 0].item()
                threat_scores.append(spoof_prob)
                
                # Clean up chunk tensors
                del inputs, outputs, logits, probs
                
        # 4. Scoring
        threat_scores.sort(reverse=True)
        top_k = min(3, len(threat_scores))
        top_scores = threat_scores[:top_k]
        final_score = sum(top_scores) / top_k
        
        # Explicit VRAM cleanup
        del model, processor, chunks, waveform_1d
        gc.collect()
        if device.type == 'cuda':
            torch.cuda.empty_cache()
            
        return float(max(0.0, min(1.0, final_score)))
        
    except Exception as e:
        print(f"\\n[BACKEND EXCEPTION] Wav2Vec2 Inference Failed: {str(e)}", file=sys.stderr)
        return 0.5  # Neutral fallback
