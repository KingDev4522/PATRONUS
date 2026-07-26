import os
import cv2
import base64
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from torchvision import transforms, models
from PIL import Image

# 1. HARDWARE BINDING (Zero VRAM Constraint)
DEVICE = torch.device("cpu")
WEIGHTS_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "weights", "luminescence_mobilenet.pth")

# 2. MODEL DEFINITION
class LuminescenceModel(nn.Module):
    def __init__(self):
        super().__init__()
        self.model = models.mobilenet_v2(weights=None)
        self.model.classifier[1] = nn.Linear(self.model.last_channel, 1)
        
    def forward(self, x):
        return self.model(x)

_MODEL_INSTANCE = None

def _get_model():
    global _MODEL_INSTANCE
    if _MODEL_INSTANCE is None:
        if not os.path.exists(WEIGHTS_PATH):
            raise FileNotFoundError(f"Missing weights: {WEIGHTS_PATH}")
        _MODEL_INSTANCE = LuminescenceModel()
        # FIX: Load state dict directly into the inner MobileNetV2 model to resolve namespace mismatch
        _MODEL_INSTANCE.model.load_state_dict(torch.load(WEIGHTS_PATH, map_location=DEVICE, weights_only=True))
        _MODEL_INSTANCE.to(DEVICE)
        _MODEL_INSTANCE.eval()
    return _MODEL_INSTANCE

# 3. SINGLE IMAGE PIPELINE
def analyze_photometrics(input_data, face_bbox=None) -> dict:
    """
    Executes OpenCV Math -> 224x224 Resize -> Laplacian -> MobileNetV2 CPU
    Accepts an optional YOLO face bounding box to crop the region of interest.
    """
    try:
        if isinstance(input_data, str):
            if not os.path.exists(input_data):
                return {"status": "disabled", "anomaly_score_pct": -1.0}
            image_np = cv2.imread(input_data)
        else:
            image_np = input_data

        if image_np is None or image_np.size == 0:
            return {"status": "disabled", "anomaly_score_pct": -1.0}

        # Step 1: The YOLO Context Hand-Off (Crop using provided coordinates)
        if face_bbox is not None:
            x, y, w, h = face_bbox
            img_h, img_w = image_np.shape[:2]
            
            # Ensure coordinates stay within image boundaries
            x1, y1 = max(0, x), max(0, y)
            x2, y2 = min(img_w, x + w), min(img_h, y + h)
            
            face_crop = image_np[y1:y2, x1:x2]
            
            # Failsafe: If math results in an empty matrix, use full image
            if face_crop.size == 0:
                face_crop = image_np
        else:
            face_crop = image_np

        # Step 2: Grayscale Conversion
        gray_crop = cv2.cvtColor(face_crop, cv2.COLOR_BGR2GRAY)

        # Step 3: NATIVE Laplacian Edge Detection (Signal Preservation)
        laplacian = cv2.Laplacian(gray_crop, cv2.CV_64F)
        laplacian_abs = np.absolute(laplacian) # Do not cast to uint8 yet!
        
        # Step 4: PyTorch Adaptive Max Pooling (Preserves Peak Gradients)
        lap_tensor = torch.from_numpy(laplacian_abs).float().unsqueeze(0).unsqueeze(0)
        pooled_tensor = F.adaptive_max_pool2d(lap_tensor, (224, 224))
        pooled_numpy = pooled_tensor.squeeze().numpy()

        # Step 5: Min-Max Amplitude Amplification (Spikes neural activations)
        min_val = pooled_numpy.min()
        max_val = pooled_numpy.max()
        if max_val > min_val:
            normalized_lap = ((pooled_numpy - min_val) / (max_val - min_val)) * 255.0
        else:
            normalized_lap = pooled_numpy
            
        lap_224_uint8 = normalized_lap.astype(np.uint8)

        # Step 6: Encode Laplacian map to Base64 PNG for UI
        _, buffer = cv2.imencode('.png', lap_224_uint8)
        laplacian_b64 = "data:image/png;base64," + base64.b64encode(buffer.tobytes()).decode('utf-8')

        # Step 7: 3-Channel Tensor Conversion for MobileNetV2
        laplacian_3ch = cv2.merge([lap_224_uint8, lap_224_uint8, lap_224_uint8])
        pil_img = Image.fromarray(laplacian_3ch)

        transform = transforms.Compose([
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
        ])

        tensor_img = transform(pil_img).unsqueeze(0).to(DEVICE)

        # Step 6: CPU Inference
        model = _get_model()
        with torch.no_grad():
            logit = model(tensor_img)
            score_float = torch.sigmoid(logit).item()

        return {
            "status": "success",
            "anomaly_score_pct": round(score_float * 100.0, 2),
            "laplacian_map_base64": laplacian_b64
        }
    except Exception:
        # Silent failsafe for engine internals
        return {"status": "disabled", "anomaly_score_pct": -1.0}

# 4. VIDEO KEYFRAME LOOP
def analyze_video_photometrics(frames_list, meta_list) -> dict:
    """
    Iterates through video frames (1 in 30), accepts YOLO bounding boxes from meta_list.
    """
    try:
        if not frames_list or not meta_list:
            return {"status": "disabled", "anomaly_score_pct": -1.0}
            
        total_anomaly_score = 0.0
        frames_analyzed = 0
        highest_anomaly = -1.0
        best_payload = {"status": "disabled", "anomaly_score_pct": -1.0}
        
        # Sample 1 frame every 30 frames
        for idx in range(0, len(frames_list), 30):
            frame = frames_list[idx]
            meta = meta_list[idx]
            
            # Extract YOLO BBox if a face was detected in this specific frame
            bbox = None
            if meta.get("face_detected"):
                bbox = [int(meta["bbox_x"]), int(meta["bbox_y"]), int(meta["bbox_w"]), int(meta["bbox_h"])]
                
            res = analyze_photometrics(frame, face_bbox=bbox)
            
            if res["status"] == "success":
                total_anomaly_score += res["anomaly_score_pct"]
                frames_analyzed += 1
                
                # Keep the laplacian map of the highest anomaly for the UI preview
                if res["anomaly_score_pct"] > highest_anomaly:
                    highest_anomaly = res["anomaly_score_pct"]
                    best_payload = res
                    best_payload["timestamp"] = "Total Sequence Average"
                    
        if frames_analyzed > 0:
            average_score = total_anomaly_score / frames_analyzed
            best_payload["anomaly_score_pct"] = round(average_score, 2)
            return best_payload
        else:
            return {"status": "disabled", "anomaly_score_pct": -1.0}
    except Exception:
        # Silent failsafe for engine internals
        return {"status": "disabled", "anomaly_score_pct": -1.0}
