import os
import math
import numpy as np
import cv2
import torch
from torchvision import transforms
from ultralytics import YOLO
from backend.config import settings

WEIGHTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'weights')
os.makedirs(WEIGHTS_DIR, exist_ok=True)

def load_yolo_face_model() -> YOLO:
    """
    Loads YOLOv8n-face model.
    """
    model_path = os.path.join(WEIGHTS_DIR, 'yolov8n-face.pt')
    
    # STRICT AIR-GAP GUARD: Prevent Ultralytics from auto-downloading over the internet
    if not os.path.exists(model_path):
        raise FileNotFoundError(
            f"CRITICAL FAULT: YOLO weight file not found at {model_path}. "
            "Auto-download is strictly disabled for security. Please place the file manually."
        )
        
    model = YOLO(model_path)
    # ultralytics handles moving to device automatically based on torch.cuda.is_available()
    return model

def detect_faces_batch(frames: list[np.ndarray], model: YOLO) -> list[dict]:
    """
    Runs YOLO on a list of frames. Implements centroid tracking to consistently
    follow the primary face across frames.
    Returns normalized (0-1) bounding boxes.
    """
    results = model(frames, verbose=False)
    
    detections = []
    primary_center = None
    
    for i, result in enumerate(results):
        boxes = getattr(result, 'boxes', []) # type: ignore
        
        # Get frame dimensions for normalization
        h_frame, w_frame = frames[i].shape[:2]
        
        if len(boxes) == 0:
            # Fallback: Center crop
            detections.append({
                "bbox_x": 0.2, "bbox_y": 0.2, 
                "bbox_w": 0.6, "bbox_h": 0.6,
                "face_detected": False
            })
            continue
            
        best_box = None
        
        if primary_center is None:
            # Frame 0: largest face
            max_area = 0
            for box in boxes:
                xywh = box.xywh[0].cpu().numpy()
                area = xywh[2] * xywh[3]
                if area > max_area:
                    max_area = area
                    best_box = xywh
        else:
            assert primary_center is not None
            # Frame 1+: centroid tracking
            min_dist = float('inf')
            max_area = 0
            largest_box = None
            
            for box in boxes:
                xywh = box.xywh[0].cpu().numpy()
                cx, cy = xywh[0], xywh[1]
                area = xywh[2] * xywh[3]
                
                dist = math.hypot(cx - primary_center[0], cy - primary_center[1])
                
                if dist < 200 and dist < min_dist:
                    min_dist = dist
                    best_box = xywh
                    
                if area > max_area:
                    max_area = area
                    largest_box = xywh
            
            # If no box within tolerance, fallback to largest
            if best_box is None:
                best_box = largest_box
        
        # Update primary center for next frame
        assert best_box is not None
        primary_center = (best_box[0], best_box[1])
        
        # YOLO returns xywh where x,y is center. Convert to top-left.
        w = best_box[2]
        h = best_box[3]
        x = best_box[0] - w/2
        y = best_box[1] - h/2
        
        # Expand to square + 20% margin
        margin = settings.VIDEO_FACE_MARGIN
        size = max(w, h)
        size_with_margin = size * (1.0 + margin)
        
        # Calculate new top-left to keep center the same
        new_x = best_box[0] - size_with_margin/2
        new_y = best_box[1] - size_with_margin/2
        
        # Clip to frame bounds
        new_x = max(0, min(new_x, w_frame - 1))
        new_y = max(0, min(new_y, h_frame - 1))
        new_w = min(size_with_margin, w_frame - new_x)
        new_h = min(size_with_margin, h_frame - new_y)
        
        # Normalize
        detections.append({
            "bbox_x": float(new_x / w_frame),
            "bbox_y": float(new_y / h_frame),
            "bbox_w": float(new_w / w_frame),
            "bbox_h": float(new_h / h_frame),
            "face_detected": True
        })
        
    return detections

def crop_and_resize_faces(frames: list[np.ndarray], detections: list[dict]) -> torch.Tensor:
    """
    Crops the detected faces from the frames, resizes to 224x224, 
    applies ImageNet normalization, and stacks into a batched Tensor.
    """
    preprocess = transforms.Compose([
        transforms.ToPILImage(),
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    
    processed_tensors = []
    
    for i, frame in enumerate(frames):
        h, w = frame.shape[:2]
        d = detections[i]
        
        # Denormalize coordinates
        x1 = int(d["bbox_x"] * w)
        y1 = int(d["bbox_y"] * h)
        x2 = int(x1 + d["bbox_w"] * w)
        y2 = int(y1 + d["bbox_h"] * h)
        
        # Crop
        crop = frame[y1:y2, x1:x2]
        
        # If crop is somehow empty, use whole frame
        if crop.size == 0:
            crop = frame
            
        # Convert BGR to RGB (OpenCV uses BGR)
        crop_rgb = cv2.cvtColor(crop, cv2.COLOR_BGR2RGB)
        
        tensor = preprocess(crop_rgb)
        processed_tensors.append(tensor)
        
    # Stack into [N, 3, 224, 224]
    batch_tensor = torch.stack(processed_tensors)
    
    if torch.cuda.is_available():
        batch_tensor = batch_tensor.cuda()
        if settings.USE_FP16:
            batch_tensor = batch_tensor.half()
            
    return batch_tensor

def resize_full_frames(frames: list[np.ndarray]) -> torch.Tensor:
    """
    Resizes full uncropped frames to 224x224 with ImageNet normalization.
    Returns [N, 3, 224, 224] tensor for ConvNeXt global scene analysis.
    """
    preprocess = transforms.Compose([
        transforms.ToPILImage(),
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    
    tensors = []
    
    for frame in frames:
        # Convert BGR to RGB (OpenCV uses BGR)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        tensor = preprocess(frame_rgb)
        tensors.append(tensor)
        
    # Stack into [N, 3, 224, 224]
    batch = torch.stack(tensors)
    
    if torch.cuda.is_available():
        batch = batch.cuda()
        if settings.USE_FP16:
            batch = batch.half()
            
    return batch
