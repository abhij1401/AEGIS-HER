# AEGIS-HER: Autonomous Privacy-Preserving Surveillance & Cryptographic Defense Matrix
### Unified Engineering Project Specification: DM Course Project | DSA Course Project | Major Project (EDI)

---

## 1. Executive Summary & Plain-English Overview

### What is AEGIS-HER?
Traditional surveillance systems present an impossible tradeoff:
1. **Public CCTV cameras invade everyone's privacy**, storing hours of innocent citizens walking, talking, and living their private lives.
2. **SOS mobile apps fail in real emergencies**, because an attacker will never let a victim pull out her phone, unlock it, and dial 100 or tap an app.

**AEGIS-HER solves both problems with a single philosophy: *"See the threat without exposing the people."***

Instead of storing raw video 24/7, AEGIS-HER runs lightweight AI on edge cameras and microphones. It continuously watches and listens in temporary volatile RAM (discarding benign footage every 30 seconds). The moment a covert distress gesture (the international "Signal for Help") or physical struggle is detected:
1. The 30-second incident video is **instantly locked and encrypted using military-grade AES-256-GCM**.
2. The decryption key is **split into 3 mathematical puzzle pieces (Shamir's Secret Sharing)** and distributed across Police, Rapid Response, and Family Guardians.
3. **No single person—not even the police or system admin—can view the footage alone.** It requires a quorum of at least 2 independent parties to approve and reconstruct the key.
4. Innocent bystanders have their faces and bodies **verifiably blurred**, while generating a **Section 65B Indian Evidence Act court-admissible cryptographic Merkle proof**.

---

## 2. High-Level Step-by-Step Workflow (Simple Words)

```
[ STEP 1: EDGE SENSING ]
  Webcam & 16 kHz Microphone monitor public area (Temporary 30s RAM circular buffer).
       │
       ▼
[ STEP 2: MULTI-MODAL RECOGNITION ]
  • Vision AI tracks 21 hand landmarks for Covert SOS Gesture (Palm -> Tuck -> Fist).
  • Audio AI scans for 1.5 - 4.0 kHz human scream formants.
  • Kinetic Filter checks for violent chaotic jerk while ignoring rhythmic dancing/sports.
       │
       ▼
[ STEP 3: CONTEXT & SEVERITY TRIAGING ]
  • Level 0: Benign activity (dancing, hugging) -> Suppressed, RAM discarded.
  • Level 1: Lingering proximity warning -> Proactive alert, footage remains local.
  • Level 2: Covert Help Gesture -> Silent Vault Lock + 2-of-3 Key Split.
  • Level 3: Physical Assault / Duress -> High-Priority Push Alert + Siren Beacon.
       │
       ▼
[ STEP 4: CRYPTOGRAPHIC VAULT SEALING (DM FOCUS) ]
  • Incident footage encrypted with AES-256-GCM (128-bit authentication tag).
  • Master key split into 3 polynomial tokens (Police, NGO, Family).
  • Bystander faces blurred; immutable block added to SHA-256 Merkle Ledger.
       │
       ▼
[ STEP 5: MULTI-DEVICE DISPATCH ]
  • High-priority push alerts sent to mobile phones via ntfy.sh and Telegram.
  • Real-time tactical dashboard lights up on responder terminals (LAN/Internet).
       │
       ▼
[ STEP 6: QUORUM UNLOCK & COURT PROOF ]
  • Police + Guardian submit their shares -> Quorum reached (2 of 3).
  • Master key reconstructed in 1.2s; footage unlocked for courtroom evidence.
  • Section 65B electronic evidence certificate generated with Merkle root hash.
```

---

## 3. Project Architecture Divided into 3 Distinct Modules

To fulfill academic course requirements and engineering evaluation criteria, this project is modularized into **3 separate executable parts**:
1. **Course Project 1 (DM CP):** Data Management & Secure Storage
2. **Course Project 2 (DSA CP):** Data Structures & Algorithms
3. **Major Project (EDI):** Integrated Autonomous Tactical Defense Matrix

```
                      ┌────────────────────────────────────────────────────────┐
                      │                 MAJOR PROJECT (EDI)                    │
                      │   Full End-to-End Tactical Defense Matrix System       │
                      │   (run_server.py + demo_replay.py + camera.html)       │
                      └──────────────────────────┬─────────────────────────────┘
                                                 │
                        ┌────────────────────────┴────────────────────────┐
                        ▼                                                 ▼
     ┌─────────────────────────────────────┐   ┌─────────────────────────────────────┐
     │       COURSE PROJECT 1: DM CP       │   │      COURSE PROJECT 2: DSA CP       │
     │   Secure Storage & Cryptography     │   │     Data Structures & Algorithms    │
     │   (Standalone: run_dm.py)           │   │     (Standalone: run_dsa.py)        │
     ├─────────────────────────────────────┤   ├─────────────────────────────────────┤
     │ • AES-256-GCM File Encryption       │   │ • 3-Phase Gesture FSM (DFA)         │
     │ • Shamir Threshold Key Quorum       │   │ • Complete Binary Merkle Hash Tree  │
     │ • Section 65B Merkle Audit Ledger   │   │ • Circular Ring Buffer (Telemetry)  │
     │ • DPDP Bystander Privacy Blurring   │   │ • Ephemeral Stalker TTL Hash Table  │
     │ • SQLite Relational Persistence     │   │ • Lagrange Polynomial Interpolation │
     │ • Distributed Access Control        │   │ • Binary Min-Heap Priority Queue    │
     └─────────────────────────────────────┘   └─────────────────────────────────────┘
```

---

# PART 1: Course Project — Data Management (DM CP)

### Focus Area: Data Storage, File Encryption, Integrity, and Privacy Compliance
This module focuses exclusively on **how data is stored, encrypted, verified, and audited**. It does not require any camera or machine learning models to run.

### Core Theoretical Concepts Implemented:
1. **Authenticated Symmetric Encryption (AES-256-GCM):**
   - Encrypts high-definition video evidence blocks.
   - Computes a 128-bit authentication tag (MAC) over ciphertext and Additional Authenticated Data (AAD) containing camera ID, timestamp, and GPS coordinates.
   - Prevents ciphertext alteration and replay attacks.
2. **Threshold Secret Sharing ($k$-of-$n$ Quorum):**
   - Implements Shamir's Secret Sharing over the Mersenne Prime finite field $GF(2^{521} - 1)$.
   - Master AES key is split into $n=3$ shares ($k=2$ threshold).
   - Guarantees zero single-party decryption authority.
3. **Immutable Merkle Audit Ledger (Section 65B Compliance):**
   - Cryptographic append-only chain of custody.
   - Each audit block contains `index`, `prev_hash`, `timestamp`, `event_type`, `payload_hash`, and `block_hash`.
   - Adheres to Section 65B of the Indian Evidence Act for electronic record admissibility.
4. **Differential Privacy & Verifiable Redaction (DPDP Act 2023):**
   - Blurs bystander regions of interest while preserving the exact mathematical hash of the incident area.
   - Edge node signs the redaction commitment so courts can verify evidence authenticity without deanonymizing bystanders.
5. **Relational Database Management (SQLite Schema):**
   - Stores incident metadata, key shares, audit logs, and performance metrics across normalized tables with primary keys, foreign keys, and indexes.

### How to Run ONLY the DM Module:
Open terminal in the project directory and execute:
```powershell
python run_dm.py
```
*(On systems using MSYS2 or custom Python environments, ensure `python` or `python3` is in PATH).*

### What `run_dm.py` Demonstrates:
- Generates a 256-bit AES master key and seals a simulated CCTV forensic video stream.
- Splits the key into 3 serialized tokens (`AEGIS-ey...`) for Police, NGO, and Guardian.
- Demonstrates access denial when only 1 share is submitted.
- Reconstructs the exact key and decrypts the evidence when 2 shares are combined.
- Records events in the Merkle audit ledger, checks linear hash chaining, and computes the Merkle root hash.
- Executes verifiable bystander redaction with cryptographic proof generation.
- Inserts and queries records from SQLite tables.

### Student Responsibilities for DM Course Project:
| Team Member | Specific Responsibility / Deliverable |
| :--- | :--- |
| **Member A (Lead: Cryptographic Storage)** | Implementation of `AesGcmVault`, AES-256-GCM authenticated encryption, 96-bit nonce generation, and AAD metadata binding. |
| **Member B (Access Control & Quorum)** | Implementation of `ShamirSecretSharing`, finite field arithmetic over $GF(2^{521}-1)$, role serialization tokens, and quorum validation logic. |
| **Member C (Audit Ledger & Compliance)** | Implementation of `MerkleLedger`, block hashing, linear chain integrity verification, Section 65B affidavit generator, and DPDP bystander redaction filter. |
| **Member D (Database & Persistence)** | Design of relational SQLite schema (`incidents`, `key_shares`, `audit_ledger`, `operational_metrics`), SQL query optimization, and transaction handling. |

---

# PART 2: Course Project — Data Structures & Algorithms (DSA CP)

### Focus Area: Formal Data Structures, Mathematical Algorithms, and Big-O Complexity
This module implements, benchmark-tests, and visualizes 6 fundamental data structures and algorithms used within the AEGIS-HER defense matrix.

### The 6 Core DSA Implementations:

#### 1. Deterministic Finite Automaton (FSM / DFA)
- **Purpose:** Covert distress gesture recognition without expensive deep temporal models.
- **Formal Definition:** $M = (Q, \Sigma, \delta, q_0, F)$
  - $Q = \{\text{IDLE}, \text{PHASE\_1\_PALM}, \text{PHASE\_2\_TUCK}, \text{PHASE\_3\_FIST\_SOS}\}$
  - $\Sigma = \{\text{PALM\_DETECTED}, \text{TUCK\_DETECTED}, \text{FIST\_DETECTED}, \text{TIMEOUT}\}$
  - Transition function $\delta(Q, \Sigma)$ enforces time window ($0.5\text{s} \le \Delta t \le 3.5\text{s}$).
- **Time Complexity:** $O(1)$ per frame transition | **Space Complexity:** $O(1)$.

#### 2. Complete Binary Merkle Hash Tree
- **Purpose:** Instant tamper verification of evidence records and $O(\log n)$ audit proofs.
- **Mechanism:** Leaf nodes store SHA-256 hashes of incidents. Internal nodes store $H_{\text{parent}} = \text{SHA-256}(H_{\text{left}} \parallel H_{\text{right}})$.
- **Time Complexity:** Tree build $O(n)$, Inclusion Proof generation $O(\log n)$, Verification $O(\log n)$.
- **Space Complexity:** $O(n)$ storage.

#### 3. Circular Ring Buffer (Sliding Window Queue)
- **Purpose:** Constant-memory streaming of live sensor telemetry (audio RMS, scream formants, motion jerk).
- **Mechanism:** Fixed-capacity array with modular arithmetic pointers `head = (head + 1) % capacity`. Maintains running accumulator for $O(1)$ moving averages and $O(K)$ discrete variance/jerk.
- **Time Complexity:** Push $O(1)$, Running Mean $O(1)$, Jerk Variance $O(K)$.
- **Space Complexity:** $O(K)$ bounded memory.

#### 4. Hash Map with Time-To-Live (TTL) & Salt Eviction
- **Purpose:** Privacy-preserving stalker tracking without storing persistent personal data.
- **Mechanism:** Key is non-reversible HMAC $\text{HMAC}(k_{\text{salt}}, \text{appearance\_embedding})$. Tracks spatial trajectory points. Automatically expires entries when TTL exceeds 600s. Periodic salt rotation performs zero-trace memory wipe.
- **Time Complexity:** Insert/Lookup $O(1)$ average | **Space Complexity:** $O(M)$ bounded by cache size.

#### 5. Lagrange Polynomial Interpolation over Galois Fields
- **Purpose:** Mathematical secret sharing and reconstruction.
- **Mechanism:** Evaluates $f(x) = S + \sum_{i=1}^{k-1} a_i x^i \pmod P$. Recovers constant term $S = f(0)$ using Lagrange basis polynomials:
  $$\ell_j(0) = \prod_{m \neq j} \frac{-x_m}{x_j - x_m} \pmod P$$
  Modular division calculated via Fermat's Little Theorem: $a^{-1} \equiv a^{P-2} \pmod P$.
- **Time Complexity:** $O(k^2)$ polynomial evaluation and recovery | **Space Complexity:** $O(k)$.

#### 6. Binary Heap Priority Queue for Threat Triaging
- **Purpose:** Prioritizing multi-sensor incidents for emergency dispatch.
- **Mechanism:** Min-heap with inverted weights so highest severity events emerge first (Level 3 Assault > Level 2 Covert SOS > Level 1 Stalker Warning > Level 0 Suppressed).
- **Time Complexity:** Push $O(\log k)$, Pop $O(\log k)$, Peek $O(1)$ | **Space Complexity:** $O(k)$.

### Summary Complexity Table:
| Data Structure / Algorithm | Operation | Average Time | Worst Time | Space |
| :--- | :--- | :--- | :--- | :--- |
| **Covert Gesture FSM (DFA)** | State Transition | $O(1)$ | $O(1)$ | $O(1)$ |
| **Merkle Hash Tree** | Tree Construction | $O(n)$ | $O(n)$ | $O(n)$ |
| **Merkle Audit Proof** | Inclusion Proof & Verify | $O(\log n)$ | $O(\log n)$ | $O(\log n)$ |
| **Circular Ring Buffer** | Push & Running Average | $O(1)$ | $O(1)$ | $O(K)$ |
| **Stalker TTL Hash Table** | Insert / Trajectory Lookup | $O(1)$ | $O(M)$ | $O(M)$ |
| **Lagrange Interpolation** | Polynomial Key Recovery | $O(k^2)$ | $O(k^2)$ | $O(k)$ |
| **Binary Heap Priority Queue**| Event Triaging & Dispatch| $O(\log k)$ | $O(\log k)$ | $O(k)$ |

### How to Run ONLY the DSA Module:
Open terminal in the project directory and execute:
```powershell
python run_dsa.py
```

### What `run_dsa.py` Demonstrates:
- Simulates symbol ingestion through the DFA, showing state transitions and alarm trigger.
- Builds a 4-leaf binary Merkle Tree, prints the root hash, generates a 2-step audit proof, verifies proof validity, and executes an automated tamper-detection test.
- Pushes values into the Circular Ring Buffer, displaying $O(1)$ moving averages and discrete jerk.
- Hashes synthetic person embeddings into ephemeral tokens, tracks 3 sightings, triggers stalker alarm, and rotates cryptographic salt.
- Encodes a 20-digit secret into a degree-1 polynomial, computes 3 points, and reconstructs the secret using 2 points via Lagrange interpolation.
- Inserts 4 mixed-severity events into the Priority Queue and pops them in order of urgency.
- Outputs the complete asymptotic complexity analysis table.

### Student Responsibilities for DSA Course Project:
| Team Member | Specific Responsibility / Deliverable |
| :--- | :--- |
| **Member A (Automata & State Machines)** | Mathematical formalization of DFA, state transition matrices, gesture sliding-window timeout bounds, and duress sequence branching. |
| **Member B (Trees & Cryptographic Proofs)** | Implementation of `MerkleBinaryTree`, recursive tree construction, $O(\log n)$ sibling proof traversal, and tamper detection verification. |
| **Member C (Polynomial Algebra & Numbers)** | Implementation of `LagrangeThresholdCrypt`, Horner's method for polynomial evaluation, modular inverse via Fermat's Little Theorem, and GF arithmetic. |
| **Member D (Queues, Heaps & Hash Tables)** | Implementation of `CircularRingBuffer`, running accumulator logic, `PrivacyPreservingTTLTable`, and `ThreatPriorityQueue` binary heap. |

---

# PART 3: Major Project / EDI (Engineering Design & Innovation)

### Focus Area: Complete Integrated Tactical Defense Matrix
The Major Project / EDI submission unites **DM (Storage/Security)** and **DSA (Algorithms)** with **Real-Time Edge AI Perception, Tony Stark Arc-Reactor HUD, Multi-Device Mobile Dispatch, and Hardware Expansion**.

### Key System Capabilities:
1. **In-Browser Real-Time Webcam Sensor Node (`camera.html`):**
   - Runs MediaPipe Hands 21-landmark tracking directly in the browser at 30 FPS.
   - Stark-grade visual HUD with glowing cyan skeletal hand reticles and corner targeting brackets.
   - **Arc-Reactor Tri-Segment Charging Ring:** Seg 1 (Palm) -> Seg 2 (Thumb Tuck) -> Seg 3 (Trapped Fist SOS).
   - **F.R.I.D.A.Y. Tactical Voice Feedback:** Speaks real-time status updates ("Gesture acquired", "Thumb compression confirmed", "Critical distress lock confirmed").
   - Web Audio synthesizer beeps on phase shifts and klaxon alarms on emergency.
   - 16 kHz acoustic frequency analyzer for human scream detection (1.5 - 4.0 kHz).
   - Spatiotemporal kinetic jerk analyzer to distinguish violence from dancing.
2. **Tactical Responder Command Dashboard (`index.html`):**
   - Holographic HUD theme (Orbitron, Rajdhani, glowing neon cyan/amber/rose dials).
   - Rotating SVG Arc Reactor core indicating system readiness.
   - 2D Radar visualizer scanning local perimeter.
   - Real-time Polynomial Curve Canvas showing Shamir 2-of-3 Lagrange interpolation.
   - Interactive 2-of-3 Quorum Key Unlock console.
   - Section 65B Electronic Evidence Affidavit Modal with SHA-256 Merkle root verification.
3. **Multi-Device Live Demonstration (Laptop + Phone):**
   - **Device 1 (Laptop):** Runs camera node (`http://localhost:8080/camera`).
   - **Device 2 (Phone or 2nd Laptop):** Connects to the laptop's LAN IP (`http://<LAN-IP>:8080`) or receives instant mobile push alerts via `https://ntfy.sh/aegis-tactical-alerts`.
   - When a student performs the 3-phase gesture in front of Device 1, Device 2 immediately sounds the alarm, receives the push alert, and displays the locked incident!

### How to Run the Major Project / EDI:

#### Option A: Live Multi-Device Interactive Demo (Viva / Presentation)
1. **Start the Tactical Server:**
   ```powershell
   python run_server.py
   ```
   *(Terminal displays the local server URL and your machine's LAN IP, e.g. `http://192.168.89.124:8080`).*
2. **Open Device 1 (Camera Node):**
   Open Chrome/Edge and go to:
   ```
   http://localhost:8080/camera
   ```
   Click **"ENGAGE SENSORS & AI"** and grant camera & microphone permissions.
3. **Open Device 2 (Responder Terminal or Phone):**
   - On your phone (connected to same Wi-Fi/Hotspot), open:
     `http://<your-lan-ip>:8080` (or open `https://ntfy.sh/aegis-tactical-alerts` in your mobile browser).
4. **Trigger the Live Alarm:**
   - Show your hand to the camera on Device 1:
     1. Open Palm (Fingers Up) -> F.R.I.D.A.Y. says *"Gesture acquired. Open palm confirmed."*
     2. Fold Thumb across palm -> F.R.I.D.A.Y. says *"Thumb compression confirmed."*
     3. Close 4 fingers over thumb (Trapped Fist) -> Arc reactor turns crimson, siren sounds, F.R.I.D.A.Y. says *"Critical distress lock confirmed."*
   - Instantly check Device 2: The mobile phone chimes, receives the push alert, and the incident appears in the locked vault on the dashboard!
5. **Demonstrate 2-of-3 Quorum Unlock:**
   - On the dashboard, click **"Submit Share"** under Tactical Police (1 share submitted -> remains locked).
   - Click **"Submit Share"** under Family Guardian (2 shares submitted -> Quorum achieved!).
   - Master key is reconstructed in 1.2s; evidence preview unlocks.
   - Click **"Section 65B Legal Certificate"** to view and print the legal affidavit with Merkle root hash.

#### Option B: Automated Headless Benchmark Audit
For instant grading, benchmarking, or automated viva demonstration without webcam:
```powershell
python demo_replay.py
```
This executes the 5-step benchmark audit and prints the quantified performance table:
- False-alarm rate reduced from 42.5% to 3.1% (92.7% reduction factor).
- Mean decision latency: 33.9 ms.
- Compute energy saved: 70.0% by gating heavy models behind cheap heuristics.
- Key release latency: 1.20s.
- Section 65B Merkle Root verification: PASSED.

---

## 4. Hardware Add-On Roadmap (Part B Expansion)

For physical hardware exhibitions and micro-controller courses (Digital Systems & Microprocessors), low-cost hardware add-ons can be integrated per module:

| Subsystem | Hardware Add-On | Hardware Components | Function & Course Alignment |
| :--- | :--- | :--- | :--- |
| **Perception (Member 1)** | **Echo-Locate Acoustic Node** | Dual I2S MEMS Microphones (INMP441), SG90 Servo, ESP32 | Samples stereo audio at 16 kHz. Calculates Time Difference of Arrival (TDOA) and rotates camera toward high-frequency screams. (ADC, I2S bus, PWM servo control). |
| **Decision (Member 2)** | **Squeeze-Code Wearable** | FSR Pressure Sensor, MPU6050 Accelerometer, Coin Vibration Motor, ESP32-C3 | Hidden wearable under sleeve or strap. A secret rhythmic squeeze sends an encrypted Bluetooth/ESP-NOW SOS. Vibration motor gives silent tactile confirmation. (GPIO interrupts, I2C bus). |
| **Vault (Member 3)** | **Vault Hardware Tamper Box** | Microswitch tamper lever, DS3231 RTC Clock, ATECC608A Secure Element | Physical hardware enclosure for edge server. If case is forced open, hardware interrupt triggers zeroization (RAM master key wiped, evidence sealed permanently). (SPI/I2C security). |
| **Responder (Member 4)** | **Lamp Ladder Strobe Beacon** | WS2812B Addressable RGB LED Strip, Piezo Buzzer, ESP8266 / Relay | Visual/audible deterrence beacon: Soft amber for Level 1, flashing blue for Level 2, full 110 dB siren and red strobe for Level 3 assault. (UART, PWM, GPIO control). |

*Note: All software runs completely standalone without hardware. Hardware modules connect via standard HTTP/WebSocket/ESP-NOW endpoints.*

---

## 5. Team Responsibilities & Work Allocation Matrix (EDI / Major Project)

| Role & Title | Owner | Core Deliverables & Work to be Done |
| :--- | :--- | :--- |
| **Member 1: Perception Engine & AI Sensing** | Member 1 | 1. Implement MediaPipe 21-landmark 3-phase Covert Gesture FSM.<br>2. Build 16 kHz acoustic frequency spectrum analyzer for scream formant isolation (1.5 - 4.0 kHz).<br>3. Build spatiotemporal motion energy & chaotic jerk differential filter.<br>4. Integrate Tony Stark HUD reticle overlays, MediaPipe canvas landmarks, and Arc Reactor FSM charging ring.<br>5. *(Hardware Option)* Build ESP32 Echo-Locate acoustic servo node. |
| **Member 2: Decision, Fusion & Privacy Engine** | Member 2 | 1. Implement Bayesian multi-modal fusion engine combining audio, video, and gesture scores.<br>2. Build Context Filter to suppress false alarms from dancing, hugging, sports, and crowd celebration.<br>3. Implement Severity Rules (Level 0 Benign, Level 1 Warning, Level 2 Covert SOS, Level 3 Assault).<br>4. Implement Ephemeral Stalker Tracker with rotating cryptographic salt (DPDP compliance).<br>5. *(Hardware Option)* Build Squeeze-Code wearable silent alarm trigger. |
| **Member 3: Vault, Cryptography & Evidence Security** | Member 3 | 1. Implement AES-256-GCM authenticated encryption with 128-bit MAC and AAD metadata binding.<br>2. Implement Shamir's Secret Sharing ($k=2, n=3$) threshold quorum over Galois field $GF(2^{521}-1)$.<br>3. Implement immutable SHA-256 Merkle Ledger with linear hash chaining and Section 65B legal affidavit export.<br>4. Implement DPDP verifiable bystander privacy redaction filter.<br>5. *(Hardware Option)* Build Vault Tamper Seal Box with RTC clock and anti-tamper wipe switch. |
| **Member 4: Responder Dashboard, Full-Stack & Integration** | Member 4 | 1. Build Tony Stark HUD Responder Dashboard (`index.html`) with rotating Arc Reactor SVG and radar scanner.<br>2. Build Live Edge Camera Web Interface (`camera.html`) with Web Speech (F.R.I.D.A.Y.) and audio synthesizer.<br>3. Configure multi-device networking (LAN IP discovery, ntfy.sh mobile push alerts, REST API).<br>4. Implement SQLite relational database manager (`database.py`) and benchmark replay (`demo_replay.py`).<br>5. *(Hardware Option)* Build Lamp Ladder addressable LED strobe and buzzer deterrent. |

---

## 6. Summary Comparison: How to Present Each Part

| Feature / Criteria | Part 1: DM CP | Part 2: DSA CP | Part 3: Major Project (EDI) |
| :--- | :--- | :--- | :--- |
| **Runner Script** | `python run_dm.py` | `python run_dsa.py` | `python run_server.py` & `demo_replay.py` |
| **Target Evaluator** | DBMS / Storage / InfoSec Faculty | Algorithms / Data Structures Faculty | EDI / Final Major Project Committee |
| **Primary Focus** | Encryption, Quorum, Storage, Redaction | FSM, Merkle Tree, Buffers, Heaps, $O$-Complexity | End-to-end AI, Stark HUD, Multi-Device, Hardware |
| **Hardware Required** | None (Runs purely in Python) | None (Runs purely in Python) | Webcam + Laptop (Optional Phone on Wi-Fi) |
| **Key Output** | AES-256 ciphertext, Shamir tokens, Sec 65B | DFA transitions, Merkle proof, Big-O table | Live video detection, phone push alerts, legal PDF |
