# 🛡️ Patronus Forensics

<div align="center">
<img width="600" height="600" alt="PATRONUS LOGO" src="https://github.com/user-attachments/assets/13ed84fc-387b-44f3-9e95-21477bc40548" />
  <p><b>Enterprise-Grade Multimodal AI Deepfake & Synthetic Media Detection</b></p>
</div>

---

## 📖 The Problem It Solves
AI-generated synthetic voice clones, deepfake audio extortion, and video evidence tampering have outpaced traditional security defenses. Fraudulent media now bypasses biometric locks and deceives legal proceedings in seconds. 

**Patronus Forensics** is a high-precision, multi-layered forensic verification platform built to detect, analyze, and diagnose synthetic manipulators and deepfakes in real-time. By utilizing a zero-VRAM footprint local GPU/CPU architecture alongside Cloud LLMs, Patronus acts as the ultimate gatekeeper for digital truth.

---

## 🧠 What We Have Built: The Forensic Modules

Patronus Forensics is not a single script; it is a sprawling, multimodal forensic pipeline divided into four highly specialized modules. Each module targets a specific vector of synthetic media attacks.

### 🎥 Module 1: Video Forensics Pipeline
This module breaks down video files frame-by-frame to catch temporal and spatial anomalies.
* **YOLO Face-Context Hand-Off:** Uses YOLOv8-Face to dynamically track and isolate human faces across video keyframes.
* **Dual-Track Evaluation:** * **Track A (Faces):** Cropped faces are fed into a ResNet50 neural network tuned specifically for spatial deepfake artifacts (e.g., face-swaps, StyleGAN generation).
  * **Track B (Global Scene):** Full frames are processed by ConvNeXt to detect global lighting inconsistencies and AI-generated backgrounds.
* **Semantic Arbitration:** The top 3 most suspicious frames are sent to Google Gemini 1.5 Pro via the File API for a final semantic and contextual verification, ensuring zero false positives.

### 🖼️ Module 2: Image & Photometric Forensics
Designed to detect manipulated, photoshopped, and AI-generated static imagery.
* **Error Level Analysis (ELA) & 2D DCT:** Analyzes the compression artifact grid to find spliced pixels and frequency anomalies.
* **The Luminescence Engine (v6.0):** Our crown jewel for biometric lighting detection. 
  * **How it works:** It converts images to grayscale and runs a native-resolution `cv2.Laplacian` filter to extract high-frequency gradients.
  * **Signal Amplification:** To prevent faint deepfake edges from being destroyed, it uses **PyTorch Adaptive Max Pooling** (`adaptive_max_pool2d`) to compress the image while saving the peak synthetic artifacts, followed by **Min-Max Amplitude Amplification** to stretch the faint synthetic signals into glaring 0-255 white lines. 
  * MobileNetV2 then classifies these amplified edge maps with near-perfect accuracy.

### 📧 Module 3: Text & EML Phishing Analysis
A dedicated text-based pipeline designed to catch sophisticated social engineering and AI-written phishing attacks.
* **Header & Metadata Extraction:** Parses raw `.eml` files to track spoofed routing and broken SPF/DKIM signatures.
* **Intent Verification:** Analyzes the semantic structure of the message to flag urgency markers, financial coercion, and LLM-generated phrasing patterns.

### 🎙️ Module 4: Audio Forensics Pipeline
Built to dismantle synthetic voice clones and AI voice extortion attempts.
* **Spectral Flux & Discontinuity:** Generates high-resolution spectrograms to map acoustic discontinuity and unnatural pitch shifts invisible to the human ear.
* **Voice Activity Detection (VAD):** Uses Silero VAD to isolate human speech from background noise.
* **Transformer Verification:** Passes the isolated speech into a Wav2Vec2 neural network trained to differentiate the micro-tremors of a real human vocal cord from a neural vocoder.

### 📄 Module 5: Document Forensics
Engineered to expose forged contracts, tampered financial records, and manipulated identity documents.
* **Hidden Layer Analysis:** Deep-scans PDF and document file structures to reveal hidden layers, masked text, and undeclared revision histories that indicate post-export tampering.
* **Watermarking & Signature Verification:** Cryptographically audits digital signatures and invisible embedded watermarks to confirm the chain of custody and ensure the document's origin has not been spoofed.
* **OCR & Overlay Detection:** Cross-references the visually rendered document (via Optical Character Recognition) against the underlying embedded text layer. This immediately flags overlaid fraudulent modifications, such as altered bank account numbers, dates, or legal clauses.

---

## 🛠️ Technologies Used

Our stack was meticulously chosen to balance heavy machine learning mathematics with a real-time, responsive user experience.

### **Frontend Interface**
* **React.js:** Core UI framework.
* **Tailwind CSS:** For the dark-mode, cyber-forensics aesthetic.
* **Zustand:** Lightweight global state management.
* **WebSockets:** For real-time, bi-directional telemetry and live pipeline rendering.

### **Backend Infrastructure**
* **Python 3.10+:** Core backend language.
* **FastAPI & Uvicorn:** High-performance async API and WebSocket server.
* **SQLite:** Lightweight database for job and forensic result persistence.
* **Asyncio:** For non-blocking, multi-threaded ML pipeline execution without blocking the event loop.

### **Machine Learning & Computer Vision**
* **PyTorch:** Core deep learning framework (MobileNetV2, ResNet50, ConvNeXt).
* **OpenCV (`cv2`):** For native-resolution Laplacian edge detection and frame extraction.
* **YOLOv8-Face:** For lightweight, accurate facial bounding box extraction.
* **Silero VAD & Wav2Vec2:** For audio discontinuity and synthetic voice detection.
* **Google Gemini 1.5 Pro/Flash:** Cloud-based semantic verification, reasoning, and final arbitration.

---

## 👥 Meet the Team

We are a team of passionate developers and AI enthusiasts who built Patronus to fight back against the rise of malicious synthetic media. The architecture was collaboratively split between Frontend design, Backend systems, and raw Machine Learning mathematics.

* **Debadrita Baksi** — Frontend Developer  
  *(Architected the React UI, Tailwind dark-mode styling, and live WebSocket state management for real-time forensic streaming)*

* **Mehul Kumar Jaiswal** — Backend & ML Engineer  
  *(Developed the FastAPI architecture, async task routing, database management, and Cloud LLM integrations)*

* **Debjeet Mazumder** — Backend & ML Engineer  
  *(Engineered the core Computer Vision mathematics, Luminescence MobileNetV2 training, PyTorch tensor optimizations, and max-pooling amplification algorithms)*

---

<div align="center">
  <i>"Restoring trust in digital media. One pixel, one wavelength at a time."</i>
</div>
