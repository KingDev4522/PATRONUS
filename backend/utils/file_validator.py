import filetype
import os

MAX_SIZES = {
    1: 100 * 1024 * 1024,  # Video: 100MB
    2: 20 * 1024 * 1024,   # Image: 20MB
    3: 5 * 1024 * 1024,    # Text: 5MB
    4: 50 * 1024 * 1024,   # Audio: 50MB
    5: 10 * 1024 * 1024,   # Doc: 10MB
}

ALLOWED_TYPES = {
    1: ['video/mp4', 'video/quicktime', 'video/x-msvideo', 'video/x-matroska', 'video/webm', 'audio/mp4', 'audio/ogg'],
    2: ['image/jpeg', 'image/png', 'image/webp', 'image/bmp', 'image/tiff', 'application/pdf'],
    3: ['text/plain', 'message/rfc822'], # .txt, .eml
    4: ['audio/mpeg', 'audio/wav', 'audio/x-wav', 'audio/ogg', 'audio/flac', 'audio/mp4', 'audio/x-m4a', 'audio/opus', 'audio/webm'],
    5: ['application/pdf', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document']
}

def validate_file(file_path: str, module_type: int) -> bool:
    if not os.path.exists(file_path):
        return False
    
    file_size = os.path.getsize(file_path)
    if file_size > MAX_SIZES.get(module_type, 0):
        raise ValueError(f"File size exceeds the limit for module {module_type}")

    # Text files might not be recognized by filetype library correctly if they are plain text, so handle them specially
    if module_type == 3:
        if file_path.endswith('.txt') or file_path.endswith('.eml'):
            return True
        raise ValueError("Invalid file type for Module 3. Expected .txt or .eml")

    # PDF/DOCX: filetype may not detect DOCX correctly, so handle by extension
    if module_type == 5:
        lower_path = file_path.lower()
        if lower_path.endswith('.pdf') or lower_path.endswith('.docx'):
            return True
        raise ValueError("Invalid file type for Module 5. Expected .pdf or .docx")

    kind = filetype.guess(file_path)
    if kind is None:
        raise ValueError("Cannot determine file type.")
    
    if kind.mime not in ALLOWED_TYPES.get(module_type, []):
        raise ValueError(f"Invalid file type {kind.mime} for module {module_type}")
    
    return True
