import os
import cv2
import torch
import torch.nn as nn
import timm
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
from backend.config import settings

WEIGHTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'weights')

def get_convnext_model() -> torch.nn.Module:
    """
    Loads ConvNeXt V2 Base from timm, replaces classification head,
    and loads custom deepfake weights if available.
    Moves to CUDA, casts to FP16, sets to eval mode.
    """
    # 1. Load timm pretrained model
    model = timm.create_model("convnextv2_base", pretrained=True)
    
    # 2. Replace the classifier head for 2 outputs [Real, Fake]
    in_features = model.head.fc.in_features # type: ignore
    model.head.fc = nn.Linear(in_features, 2) # type: ignore
    
    # 3. Check for custom weights
    weights_path = os.path.join(WEIGHTS_DIR, 'convnext_ai_images_detector.pth')
    if os.path.exists(weights_path):
        try:
            # Load the raw checkpoint
            checkpoint = torch.load(weights_path, map_location='cpu')
            
            # Unwrap the training checkpoint to extract the actual weights
            if isinstance(checkpoint, dict) and 'model' in checkpoint:
                state_dict = checkpoint['model']
            else:
                state_dict = checkpoint
                
            # Load the extracted weights into the ConvNeXt backbone
            model.load_state_dict(state_dict, strict=False)
        except Exception as e:
            print(f"[WARNING] Failed to load custom weights for ConvNeXt V2: {e}")
    else:
        print("[WARNING] ConvNeXt V2 weights not found. Using untrained placeholder.")
        
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = model.to(device)
    
    if settings.USE_FP16 and torch.cuda.is_available():
        model = model.half()
        
    model.eval()
    return model

def run_batched_inference(frames_tensor: torch.Tensor, model: torch.nn.Module) -> list[float]:
    """
    Accepts a batch tensor [B, 3, 224, 224] in FP16.
    Returns per-frame confidence scores (prob of fake).
    """
    with torch.no_grad():
        output = model(frames_tensor)
        probs = torch.softmax(output, dim=1)
        # Probability of class 1 (Fake)
        scores = probs[:, 1].cpu().tolist()
    return scores

def extract_gradcam(single_frame: torch.Tensor, model: torch.nn.Module) -> list[list[float]]:
    """
    Extracts 7x7 Grad-CAM heatmap for a single frame.
    Implements the FP16 -> float32 roundtrip to avoid NaNs.
    """
    # For ConvNeXt V2 in timm, the last stage is model.stages[-1]
    target_layers = [model.stages[-1]] # type: ignore
    
    # FP16 -> float32 roundtrip
    model_float = model.float()
    input_float = single_frame.unsqueeze(0).float()
    
    with GradCAM(model=model_float, target_layers=target_layers) as cam:
        targets = [ClassifierOutputTarget(1)]
        grayscale_cam = cam(input_tensor=input_float, targets=targets)
        heatmap = grayscale_cam[0, :]
        
    if settings.USE_FP16 and torch.cuda.is_available():
        model.half()
        
    heatmap_28x28 = cv2.resize(heatmap, (28, 28), interpolation=cv2.INTER_AREA)
    return heatmap_28x28.tolist()
