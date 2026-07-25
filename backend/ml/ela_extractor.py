import io
import numpy as np
from PIL import Image, ImageChops

def extract_ela_grid(image_path: str, quality: int = 75) -> dict:
    original = Image.open(image_path).convert('RGB')
    
    # Save a temporary copy in memory at given quality
    temp_io = io.BytesIO()
    original.save(temp_io, 'JPEG', quality=quality)
    temp_io.seek(0)
    
    compressed = Image.open(temp_io).convert('RGB')
    
    # Compute absolute difference
    diff = ImageChops.difference(original, compressed)
    
    # Convert to grayscale
    diff_gray = diff.convert('L')
    
    # Convert to numpy array and normalize 0.0 to 1.0
    diff_arr = np.array(diff_gray, dtype=np.float32) / 255.0
    
    # Map to 28x28 grid
    h, w = diff_arr.shape
    grid_h = max(1, h // 28)
    grid_w = max(1, w // 28)
    
    ela_grid = np.zeros((28, 28), dtype=float)
    max_anomaly = 0.0
    
    for row in range(28):
        for col in range(28):
            # Calculate bounds
            r_start = row * grid_h
            r_end = h if row == 27 else (row + 1) * grid_h
            c_start = col * grid_w
            c_end = w if col == 27 else (col + 1) * grid_w
            
            cell = diff_arr[r_start:r_end, c_start:c_end]
            if cell.size > 0:
                val = float(np.mean(cell))
            else:
                val = 0.0
                
            ela_grid[row, col] = val
            if val > max_anomaly:
                max_anomaly = val
                
    # Absolute Threshold Clamping
    # We divide by a fixed baseline (0.15) so authentic noise stays near 0.0 (Green).
    # We clip at 1.0 to ensure extreme anomalies don't overflow the frontend HSL color math.
    ABSOLUTE_BASELINE = 0.15
    grid_array = np.array(ela_grid)
    grid_array = np.clip(grid_array / ABSOLUTE_BASELINE, 0.0, 1.0)
    
    normalized_grid = grid_array.tolist()
    
    return {
        "ela_grid": normalized_grid,
        "ela_score": float(max_anomaly)
    }
