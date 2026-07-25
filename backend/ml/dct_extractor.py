import cv2
import numpy as np

def extract_dct_frequency_grid(image_path: str) -> dict:
    """
    Slices an image into a 5x5 spatial grid, applies a 2D Discrete Cosine Transform (DCT)
    to each local block, and analyzes the variance of AC coefficients to detect spliced
    or digitally pasted patches (which typically exhibit mismatched compression histories).
    """
    try:
        # 1. Load image in grayscale
        img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if img is None:
            raise ValueError(f"Could not load image: {image_path}")

        # 2. Determine Grid Dimensions (Safely slice height and width regardless of channel count)
        h, w = img.shape[:2]
        grid_h, grid_w = h // 5, w // 5
        
        # Fallback for extremely small assets to prevent math collapse
        if grid_h < 8 or grid_w < 8:
            img = cv2.resize(img, (250, 250))
            h, w = img.shape[:2]
            grid_h, grid_w = h // 5, w // 5

        variances = []
        grid_data = []

        # 3. Spatially Slice FIRST, then apply 2D-DCT
        for i in range(5):
            for j in range(5):
                # Extract the local spatial block
                y_start, y_end = i * grid_h, (i + 1) * grid_h
                x_start, x_end = j * grid_w, (j + 1) * grid_w
                block = img[y_start:y_end, x_start:x_end]

                # Apply 2D-DCT (requires float32 matrix)
                # HOTFIX: Use .astype() to satisfy static type checkers while maintaining NumPy runtime vectorization
                block_float = block.astype(np.float32)
                dct_block = cv2.dct(block_float)

                # Extract AC coefficients (Skip the massive DC component at [0,0])
                ac_coeffs = dct_block.flatten()[1:]
                
                # Calculate the variance of the high-frequency AC data
                block_var = np.var(ac_coeffs)
                variances.append(block_var)
                
                grid_data.append({
                    "row": i,
                    "col": j,
                    "ac_variance": float(block_var)
                })

        # 4. Statistical Outlier Detection (Z-Score)
        mean_var = np.mean(variances)
        std_var = np.std(variances)

        # Prevent division by zero in flat images
        if std_var == 0:
            std_var = 1e-6

        max_anomaly_score = 0.0

        # Calculate localized threat scores based on deviation from the mean
        for cell in grid_data:
            z_score = abs(cell["ac_variance"] - mean_var) / std_var
            # Normalize z-score (assuming > 3 std deviations is a near-guaranteed anomaly)
            cell["anomaly_score"] = min(1.0, float(z_score / 3.0))
            
            if cell["anomaly_score"] > max_anomaly_score:
                max_anomaly_score = cell["anomaly_score"]

        return {
            "overall_score": max_anomaly_score,  
            "grid": grid_data
        }

    except Exception as e:
        print(f"[DCT Engine Error] {str(e)}")
        return {"overall_score": 0.0, "grid": []}

def extract_dct_score(image_path: str) -> float:
    """
    Legacy Global DCT Score Extraction utilized by Module 2 dependencies.
    """
    # Load image in grayscale and resize to standard block-friendly dimensions
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return 0.0
    
    img = cv2.resize(img, (512, 512))
    # Explicitly force 32-bit float AFTER division to prevent cv2.dct type errors
    img_float = (img / 255.0).astype(np.float32)
    
    # Compute 2D Discrete Cosine Transform
    dct_matrix = cv2.dct(img_float)
    
    # Extract high-frequency coefficients (bottom right quadrant)
    # Natural images have low high-frequency noise. Morphing/splicing artificially spikes this.
    high_freq = np.abs(dct_matrix[256:, 256:])
    
    # Calculate anomaly magnitude via High-Frequency to DC Energy Ratio
    dc_energy = np.abs(dct_matrix[0, 0])
    if dc_energy == 0:
        dc_energy = 1e-6  # Prevent division by zero
    
    # Use Standard Deviation (std) instead of mean to detect erratic high-frequency manipulation spikes
    hf_energy = np.std(high_freq)
    ratio = hf_energy / dc_energy
    
    # Scale and clip the ratio smoothly between 0.0 and 1.0
    anomaly_score = float(ratio * 100)
    return min(max(anomaly_score, 0.0), 1.0)