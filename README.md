# AEGIS-HER
### Autonomous Privacy-Preserving Surveillance & Cryptographic Evidence System
> **“See the threat without exposing the people.”**

AEGIS-HER is a multimodal, privacy-focused surveillance and emergency-response prototype. It combines video, audio, hand-gesture and suspicious-activity analysis to identify potentially dangerous situations, assess risk, and support human responders with protected incident evidence.

The system is designed around edge-oriented processing, context-aware decisions, encrypted evidence storage, and controlled access. It is an academic prototype and decision-support system; it is not a certified emergency service or a replacement for human assessment.

---

## Project overview

AEGIS-HER brings together four perception inputs:

- **Video:** violence / non-violence classification from video frames.
- **Audio:** environmental sound classification and audio-based distress cues.
- **Hand gestures:** gesture classification and a rule-based multi-phase distress-gesture flow.
- **Suspicious activity:** image-based classification of suspicious activity classes.

The model outputs are normalized and passed to a multimodal fusion and severity-assessment layer. Context filtering helps reduce false alerts. When an incident requires review, the application can create an incident record, protect evidence using authenticated encryption, manage threshold key shares, maintain an integrity ledger, and notify responders.

### High-level workflow

1. **Capture:** receive camera frames and audio input.
2. **Preprocess:** convert inputs into the formats expected by the individual models.
3. **Inference:** run the available video, audio, gesture and suspicious-activity models.
4. **Fusion and decision:** combine model evidence, apply context rules and calculate a risk/severity result.
5. **Evidence protection:** encrypt incident evidence and manage access through a 2-of-3 Shamir secret-sharing workflow.
6. **Integrity and privacy:** record audit information and apply bystander-redaction functionality.
7. **Responder interface:** display incidents and provide review, alert and evidence-access workflows.

---

## Repository structure

The tree below reflects the main source files and directories currently present in the repository. Runtime data, generated datasets and model artifacts may be created locally and are not all committed to Git.

```text
AEGIS-HER/
│
├── aegis/
│   ├── __init__.py
│   │
│   ├── perception/
│   │   ├── __init__.py
│   │   ├── audio_detector.py
│   │   ├── video_detector.py
│   │   ├── gesture_fsm.py
│   │   ├── model_loader.py
│   │   ├── unified_inference.py
│   │   └── bus.py
│   │
│   ├── decision/
│   │   ├── __init__.py
│   │   ├── fusion_engine.py
│   │   ├── context_filter.py
│   │   ├── severity_rules.py
│   │   └── stalker_tracker.py
│   │
│   ├── vault/
│   │   ├── __init__.py
│   │   ├── cipher.py
│   │   ├── shamir.py
│   │   ├── merkle_ledger.py
│   │   └── bystander_blur.py
│   │
│   └── responder/
│       ├── __init__.py
│       ├── app.py
│       ├── alerts.py
│       ├── database.py
│       └── templates/
│           ├── index.html
│           └── camera.html
│
├── data_preprocessing/
│   ├── main_dataset_preprocessing.py
│   ├── audio_preprocessing.py
│   ├── video_preprocessing.py
│   ├── gesture_preprocessing.py
│   ├── train_audio_model.py
│   ├── train_video_model.py
│   ├── train_gesture_model.py
│   └── train_suspicious_model.py
│
├── models/
│   ├── audio/
│   │   └── labels.json
│   ├── video/
│   │   └── labels.json
│   ├── gesture/
│   │   └── labels.json
│   └── suspicious/
│       └── labels.json
│
├── config.py
├── requirements.txt
├── run_server.py
├── run_dm.py
├── run_dsa.py
├── live_camera_edge.py
├── demo_replay.py
├── create_samples.py
├── evaluate_audio_model.py
├── evaluate_video_model.py
├── evaluate_gesture_model.py
├── evaluate_suspicious_model.py
├── PROJECT_DOCUMENTATION.md
└── README.md
```

### Main components

| Component | Responsibility |
|---|---|
| `data_preprocessing/` | Dataset preparation, preprocessing pipelines and individual model-training scripts |
| `models/` | Model-related assets and class-label mappings for each modality |
| `aegis/perception/` | Sensor/model inference, gesture-state handling, model loading and event communication |
| `aegis/decision/` | Multimodal fusion, context filtering, severity classification and repeated-behaviour tracking |
| `aegis/vault/` | AES-GCM evidence encryption, Shamir key sharing, Merkle audit ledger and bystander redaction |
| `aegis/responder/` | Web server, incident database, alert dispatch and dashboard templates |
| `config.py` | Shared sensor, threshold, vault, alert and edge-node configuration |

---

## Academic project modules

The repository also contains two standalone course-project demonstrations alongside the integrated EDI major project.

| Module | Entry point | Scope |
|---|---|---|
| **DM Course Project** | `python run_dm.py` | Secure evidence storage, AES-GCM encryption, Shamir threshold access, integrity ledger, privacy redaction and SQLite persistence |
| **DSA Course Project** | `python run_dsa.py` | Gesture finite-state machine, Merkle tree concepts, circular buffer, TTL-based tracking, polynomial interpolation and priority queue |
| **EDI Major Project** | `python run_server.py` | Integrated perception, multimodal decision-making, evidence vault and responder dashboard |

---

## Technology stack

- **Language:** Python
- **Machine learning:** PyTorch, TorchAudio, ONNX / ONNX Runtime
- **Computer vision:** OpenCV, MediaPipe, Pillow
- **Audio processing:** Librosa, SoundFile
- **Data processing:** NumPy, Pandas, SciPy, scikit-learn
- **Backend / web:** Python HTTP service, Litestar and Uvicorn dependencies, HTML dashboard templates
- **Database:** SQLite, SQLAlchemy, aiosqlite
- **Security:** Cryptography, PyCryptodome
- **Messaging:** ntfy and Telegram alert integrations; NATS dependency for event communication
- **Testing:** pytest and pytest-asyncio

The installed and actively used components can vary by execution path. Refer to `requirements.txt` for the declared Python dependencies.

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/abhij1401/AEGIS-HER.git
cd AEGIS-HER
```

### 2. Create and activate a virtual environment

**Linux / macOS**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Some machine-learning packages, especially PyTorch, may require an installation command suited to your operating system and CUDA configuration. Check the official PyTorch installation selector if the default dependency installation does not match your hardware.

---

## Run the project

### Integrated EDI application

Start the server from the repository root:

```bash
python run_server.py
```

Open the responder dashboard:

```text
http://localhost:8080/
```

Open the camera interface:

```text
http://localhost:8080/camera
```

For access from another device on the same network, use the host machine's LAN IP address instead of `localhost`. Ensure the host firewall permits the configured port.

### Demo / replay

```bash
python demo_replay.py
```

### Standalone course-project demonstrations

```bash
python run_dm.py
python run_dsa.py
```

Run each command separately from the repository root.

---

## Model preprocessing, training and evaluation

The repository keeps preprocessing and training scripts under `data_preprocessing/`. The project includes separate workflows for audio, video, gesture and suspicious-activity data.

Example entry points:

```bash
python data_preprocessing/audio_preprocessing.py
python data_preprocessing/video_preprocessing.py
python data_preprocessing/gesture_preprocessing.py
```

Training entry points:

```bash
python data_preprocessing/train_audio_model.py
python data_preprocessing/train_video_model.py
python data_preprocessing/train_gesture_model.py
python data_preprocessing/train_suspicious_model.py
```

Evaluation scripts are provided at the repository root:

```bash
python evaluate_audio_model.py
python evaluate_video_model.py
python evaluate_gesture_model.py
python evaluate_suspicious_model.py
```

These commands are entry-point references; check each script's arguments and expected dataset/checkpoint paths before running. Dataset files and trained checkpoints may need to be obtained or generated separately. Do not assume that running preprocessing or training is required to launch inference when compatible trained checkpoints are already available.

---

## Security and privacy design

- **AES-256-GCM:** authenticated encryption for incident evidence.
- **Shamir Secret Sharing:** threshold-based 2-of-3 key reconstruction workflow.
- **SHA-256 integrity ledger:** tamper-evident audit records.
- **Bystander redaction:** functionality intended to reduce exposure of uninvolved people.
- **Human review:** model outputs are decision-support signals and should be reviewed by authorized responders.

**Important:** This is an academic software prototype. Security, privacy, legal admissibility, detection accuracy and operational performance must be independently validated before any real-world deployment. A software implementation or generated certificate does not by itself guarantee legal admissibility or compliance with applicable law.

---

## Documentation

For the extended engineering specification, module explanations and implementation details, see [PROJECT_DOCUMENTATION.md](PROJECT_DOCUMENTATION.md).

## Contributing

1. Clone the repository.
2. Create a branch for your work: `git checkout -b feature/your-feature-name`.
3. Make focused changes and test the relevant module.
4. Commit with a clear message.
5. Push your branch and open a pull request.

## License

No license file is currently specified in this repository. Contact the project maintainers before reusing or distributing the code.
