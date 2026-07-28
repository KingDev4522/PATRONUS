# 🛡️ Patronus Forensics

<div align="center">
<img width="600" height="600" alt="PATRONUS LOGO" src="https://github.com/user-attachments/assets/13ed84fc-387b-44f3-9e95-21477bc40548" />
  <p><b>Enterprise-Grade Multimodal AI Deepfake & Synthetic Media Detection</b></p>
</div>

<div align="center">
  <img src="https://img.shields.io/badge/Status-Active_Deployment-brightgreen?style=for-the-badge" alt="Status: Active Deployment" />
  <img src="https://img.shields.io/badge/Code-Closed_Source-blue?style=for-the-badge" alt="Project: Closed Source" />
  <img src="https://img.shields.io/badge/Architecture-Edge_%2B_Cloud-purple?style=for-the-badge" alt="Architecture: Local Edge + Cloud LLM" />
  <img src="https://img.shields.io/badge/Engine-Luminescence_v6.0-FF4500?style=for-the-badge" alt="Engine: Luminescence v6.0" />
</div>

> ## 🏛️ Intellectual Property & Security Notice:
> The source code, custom neural network weights, PyTorch tensor amplification algorithms (specifically the **Luminescence v6.0** mathematical models), and API routing logic for this project are currently strictly **closed-source**. This is a deliberate security measure to prevent adversarial exploitation, model evasion, or reverse-engineering by synthetic media generators. This repository serves strictly as a high-level architectural and technical showcase.

---

## 🚀 Live Prototypes (Beta)

🌐 **Live Forensic Investigator Dashboard:** [Experience the Web App here](#) *(Insert your Vercel/Render link here)* 🎬 **Demo Video Walkthrough:** [Watch the Pipeline in Action](#) *(Insert YouTube/Drive link here)* ### 💡 Quick Test Drive
Use our pre-loaded enterprise credentials to bypass registration and test the forensic ML pipelines instantly:
* **Investigator Username:** `demo_auditor`
* **Enterprise Admin Username:** `demo_admin`
* **Password:** `patronus_secure123`

**⏳ Tech Note regarding Inference Latency:** Our FastAPI backend and Machine Learning inference engines are currently hosted on a serverless cloud tier. If you are uploading a file for the first time or the server has been idle, please allow up to **50-60 seconds** for the AI server to wake from sleep mode, load the heavy PyTorch tensor weights into RAM, and establish the WebSocket handshake. Subsequent analyses will stream in real-time.

> **⚠️ Legal & Usage Disclaimer:** The Patronus Forensics ecosystem is a prototype currently in active Beta development. The live web dashboard, generated anomaly heatmaps, and associated AI probability scores are provided strictly for demonstration, hackathon, and portfolio purposes. They are not legally certified and must not be relied upon as sole deterministic evidence in official court proceedings, financial audits, or enterprise security environments without human forensic oversight.

---

## 👁️ The Vision: Restoring Truth in a Lightless, Synthetic World

Generative AI has completely democratized creativity, but it has simultaneously weaponized deception. From hyper-realistic video deepfakes altering political landscapes, to synthetic voice clones bypassing bank biometric locks, traditional unimodal security defenses have been entirely outpaced.

**Patronus Forensics** was engineered to be the ultimate multimodal digital gatekeeper. Recognizing that no single AI model can catch every forgery, we built an ecosystem that fuses zero-VRAM local physical AI engines (analyzing pixels, frequencies, and tensors) with dynamic cloud-based LLM semantic arbitration (analyzing context and intent). By breaking down suspect media at the absolute mathematical level, Patronus definitively proves authenticity and restores digital truth.

---

## ⚙️ Core Ecosystem Overview (The 5 Forensic Modules)

To provide an impenetrable defense, the platform routes incoming media through one of five distinct, highly specialized forensic nodes.

### 1. 🎥 The Spatial Node (Video Forensics)
*Designed to dismantle deepfakes, face-swaps, and temporal rendering inconsistencies across moving footage.*
* **Ingestion & Keyframe Extraction:** Utilizes OpenCV and FFmpeg to parse massive video files, extracting highly specific I-frames and P-frames without crashing local memory.
* **YOLO Face-Context Hand-Off:** Deploys **YOLOv8-Face** to dynamically map, track, and precisely crop bounding boxes around human subjects across the isolated keyframes.
* **Dual-Track Analysis Pipeline:**
  * **Track A (Facial Artifacts):** Routes cropped faces into a heavy multi-model ensemble featuring **ResNet18** and **ResNet50** classification networks, running alongside deep spatial anomaly detection via **Hugging Face CNN-Transformers**.
  * **Track B (Global Scene):** Full frames are processed by **ConvNeXt** to detect global lighting inconsistencies and AI-generated backgrounds.
* **Visual Explainability (Grad-CAM):** To prevent "black box" verdicts, the module generates **Grad-CAM thermal heatmaps**, allowing the frontend UI to highlight the exact manipulated pixels that triggered the deepfake alert.

### 2. 🖼️ The Photometric Node (Image Forensics & Luminescence v6.0)
*Designed to catch faint biometric lighting anomalies, StyleGAN generations, and subtle digital splicing.*
* **Compression Artifact Grid Audit:** Runs Error Level Analysis (ELA) and 2D Discrete Cosine Transforms (DCT) to map compression anomalies left behind when two disparate images are spliced together.
* **The Luminescence Engine (v6.0):** Our crown jewel physics engine. It converts images to grayscale and runs a native-resolution `cv2.Laplacian` filter to extract high-frequency microscopic gradients (`float64`).
* **Amplitude Amplification:** To prevent faint deepfake edge-signals from being destroyed during downscaling, it utilizes a custom PyTorch `adaptive_max_pool2d` tensor pipeline to preserve peak synthetic artifacts. This is followed by strict Min-Max Normalization to violently amplify the surviving signals into 255-intensity white lines.
* **MobileNetV2 Classification:** The amplified edge-maps are then fed into a highly fine-tuned **MobileNetV2** architecture for final anomaly scoring.

### 3. 🎙️ The Acoustic Node (Audio Forensics)
*Designed to expose synthetic voice clones, AI extortion attempts, and neural vocoder signatures.*
* **Vocal Tract Isolation:** Integrates **Silero Voice Activity Detection (VAD)** to surgically separate human speech from background noise and ambient static.
* **Spectral Discontinuity Mapping:** Computes high-resolution spectrograms (Spectral Flux) to map acoustic discontinuities, unnatural pitch shifts, and frequency phase alignments that are entirely invisible to the human ear.
* **Transformer Verification:** Passes the isolated speech tracks into a **Wav2Vec2** neural network trained specifically to differentiate the organic micro-tremors of human vocal cord physics from the mechanical signatures of neural vocoders (like ElevenLabs or VITS).

### 4. 📧 The Semantic Node (Text & EML Phishing Forensics)
*A dedicated pipeline engineered to catch sophisticated social engineering, business email compromise, and AI-written phishing attacks.*
* **Header & Metadata Extraction:** Deep-parses raw `.eml` files to track spoofed routing trees, validate origin IP addresses, and flag broken SPF/DKIM/DMARC cryptographic signatures.
* **Syntactic NLP Parsing:** Integrates `spaCy` for advanced natural language processing and structural breakdown of the email body.
* **Intent Verification:** Routes the parsed text through a localized, lightweight **DistilGPT2** model specifically trained to detect semantic coercion, financial urgency markers, and specific LLM-generated phrasing patterns.

### 5. 📄 The Document Node (PDF & Forgery Forensics)
*Engineered to expose forged contracts, tampered financial records, and manipulated identity (KYC) documents.*
* **Hidden Layer & Revision Analysis:** Deep-scans PDF and document file trees/structures to reveal hidden layers, masked text blocks, and undeclared revision histories that indicate post-export tampering.
* **Watermarking & Cryptographic Audit:** Audits digital signatures and invisible embedded watermarks to confirm the chain of custody and ensure the document's origin has not been spoofed.
* **OCR vs. Stream Cross-Referencing:** Runs the visually rendered document (via Optical Character Recognition) against the underlying embedded text layer. This instantly flags overlaid fraudulent modifications, such as altered bank account numbers or spoofed legal clauses that exist visually but not structurally.

---

## 🔀 The Arbitration & Telemetry Infrastructure (The Nervous System)

Binding these 5 modules together requires an immensely powerful backend routing architecture to prevent local CPU bottlenecking and ensure real-time UI updates.

* **High-Throughput ASGI Routing:** Powered by Python 3.10+, **FastAPI**, and a **Uvicorn ASGI** server. Using strict `asyncio` concurrency, it routes massive multimodal payloads to their respective physics engines without severing live WebSocket connections.
* **Dynamic Cloud LLM Arbitration:** Because local AI models lack context, the backend fuses local data with Cloud LLMs. We engineered a highly optimized integration layer using the **Google Gemini File API** utilizing `flash-latest` dynamic routing. This automatically bounces complex prompts (bundling local anomaly scores, Laplacian edge-maps, and metadata) between **Gemini 3.6 Flash and 2.5 Flash** based on server availability, guaranteeing ultra-low latency, hallucination-resistant semantic verdicts.
* **Live React Telemetry:** The frontend is powered by a highly resilient **Zustand** global state. It intercepts high-frequency WebSocket JSON payloads, seamlessly rendering Base64 Laplacian edge-maps, Grad-CAM heatmaps, and streaming Deepfake Probability Scores instantly on the React/Tailwind DOM at 60FPS.

---

## 🛠️ Exhaustive Tech Stack

* **Machine Learning & Physics Frameworks:** PyTorch (`torch.nn.functional`), Torchvision (MobileNetV2, ResNet18, ResNet50), Hugging Face (CNN-Transformers, DistilGPT2), Ultralytics (YOLOv8-Face).
* **Computer Vision & Signal Math:** OpenCV (`cv2.Laplacian`, Grad-CAM generation), NumPy (Float64 to UInt8 tensor conversions, Min-Max normalization), Librosa / Torchaudio (Spectrogram mapping), spaCy (NLP).
* **Cloud AI Arbitration:** Google Gemini API (File API, Semantic Prompting, `flash-latest` endpoint routing).
* **Backend Server & Routing:** Python 3.10+, FastAPI, Uvicorn (ASGI Framework), Asyncio (Concurrent execution), SQLite (Chain of custody).
* **Frontend UI & Telemetry:** React.js (Vite), Tailwind CSS (Dark-mode UI), Zustand (Global State Logic), Native Browser WebSockets, strict JSON Schema design.
* **Environments:** Google Colab (T4 GPUs) for original weight training.

---

## 👨‍💻 The Engineering Team

This ecosystem was mathematically engineered and architected by a specialized team:

### 💻 [Debadrita Baksi](https://github.com/debadritabaksi) — Lead Frontend Developer & UX Architect
**Core Focus:** Real-Time Data Visualization, Asynchronous UI Rendering, and Cyber-Forensics Visual Identity.
> Engineered the frontend WebSocket architecture (`useWebSocket`) to intercept continuous, high-frequency JSON payloads from the FastAPI backend. Optimized the React component lifecycle to ensure that live Base64 Laplacian edge-maps and scores render instantly at 60FPS without causing browser memory leaks. Architected the lightweight, high-performance global state using **Zustand** to ensure job IDs and Gemini payloads sync seamlessly. Translated technical authority into a modern UI using Tailwind CSS, anchoring the platform in a strict dark-mode "obsidian" aesthetic with high-contrast cyan and violet anomaly alerts.

### 🧠 [Debjeet Mazumder](https://github.com/KingDev4522) — Lead Machine Learning Engineer & Frontend Architect
**Core Focus:** Computer Vision Mathematics, AI Physics Engines, Visual Explainability, and UI Data Orchestration.
> Served as the principal mathematician. Mathematically solved the "Signal Annihilation" flaw in image resizing by architecting the **Luminescence v6.0 Engine**, utilizing PyTorch `adaptive_max_pool2d` and Min-Max Normalization to violently amplify microscopic synthetic deepfake gradients. Oversaw the heavy spatial ensemble (ResNet18, ResNet50, CNN-Transformers) and engineered the **Grad-CAM thermal map** explainability layer. Designed the *nervous system* of the UI by architecting the strict JSON schemas for the WebSocket payloads, ensuring raw float tensors and variable AI verdicts perfectly matched the React DOM requirements. Managed Colab T4 GPU environments and executed flawless mathematical "brain transplants" into the local API.

### ⚙️ [Mehul Kumar Jaswal](https://github.com/mehul18ji) — Lead Backend Engineer & Cloud AI Architect
**Core Focus:** Server Infrastructure, Asynchronous Pipeline Routing, and Dynamic Cloud LLM Arbitration.
> Architected the high-throughput, non-blocking **FastAPI / Uvicorn ASGI** backend infrastructure capable of ingesting massive multimodal payloads concurrently using Python's `asyncio` without crashing. Built the extraction logic that rips audio tracks from video files, isolates keyframes with OpenCV, and utilizes YOLOv8-Face for dynamic cropping. Engineered the sophisticated API routing engine to dispatch these assets to local forensic modules without CPU bottlenecking. Architected the cloud arbitration layer using the **Google Gemini File API**, specifically implementing dynamic `flash-latest` routing to bounce between Gemini 3.6/2.5 Flash for ultra-low latency contextual verification. Designed the SQLite database schema for rigorous chain-of-custody tracking.

<br>
<div align="center">
  <i>Built with passion, late-night tensor debugging, and a shared vision to protect digital truth.</i>
</div>
