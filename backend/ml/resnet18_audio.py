import os
import torch
import torchvision
from backend.config import settings

WEIGHTS_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'weights')

def get_resnet18_audio_model() -> torch.nn.Module:
    """
    Loads ResNet-18 from backend/weights/resnet18_audio_deepfake.pth.
    Modifies the final FC layer: nn.Linear(512, 2) for [Real, Synthetic].
    Loads in FP16, .eval(), .to(device).
    """
    model = torchvision.models.resnet18(weights=None)
    # Modify fc for 2 classes
    num_ftrs = model.fc.in_features
    model.fc = torch.nn.Linear(num_ftrs, 2)
    
    # Modify conv1 to accept 1-channel spectrograms instead of 3-channel RGB images
    model.conv1 = torch.nn.Conv2d(1, 64, kernel_size=(7, 7), stride=(2, 2), padding=(3, 3), bias=False)
    
    weights_path = os.path.join(WEIGHTS_DIR, 'resnet18_audio_deepfake.pth')
    if os.path.exists(weights_path):
        try:
            # We use strict=False because the downloaded placeholder might be for 1000 classes
            # and we modified it to 2.
            state_dict = torch.load(weights_path, map_location='cpu')
            model.load_state_dict(state_dict, strict=False)
        except Exception as e:
            print(f"[WARNING] Failed to load custom weights for ResNet-18: {e}")
    else:
        print("[WARNING] ResNet-18 weights not found. Using untrained placeholder.")
        
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = model.to(device)
    
    if settings.USE_FP16 and torch.cuda.is_available():
        model = model.half()
        
    model.eval()
    return model
