import os
import torch
import numpy as np
import torchaudio
from transformers import AutoFeatureExtractor, AutoModelForAudioClassification

WEIGHTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'weights')

def get_vad_model():
    """
    Loads Silero VAD via PyTorch Hub.
    Returns (vad_model, get_speech_timestamps).
    """
    vad_model, utils = torch.hub.load(
        repo_or_dir='snakers4/silero-vad', 
        model='silero_vad', 
        force_reload=False
    )
    get_speech_timestamps = utils[0]
    return vad_model, get_speech_timestamps

def get_wav2vec2_model():
    """
    Loads Wav2Vec2 Transformer from local weights directory.
    Casts to FP16 and CUDA for VRAM efficiency.
    """
    model_path = os.path.join(WEIGHTS_DIR, "wav2vec2_audio")
    
    processor = AutoFeatureExtractor.from_pretrained(model_path, local_files_only=True)
    model = AutoModelForAudioClassification.from_pretrained(model_path, local_files_only=True)
    
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = model.to(device)
    
    if torch.cuda.is_available():
        model = model.half()
        
    model.eval()
    model.processor = processor
    return model

def run_wav2vec2_inference(waveform: torch.Tensor, vad_model, get_speech_timestamps, wav2vec2_model) -> float:
    """
    1. Slices 16kHz audio into 4.0s (64,000 samples) chunks.
    2. Runs Silero VAD on each chunk. Discards silence.
    3. Runs Wav2Vec2 on speech chunks.
    4. Averages top 3 threat scores.
    """
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    processor = wav2vec2_model.processor
    
    # Squeeze out channel dim if it's [1, N] -> [N]
    waveform_1d = waveform.squeeze()
    
    sample_rate = 16000
    chunk_size = int(4.0 * sample_rate) # 64000
    
    total_samples = waveform_1d.shape[0]
    chunks = []
    
    for i in range(0, total_samples, chunk_size):
        chunk = waveform_1d[i:i + chunk_size]
        if chunk.shape[0] < chunk_size:
            # Pad the last chunk if needed
            if chunk.shape[0] < sample_rate:
                continue # Discard if less than 1s
            pad_amount = chunk_size - chunk.shape[0]
            chunk = torch.nn.functional.pad(chunk, (0, pad_amount))
            
        chunks.append(chunk)
        
    threat_scores = []
    
    for chunk in chunks:
        speech_timestamps = get_speech_timestamps(chunk, vad_model, sampling_rate=16000)
        
        if not speech_timestamps:
            continue # No speech detected, skip
            
        # Has speech, run Wav2Vec2
        inputs = processor(chunk.numpy(), sampling_rate=16000, return_tensors="pt")
        inputs = {k: v.to(device) for k, v in inputs.items()}
        
        if torch.cuda.is_available():
            # Cast float inputs to half
            for k, v in inputs.items():
                if v.dtype == torch.float32:
                    inputs[k] = v.half()
                    
        with torch.no_grad():
            outputs = wav2vec2_model(**inputs)
            logits = outputs.logits
            probs = torch.nn.functional.softmax(logits, dim=-1)
            spoof_prob = probs[0, 1].item() # Class 1 = Spoof
            threat_scores.append(spoof_prob)
            
    if not threat_scores:
        return 0.0
        
    # Top 3 highest threat scores
    threat_scores.sort(reverse=True)
    top_3 = threat_scores[:3]
    return sum(top_3) / len(top_3)
