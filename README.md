# 🛡️ AEGIS-HER
### Autonomous Privacy-Preserving Surveillance & Cryptographic Evidence System

<p align="center">
  <strong>“See the threat without exposing the people.”</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Project-EDI-blue?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Python-3.x-yellow?style=for-the-badge&logo=python" />
  <img src="https://img.shields.io/badge/AI-Multimodal-purple?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Security-AES--256--GCM-green?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Status-Academic%20Prototype-orange?style=for-the-badge" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Computer%20Vision-OpenCV-blue" />
  <img src="https://img.shields.io/badge/Deep%20Learning-PyTorch-red" />
  <img src="https://img.shields.io/badge/Database-SQLite-lightgrey" />
  <img src="https://img.shields.io/badge/Privacy-Preserving-success" />
  <img src="https://img.shields.io/badge/License-Not%20Specified-lightgrey" />
</p>

---

## 📌 Overview

**AEGIS-HER** is a multimodal, privacy-focused surveillance and emergency-response system designed to identify potentially dangerous situations through multiple input modalities.

Traditional surveillance systems continuously capture and store large amounts of video, often exposing the privacy of innocent individuals. AEGIS-HER explores an alternative approach by combining AI-based perception, context-aware decision-making, cryptographic evidence protection and responder support.

The system analyzes:

- 🎥 **Video:** Violence and non-violence detection.
- 🔊 **Audio:** Environmental sound and distress-related sound classification.
- ✋ **Hand Gestures:** Gesture recognition and multi-phase distress gesture detection.
- 🧠 **Suspicious Activity:** Image-based suspicious activity classification.

The outputs from these perception modules are processed by a multimodal fusion engine. The resulting risk assessment can support incident handling, evidence protection and responder notification.

The project also explores privacy-preserving evidence management using AES-GCM encryption, Shamir Secret Sharing, SHA-256 integrity verification and bystander redaction.

> **Note:** AEGIS-HER is an academic prototype and decision-support system. It is not a certified emergency response service or a replacement for human assessment.

---

## 🎯 Project Objectives

1. Develop a multimodal AI-based surveillance and emergency detection system.
2. Detect potentially dangerous activities using video, audio and hand gestures.
3. Integrate independently trained models through a common inference pipeline.
4. Use multimodal fusion to combine evidence from different detection modules.
5. Reduce unnecessary alerts through context filtering and severity assessment.
6. Protect incident evidence using authenticated encryption.
7. Explore threshold-based evidence access using Shamir Secret Sharing.
8. Maintain evidence integrity using cryptographic hashing and a Merkle ledger.
9. Support bystander privacy through image/video redaction.
10. Provide a responder dashboard for incident monitoring and review.

---

## 🏗️ System Architecture

AEGIS-HER is organized into three academic project modules:

| Module | Description | Entry Point |
|---|---|---|
| DM Course Project | Data management, secure storage and cryptography | `run_dm.py` |
| DSA Course Project | Data structures and algorithms | `run_dsa.py` |
| EDI Major Project | Integrated multimodal surveillance and response system | `run_server.py` |

### High-Level Architecture

```mermaid
flowchart TD
    A["Camera Input"] --> B["Video Processing"]
    C["Microphone Input"] --> D["Audio Processing"]
    E["Hand Gestures"] --> F["Gesture Recognition"]
    G["Image Input"] --> H["Suspicious Activity Detection"]

    B --> I["Multimodal Perception Layer"]
    D --> I
    F --> I
    H --> I

    I --> J["Unified Inference"]
    J --> K["Multimodal Fusion Engine"]

    K --> L["Context Filtering"]
    L --> M["Severity Assessment"]

    M --> N{"Incident Assessment"}

    N -->|No Significant Risk| O["Continue Monitoring"]
    N -->|Potential Incident| P["Incident Management"]

    P --> Q["Evidence Protection"]
    Q --> R["AES-GCM Encryption"]
    Q --> S["Shamir Secret Sharing"]
    Q --> T["Merkle Integrity Ledger"]
    Q --> U["Bystander Redaction"]

    P --> V["SQLite Database"]
    P --> W["Responder Dashboard"]
    P --> X["Alert System"]

    R --> W
    S --> W
    T --> W
    U --> W
    V --> W
