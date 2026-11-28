<div align="center">

# Smart Study Monitor

**A local desktop focus & ergonomics monitor powered by real-time computer vision.**

Runs 100% on your machine (no web server, no video uploads) to catch drowsiness, phone distractions, slouching, and looking away—while tracking Pomodoro blocks, streaks, and focus scores.

<br/>

![Smart Study Monitor Live Preview](assets/demo_preview.gif)

</div>

---

## How It Works

```mermaid
flowchart LR
    A["Webcam (15 FPS)"] --> B["Face & Pose + YOLOv8"]
    B --> C["Focus Score (0-100%)"]
    B --> D["Priority Audio Arbiter"]
    C --> E["Live HUD + SQLite + PDF/AI Report"]
```

- **3-Second Posture Calibration**: On `START`, sit upright for 3 seconds to lock in your shoulder height and screen distance.
- **Focus Mode**: Hides on-screen warning banners and mutes audio alerts during deep work, then reveals a full-screen summary when you stop.
- **Dual Audio**: Toggle between **Voice** (offline TTS) and **Fun** (custom MP3s mapped per alert in the Audio Manager).

---

## Tech Stack — Where & Why

| Technology | Where Used | Why |
| :--- | :--- | :--- |
| **OpenCV** (`cv2`) | `ui/webcam_panel.py`, `detectors/head_pose.py` | Captures webcam frames, draws the live HUD, and runs 3D `solvePnP` head orientation. |
| **MediaPipe + CVZone** | `detectors/drowsiness.py`, `yawn.py`, `posture.py` | Extracts 468 face landmarks (EAR/MAR) and 33 pose landmarks at ~15 FPS on CPU. |
| **Ultralytics YOLOv8n** | `detectors/phone.py` | Lightweight object detection (`yolov8n.pt`) for real-time cell phone bounding boxes. |
| **CustomTkinter + Pillow** | `ui/*` | Native dark-mode desktop GUI with an embedded camera canvas and live score ring. |
| **pyttsx3 + Pygame** | `audio/tts_engine.py`, `audio/alarm_manager.py` | Offline voice alerts (with your name) and custom `.mp3`/`.wav` soundboard playback. |
| **SQLite** | `analytics/session.py` | Zero-config local database (`data/study_monitor.db`) for 1 Hz frame logs and streaks. |
| **ReportLab** | `analytics/report_generator.py` | Generates downloadable PDF session summaries alongside CSV frame exports. |
| **Gemini 1.5 Flash** | `analytics/llm_coach.py` | Optional post-session study tips using your aggregated stats (requires your own API key). |

---

## Local Installation

> **Note:** This is a **native desktop application** (Windows / macOS / Linux), not a web app. You need **Python 3.10+**, a working **webcam**, and optionally **Git LFS** (`git lfs install`) to pull `yolov8n.pt` (otherwise Ultralytics downloads it automatically on first run).

```bash
git clone https://github.com/Satyam810/Smart_Study_Monitor.git
cd Smart_Study_Monitor

python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux

pip install -r requirements.txt
python main.py
```

---

## Quick Usage

1. **Onboarding**: Enter your name, daily study-hour goal, and preferred alert mode on first launch.
2. **Start a Session**: Click **START** and look at the screen for 3 seconds to calibrate posture.
3. **Controls**: Use **PAUSE**, **STOP**, **FOCUS MODE**, **BREAK**, or the **Voice / Fun** audio switch in the bottom bar.
4. **Analytics & AI Coach**: Open **History** for 7-day charts and a 30-day heatmap, **Audio** to upload custom alert sounds, or **Settings** to tune thresholds and add an optional Gemini API key.

<details>
<summary><strong>Configuration & Project Structure</strong></summary>

### Key Thresholds (`config.py`)
| Constant | Default | Purpose |
| :--- | :--- | :--- |
| `EAR_THRESHOLD` | `11.0` | Eye-closure ratio (`100 * eye_height / face_width`) |
| `MAR_THRESHOLD` | `0.55` | Inner-lip Mouth Aspect Ratio for yawn detection |
| `PHONE_CONFIDENCE` | `0.50` | Minimum YOLOv8 confidence for phone alerts |
| `HEAD_YAW_LIMIT` / `PITCH_LIMIT` | `30.0°` / `25.0°` | Head rotation limits before flagging `looking_away` |
| `DEFAULT_STUDY_MIN` | `25` | Default Pomodoro study block (minutes) |

### Directory Layout
```text
Smart_Study_Monitor/
├── main.py          # App entry point & lifecycle
├── config.py        # Central thresholds & paths
├── detectors/       # Drowsiness, yawn, head pose, posture, phone
├── analytics/       # SQLite logger, focus score, streaks, PDF/CSV, Gemini coach
├── audio/           # Offline TTS & priority/cooldown soundboard
├── ui/              # CustomTkinter dashboard, HUD, settings & history
├── utils/           # Camera wrapper, rotating logger, validators
└── tests/           # Unit tests
```

</details>

---

## Privacy & Data

- **Video stays on your machine**: Nothing from the camera is recorded or uploaded.
- **Local files**: Sessions are stored in `data/study_monitor.db`, and your settings—including an optional Gemini API key—are saved in `data/user_config.json`. The key is stored as plain text in that file, so do not commit the `data/` folder.
- **When the network is used**: Installing dependencies, the first-run YOLO weight download if `yolov8n.pt` is missing, and the optional Gemini coaching call (only after you add a key).

---

## Limitations

This is a study aid, **not** a medical or safety device. Do not rely on it for driving or any situation where drowsiness is dangerous. It tracks one face at a time, and detection accuracy depends on lighting, camera quality, and your desk setup.

---

## Troubleshooting

- **No camera or a black preview**: Close other apps holding the webcam (video calls, other capture tools), then restart the app.
- **Missed or jumpy detections**: Face a light source, keep your face fully in frame, and avoid strong backlighting.
- **Too many false alerts**: Adjust the relevant threshold in **Settings**, starting with the one firing most often.
- **No voice on Linux**: `pyttsx3` requires a speech backend such as `espeak` installed (`sudo apt install espeak`).

---

## Development & Contributing

Run the unit test suite before opening a pull request:

```bash
python -m unittest discover -s tests -v
```

Bug reports, feature suggestions, and pull requests are welcome on [Issues](https://github.com/Satyam810/Smart_Study_Monitor/issues).

---

<div align="center">

### Built by **Satyam**

[![GitHub](https://img.shields.io/badge/GitHub-@Satyam810-1a1a2e?style=for-the-badge&logo=github&logoColor=00d4ff)](https://github.com/Satyam810)
[![License: MIT](https://img.shields.io/badge/License-MIT-1a1a2e?style=for-the-badge&logo=opensourceinitiative&logoColor=00e676)](LICENSE)

<sub>Smart Study Monitor · Open-source under the MIT License</sub>

</div>
