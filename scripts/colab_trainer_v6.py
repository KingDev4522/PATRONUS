# ==============================================================================
# PATRONUS FORENSICS: MULTIMODAL LUMINESCENCE TRAINER v6.0
# ARCHITECTURE: PyTorch Adaptive Max Pooling + Min-Max Amplitude Amplification
# ==============================================================================
import os
import cv2
import zipfile
import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader, random_split
from torchvision import transforms, models
from PIL import Image
from google.colab import files

# ---------------------------------------------------------
# 1. DIRECT UPLOAD UNIFIED DATASET
# ---------------------------------------------------------
print("[1/6] PLEASE UPLOAD YOUR UNIFIED DATASET ZIP FILE NOW...")
print("The zip must contain 'Real/' and 'Fake/' folders.")
uploaded = files.upload()

if not uploaded:
    raise ValueError("No file uploaded! Please run the cell again.")

zip_filename = list(uploaded.keys())[0]
print(f"\n[2/6] Extracting {zip_filename}...")

with zipfile.ZipFile(zip_filename, 'r') as zip_ref:
    zip_ref.extractall("master_data/")

# Locate extracted Real/Fake folders
real_dir, fake_dir = "", ""
for root, dirs, files_list in os.walk("master_data/"):
    if 'Real' in dirs and not real_dir: real_dir = os.path.join(root, 'Real')
    if 'Fake' in dirs and not fake_dir: fake_dir = os.path.join(root, 'Fake')

if not real_dir or not fake_dir:
    raise FileNotFoundError("Could not find 'Real' and/or 'Fake' subfolders inside the ZIP.")

print(f"Data successfully extracted! Real: {real_dir} | Fake: {fake_dir}")

# ---------------------------------------------------------
# 2. THE v6.0 RESOLUTION-AWARE DATASET CLASS
# ---------------------------------------------------------
class PhotometricFaceDataset(Dataset):
    def __init__(self, r_dir, f_dir, transform=None):
        self.image_paths = []
        self.labels = []
        self.transform = transform

        for label_val, d in [(0.0, r_dir), (1.0, f_dir)]:
            for fname in os.listdir(d):
                if fname.lower().endswith(('.png', '.jpg', '.jpeg')):
                    self.image_paths.append(os.path.join(d, fname))
                    self.labels.append(label_val)

    def __len__(self):
        return len(self.image_paths)

    def __getitem__(self, idx):
        path = self.image_paths[idx]
        label = self.labels[idx]

        img = cv2.imread(path)
        if img is None:
            img = np.zeros((256, 256, 3), dtype=np.uint8)

        # --- THE v6.0 SIGNAL PRESERVATION & AMPLIFICATION MATH ---
        
        # A. Convert to Grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

        # B. Apply Laplacian at NATIVE resolution (extracts float64 gradients)
        laplacian = cv2.Laplacian(gray, cv2.CV_64F)
        laplacian_abs = np.absolute(laplacian) # Do not cast to uint8 yet!

        # C. PyTorch Adaptive Max Pooling (Preserves Peak Gradients during downscale)
        lap_tensor = torch.from_numpy(laplacian_abs).float().unsqueeze(0).unsqueeze(0)
        pooled_tensor = F.adaptive_max_pool2d(lap_tensor, (224, 224))
        pooled_numpy = pooled_tensor.squeeze().numpy()

        # D. Min-Max Normalization (Amplifies faint surviving signals to 255)
        min_val = pooled_numpy.min()
        max_val = pooled_numpy.max()
        if max_val > min_val:
            normalized_lap = ((pooled_numpy - min_val) / (max_val - min_val)) * 255.0
        else:
            normalized_lap = pooled_numpy
            
        lap_224_uint8 = normalized_lap.astype(np.uint8)

        # E. Duplicate single channel to 3 channels for MobileNetV2
        laplacian_3ch = cv2.merge([lap_224_uint8, lap_224_uint8, lap_224_uint8])
        pil_img = Image.fromarray(laplacian_3ch)

        if self.transform:
            pil_img = self.transform(pil_img)

        return pil_img, torch.tensor(label, dtype=torch.float32)

# ---------------------------------------------------------
# 3. CONFIGURE TRANSFORMS & LOADERS
# ---------------------------------------------------------
print("\n[3/6] Compiling Unified Dataset...")
data_transforms = transforms.Compose([
    transforms.ToTensor(),
    transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
])

dataset = PhotometricFaceDataset(real_dir, fake_dir, transform=data_transforms)
print(f"Total Images loaded: {len(dataset)}")

train_size = int(0.85 * len(dataset))
val_size = len(dataset) - train_size
train_set, val_set = random_split(dataset, [train_size, val_size])

train_loader = DataLoader(train_set, batch_size=32, shuffle=True, num_workers=2)
val_loader = DataLoader(val_set, batch_size=32, shuffle=False, num_workers=2)

# ---------------------------------------------------------
# 4. INITIALIZE MOBILENETV2
# ---------------------------------------------------------
print("\n[4/6] Initializing Neural Network...")
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

model = models.mobilenet_v2(weights=models.MobileNet_V2_Weights.DEFAULT)
model.classifier[1] = nn.Linear(model.last_channel, 1)
model = model.to(device)

criterion = nn.BCEWithLogitsLoss()
optimizer = optim.Adam(model.parameters(), lr=1e-4)

# ---------------------------------------------------------
# 5. EXECUTE 12-EPOCH TRAINING LOOP
# ---------------------------------------------------------
print("\n[5/6] Commencing 12-Epoch Deep Training Protocol...")
model.train()
epochs = 12

for epoch in range(epochs):
    running_loss = 0.0
    for imgs, lbls in train_loader:
        imgs, lbls = imgs.to(device), lbls.to(device).unsqueeze(1)

        optimizer.zero_grad()
        outputs = model(imgs)
        loss = criterion(outputs, lbls)
        loss.backward()
        optimizer.step()

        running_loss += loss.item() * imgs.size(0)

    epoch_loss = running_loss / train_size
    print(f"      Epoch {epoch+1}/{epochs} Complete ── Loss: {epoch_loss:.4f}")

# ---------------------------------------------------------
# 6. EXPORT ARTIFACT
# ---------------------------------------------------------
print("\n[6/6] Exporting Artifact...")
output_filename = "luminescence_mobilenet.pth"
torch.save(model.state_dict(), output_filename)
print(f"\n[SUCCESS] Model successfully trained and saved as '{output_filename}'!")

files.download(output_filename)
