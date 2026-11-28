<div align="center">

# 🎓 Smart Study Monitor

**AI-Powered Focus, Ergonomics & Productivity Companion**

[![Python](https://img.shields.io/badge/Python-3.10%2B-00d4ff?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-Face%20%26%20Pose-00C7B7?style=for-the-badge&logo=google&logoColor=white)](https://developers.google.com/mediapipe)
[![YOLOv8](https://img.shields.io/badge/YOLOv8-Object%20Detection-7b2ff7?style=for-the-badge)](https://ultralytics.com/)
[![CustomTkinter](https://img.shields.io/badge/CustomTkinter-Dark%20UI-1a1a2e?style=for-the-badge)](https://customtkinter.tomschimansky.com/)
[![Gemini AI](https://img.shields.io/badge/Gemini%201.5%20Flash-AI%20Coach-00e676?style=for-the-badge&logo=googlegemini&logoColor=white)](https://aistudio.google.com/)

*Real-time, privacy-first computer vision and behavioral coaching built to protect your focus, posture, and study consistency.*

</div>

---

## ✨ Key Capabilities

### 👁️ Multi-Modal Computer Vision Pipeline
- **Drowsiness Detection (EAR)**: Scale-invariant Eye Aspect Ratio tracking (`100 × eye_height / face_width`) with soft (`15` frames) and hard (`45` frames) fatigue alerts.
- **3-Tier Yawn Intelligence (MAR)**: Inner-lip Mouth Aspect Ratio (`> 0.55`) tracking casual yawns silently, surfacing gentle HUD nudges, and firing audio warnings on high-frequency fatigue spikes.
- **3D Head Pose & Gaze Solver**: `cv2.solvePnP` 6-point facial geometry estimating **Yaw**, **Pitch**, and **Roll** to detect when you look away from your screen.
- **Ergonomic Posture Calibration**: 3-second MediaPipe Pose baseline capture at session start to detect forward screen crowding and shoulder slouching.
- **Phone Distraction Detection**: Local **YOLOv8n** (`yolov8n.pt`) inference with live bounding-box overlays when a cell phone enters the frame.

### 🎙️ Dual Audio Engine & Custom Soundboard
- **Professional Voice Mode**: Offline, non-blocking `pyttsx3` text-to-speech with priority queuing and personalized alerts using your name.
- **Fun Audio Mode**: Built-in `pygame.mixer` soundboard supporting custom `.mp3` / `.wav` uploads, live previews, and per-alert sound mapping.
- **Priority Arbiter & Cooldowns**: Prevents alert spamming with per-event cooldown timers and severity-based priority overrides.

### 🧘 Deep Focus Mode, Analytics & AI Coach
- **Silent Focus Mode**: Suppresses distracting HUD banners and audio alerts during deep work while silently logging telemetry for your end-of-session report.
- **Live Focus Score Ring (0–100%)**: Real-time composite score weighted across drowsiness, phone usage, looking away, posture, and yawns.
- **Pomodoro & Consistency Tracking**: Configurable study/short-break/long-break blocks, daily study-hour goal progress bar, and multi-day streak tracking.
- **History & Visual Analytics**: 7-day study bar charts, 30-day activity heatmap, all-time personal stats, and session logs backed by SQLite (`data/study_monitor.db`).
- **Gemini AI Study Coach & Exports**: Generates 3 actionable, data-driven coaching tips via **Gemini 1.5 Flash**, plus one-click **PDF** (`reportlab`) and **CSV** exports.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    Cam["Webcam Stream (OpenCV)"] --> Loop["WebcamPanel Capture Loop (~15 FPS)"]

    subgraph Vision["Local AI Vision Pipeline"]
        Loop --> FM["Face Mesh (CVZone / MediaPipe)"]
        FM --> EAR["Drowsiness (EAR)"]
        FM --> MAR["Yawn Frequency (MAR)"]
        FM --> PnP["3D Head Pose (cv2.solvePnP)"]
        Loop --> Pose["Posture Baseline & Slouch (MediaPipe Pose)"]
        Loop --> YOLO["Phone Detection (Ultralytics YOLOv8n)"]
    end

    subgraph Engine["Core Engine & UI"]
        EAR & MAR & PnP & Pose & YOLO --> Score["FocusScoreTracker (0–100%)"]
        EAR & MAR & PnP & Pose & YOLO --> Arbiter["AlarmManager (Priority & Cooldowns)"]
        Arbiter -- "Voice Mode" --> TTS["Offline TTS (pyttsx3)"]
        Arbiter -- "Fun Mode" --> MP3["Soundboard (pygame.mixer)"]
        Score --> UI["Dashboard / StatsPanel / HUD"]
    end

    subgraph Data["Persistence, Reports & Coaching"]
        Score --> DB[("SQLite (study_monitor.db)")]
        DB --> History["7-Day Chart & 30-Day Heatmap"]
        DB --> Reports["PDF / CSV Reports"]
        DB --> Coach["Gemini 1.5 Flash AI Coach"]
    end
```

---

## 🚀 Quick Start

### 1. Prerequisites
- **Python 3.10+** (3.10 or 3.11 recommended)
- A working **webcam**
- *(Optional)* A free Google Gemini API key from [Google AI Studio](https://aistudio.google.com/) for post-session AI coaching

### 2. Installation
```bash
git clone https://github.com/Satyam810/Smart_Study_Monitor.git
cd Smart_Study_Monitor

# Create and activate a virtual environment (recommended)
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Launch the Application
```bash
python main.py
```
On first launch, the **Onboarding Wizard** will ask for your name, daily study-hour goal, and preferred alert mode. You can update all settings anytime from the **⚙ Settings** and **🎵 Audio** buttons in the top bar.

---

## ⚙️ Configuration & Tuning

Default constants live in [`config.py`](config.py) and user-customized preferences are saved locally in `data/user_config.json`:

| Parameter | Default | Description |
| :--- | :--- | :--- |
| `EAR_THRESHOLD` | `11.0` | Eye closure threshold (`100 × eye_height / face_width`) |
| `SLEEP_FRAMES_SOFT` / `HARD` | `15` / `45` | Consecutive closed-eye frames for soft/hard drowsiness alerts |
| `MAR_THRESHOLD` | `0.55` | Inner-lip Mouth Aspect Ratio threshold for yawn detection |
| `PHONE_CONFIDENCE` | `0.50` | Minimum YOLOv8 confidence for cell phone detection |
| `HEAD_YAW_LIMIT` / `PITCH_LIMIT` | `30.0°` / `25.0°` | Head rotation limits before triggering `looking_away` |
| `POSTURE_LEAN_RATIO` / `SLOUCH_PX` | `1.4×` / `30px` | Forward lean and shoulder-drop thresholds after 3s calibration |
| `DEFAULT_STUDY_MIN` | `25` min | Default Pomodoro study block duration |

---

## 📂 Project Structure

```text
Smart_Study_Monitor/
├── main.py                      # GUI entry point & lifecycle manager
├── config.py                    # Central thresholds, paths & constants
├── requirements.txt             # Python dependencies
├── app.py                       # Legacy standalone OpenCV prototype
├── detectors/                   # Computer vision detection modules
│   ├── drowsiness.py            # EAR drowsiness detector
│   ├── yawn.py                  # Frequency-aware MAR yawn detector
│   ├── head_pose.py             # 3D solvePnP head orientation solver
│   ├── posture.py               # MediaPipe Pose calibration & slouch detector
│   └── phone.py                 # YOLOv8n cell phone detector
├── analytics/                   # Telemetry, scoring & reporting
│   ├── session.py               # Thread-safe SQLite session & frame logger
│   ├── focus_score.py           # Time-weighted composite focus score engine
│   ├── consistency.py           # Streaks, daily goals & milestone checks
│   ├── llm_coach.py             # Gemini 1.5 Flash coaching client
│   └── report_generator.py      # ReportLab PDF & CSV exporters
├── audio/                       # Dual-mode audio subsystem
│   ├── alarm_manager.py         # Priority & cooldown sound arbiter
│   ├── tts_engine.py            # Background PriorityQueue pyttsx3 engine
│   └── library/                 # Default & user-uploaded MP3/WAV alerts
├── ui/                          # CustomTkinter dark-mode interface
│   ├── dashboard.py             # Master window, session & Pomodoro orchestrator
│   ├── webcam_panel.py          # 15 FPS capture thread & OpenCV HUD
│   ├── stats_panel.py           # Focus score ring, timer & event counters
│   ├── controls_panel.py        # Session controls, Focus Mode & audio toggle
│   ├── onboarding.py            # 3-step first-run setup wizard
│   ├── settings_panel.py        # Tabbed settings (Profile, Timer, Detection, AI)
│   ├── audio_manager_panel.py   # Soundboard & per-alert mapping dialog
│   ├── history_panel.py         # Weekly chart, 30-day heatmap & session log
│   ├── focus_report.py          # Full-screen Focus Mode summary & PDF export
│   └── themes.py                # Dark neon color palette & typography
├── utils/                       # Camera, rotating logger & input validators
├── assets/                      # Curated motivational quotes
└── tests/                       # Unit tests (unittest)
```

---

## 🧪 Running Tests

Run the unit test suite:
```bash
python -m unittest discover -s tests -v
```

---

## 🔒 Privacy & Local-First Design
- **100% Local Vision Processing**: Face mesh, pose estimation, and YOLOv8 phone detection run locally on your machine—no video or images are ever uploaded.
- **Local Storage**: Session telemetry (`data/study_monitor.db`), logs (`data/logs/`), and your Gemini API key (`data/user_config.json`) stay strictly on your device and are excluded from Git via `.gitignore`.

---

## 📜 License
Licensed under the **MIT License**.
