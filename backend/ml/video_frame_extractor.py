import os
import subprocess
import glob

def extract_audio_track(video_path: str, output_wav_path: str) -> bool:
    """
    Checks for audio stream using ffprobe.
    If present, extracts as 16kHz mono PCM wav.
    """
    # 1. Check for audio stream
    probe_cmd = [
        "ffprobe", "-v", "error", "-select_streams", "a",
        "-show_entries", "stream=codec_type", "-of",
        "default=nw=1:nk=1", video_path
    ]
    result = subprocess.run(probe_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    
    if "audio" not in result.stdout.lower():
        return False
        
    # 2. Extract audio
    extract_cmd = [
        "ffmpeg", "-i", video_path, "-vn", "-acodec", "pcm_s16le",
        "-ar", "16000", "-ac", "1", output_wav_path, "-y"
    ]
    # We suppress output to prevent spamming the console
    subprocess.run(extract_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True

def extract_frames(video_path: str, output_dir: str, fps: int) -> list[dict]:
    """
    Extracts frames using FFmpeg with -vsync cfr to ensure timestamp accuracy.
    Returns list of dicts with frame metadata.
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # We use -fps_mode cfr (or -vsync cfr for older ffmpeg) 
    extract_cmd = [
        "ffmpeg", "-i", video_path, 
        "-vsync", "cfr", 
        "-r", str(fps),
        "-vf", "scale=-1:720",  # STRICT RESOLUTION CLAMP to protect VRAM
        "-q:v", "2", 
        os.path.join(output_dir, "frame_%05d.jpg"), 
        "-y"
    ]
    subprocess.run(extract_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
    # Parse extracted frames
    frames = []
    # glob sorts them automatically since %05d pads with zeros
    frame_files = sorted(glob.glob(os.path.join(output_dir, "frame_*.jpg")))
    
    for i, path in enumerate(frame_files):
        # Calculate expected timestamp based on CFR
        timestamp_ms = i * (1000.0 / fps)
        frames.append({
            "frame_index": i,
            "timestamp_ms": timestamp_ms,
            "path": path
        })
        
    return frames

def get_video_duration_ms(video_path: str) -> float:
    """
    Uses ffprobe to get exact video duration in ms.
    """
    probe_cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=nw=1:nk=1", video_path
    ]
    result = subprocess.run(probe_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        duration_sec = float(result.stdout.strip())
        return duration_sec * 1000.0
    except ValueError:
        return 0.0
