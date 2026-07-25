import torch
import torchvision.models as models
import torchvision.transforms as transforms
from PIL import Image
import numpy as np
import os
import cv2
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget
from backend.config import settings

WEIGHTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'weights')

def get_resnet_model(weights_path=None):
    model = models.resnet50(weights=None)
    num_ftrs = model.fc.in_features
    # Default to 2 classes
    model.fc = torch.nn.Linear(num_ftrs, 2)
    
    if weights_path and os.path.exists(weights_path):
        checkpoint = torch.load(weights_path, map_location='cuda' if torch.cuda.is_available() else 'cpu', weights_only=False)
        
        # Extract raw weights from wrapper if it's a full training checkpoint
        if isinstance(checkpoint, dict) and "model_state_dict" in checkpoint:
            raw_state_dict = checkpoint["model_state_dict"]
        elif isinstance(checkpoint, dict) and "state_dict" in checkpoint:
            raw_state_dict = checkpoint["state_dict"]
        else:
            raw_state_dict = checkpoint

        # Phase 1: Prefix Stripping
        state_dict = {}
        for k, v in raw_state_dict.items():
            new_key = k
            if k.startswith('resnet.'):
                new_key = k[7:]
            state_dict[new_key] = v

        # Phase 1: Architectural Reconstruction
        fc_keys = [k for k in state_dict.keys() if k.startswith('fc.')]
        if fc_keys:
            import torch.nn as nn
            # Find the max index in the sequential block
            max_idx = max([int(k.split('.')[1]) for k in fc_keys if len(k.split('.')) > 1 and k.split('.')[1].isdigit()])
            modules = []
            
            for i in range(max_idx + 1):
                prefix = f"fc.{i}."
                if f"{prefix}weight" in state_dict:
                    if f"{prefix}running_mean" in state_dict:
                        # It's a BatchNorm1d layer
                        num_features = state_dict[f"{prefix}weight"].shape[0]
                        modules.append(nn.BatchNorm1d(num_features))
                    else:
                        # It's a Linear layer
                        out_f = state_dict[f"{prefix}weight"].shape[0]
                        in_f = state_dict[f"{prefix}weight"].shape[1]
                        modules.append(nn.Linear(in_f, out_f))
                else:
                    # Parameterless layer (e.g. ReLU, Dropout). Using ReLU as safe structural filler.
                    modules.append(nn.ReLU())
                    
            model.fc = nn.Sequential(*modules)
        else:
            # Threat A Fallback: Handle 1-class vs 2-class output mismatches dynamically
            if 'fc.weight' in state_dict and state_dict['fc.weight'].shape[0] == 1:
                model.fc = torch.nn.Linear(num_ftrs, 1)
                
        model.load_state_dict(state_dict, strict=False)
    
    if torch.cuda.is_available():
        model = model.cuda()
        if settings.USE_FP16:
            model = model.half()
            
    model.eval()
    return model

def run_resnet50_inference(image_path: str, model):
    img = Image.open(image_path).convert('RGB')
    
    # 1. Resize shortest edge to 224, preserving aspect ratio
    w, h = img.size
    min_edge = min(w, h)
    scale = 224.0 / min_edge
    new_w, new_h = int(w * scale), int(h * scale)
    img = img.resize((new_w, new_h), Image.Resampling.BILINEAR)
    
    preprocess = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    full_tensor = preprocess(img)
    
    # 2. Extract overlapping 224x224 tiles to cover the entire image
    tiles = []
    stride = 112 # 50% overlap for dense coverage
    c, h_t, w_t = full_tensor.shape
    
    for y in range(0, max(1, h_t - 224 + 1), stride):
        for x in range(0, max(1, w_t - 224 + 1), stride):
            # Ensure we don't go out of bounds on the last tile
            y_start = min(y, h_t - 224) if h_t >= 224 else 0
            x_start = min(x, w_t - 224) if w_t >= 224 else 0
            tile = full_tensor[:, y_start:y_start+224, x_start:x_start+224]
            tiles.append(tile)
            
    # 3. Batch the tiles for parallel GPU execution
    batch_tensor = torch.stack(tiles)
    
    if torch.cuda.is_available():
        batch_tensor = batch_tensor.cuda()
        if settings.USE_FP16:
            batch_tensor = batch_tensor.half()
            
    # 4. Inference and Global Average Pooling with Temperature Scaling
    with torch.no_grad():
        raw_output = model(batch_tensor)
        
        # [PHASE 6] Apply Temperature Scaling to soften logit overconfidence
        # A temperature > 1.0 flattens the S-curve, preventing 100% spikes on minor smartphone AI noise
        temperature = 2.5
        scaled_output = raw_output / temperature
        
        if scaled_output.shape[1] == 1:
            scores = torch.sigmoid(scaled_output).squeeze()
        else:
            probs = torch.nn.functional.softmax(scaled_output, dim=1)
            scores = probs[:, 1]
            
        # If there's only 1 tile, scores is a scalar. Ensure it's a 1D tensor for mean()
        if scores.dim() == 0:
            scores = scores.unsqueeze(0)
            
        # Switch from Max Pooling to Mean Pooling (Global Average) to prevent single-tile hallucination spikes
        final_score = torch.mean(scores).item()
        
    return {"score": final_score}

def extract_resnet_gradcam(image_path: str, model: torch.nn.Module) -> list[list[float]]:
    """Extracts a 7x7 spatial heatmap from ResNet50 layer4 using GradCAM."""
    # 1. Load and Preprocess Image (matching inference pipeline)
    img = Image.open(image_path).convert('RGB')
    preprocess = transforms.Compose([
        transforms.Resize(224),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225]),
    ])
    input_tensor = preprocess(img).unsqueeze(0)

    # 2. Setup Device and Precision
    device = next(model.parameters()).device
    model_float = model.float()  # GradCAM requires gradients/float32
    input_float = input_tensor.float().to(device)

    # 3. Target the final convolutional layer
    target_layers = [model_float.layer4]

    # 4. Generate Heatmap
    with GradCAM(model=model_float, target_layers=target_layers) as cam:
        targets = [ClassifierOutputTarget(0)] # Target positive Deepfake class
        grayscale_cam = cam(input_tensor=input_float, targets=targets)
        heatmap = grayscale_cam[0, :]

    # 5. Restore FP16 State for Safety
    if torch.cuda.is_available():
        model.half()

    # 6. Downsample the output back to a native 7x7 JSON grid
    heatmap_7x7 = cv2.resize(heatmap, (7, 7), interpolation=cv2.INTER_AREA)
    
    # 7. Self-Normalize to ensure maximum visual contrast (Scale peak to 1.0)
    max_val = heatmap_7x7.max()
    if max_val > 0:
        heatmap_7x7 = heatmap_7x7 / max_val
        
    return heatmap_7x7.tolist()
