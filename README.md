# Smart Study Monitor

A desktop study-monitoring app built with Python, OpenCV, MediaPipe, YOLOv8, and CustomTkinter. It uses your webcam to track focus, drowsiness, posture, head orientation, and phone distractions in real time, logs sessions to SQLite, and provides voice or custom audio alerts.

## Features

- **Vision Detectors**
  - **Drowsiness**: Eye Aspect Ratio (EAR) tracking with soft and hard closed-eye thresholds.
  - **Yawns**: Mouth Aspect Ratio (MAR) counter that escalates from silent logging to HUD/audio alerts on frequent yawning.
  - **Head Pose**: 3D `solvePnP` yaw/pitch estimation to detect looking away from the screen.
  - **Posture**: 3-second MediaPipe Pose calibration at session start to detect forward lean and slouching.
  - **Phone Detection**: Local YOLOv8n (`yolov8n.pt`) detection with bounding-box overlays.
- **Audio Alerts**: Switch between offline `pyttsx3` text-to-speech (personalized with your name) and custom `.mp3` / `.wav` soundboard files via `pygame`.
- **Focus Mode & Pomodoro**: Built-in Pomodoro timer, daily study-hour goal progress, streak tracking, and a silent Focus Mode that hides on-screen alerts until the session ends.
- **Analytics & Exports**: 7-day bar chart, 30-day heatmap, session history (`data/study_monitor.db`), PDF/CSV exports, and optional post-session tips via the Gemini API.

## Setup

Requires **Python 3.10+** and a working webcam.

```bash
git clone https://github.com/Satyam810/Smart_Study_Monitor.git
cd Smart_Study_Monitor

python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS / Linux

pip install -r requirements.txt
python main.py
```

On first launch, an onboarding wizard asks for your name, daily study goal, and alert mode. To enable AI session tips, add a Gemini API key under **Settings -> AI Coach** (stored locally in `data/user_config.json`).

## Configuration

Default thresholds and timers are defined in [`config.py`](config.py) and can be tuned in **Settings**:

- `EAR_THRESHOLD` (`11.0`) — eye-closure threshold (`100 * eye_height / face_width`)
- `MAR_THRESHOLD` (`0.55`) — yawn detection threshold
- `PHONE_CONFIDENCE` (`0.50`) — minimum YOLOv8 confidence for phone alerts
- `HEAD_YAW_LIMIT` / `HEAD_PITCH_LIMIT` (`30.0°` / `25.0°`) — looking-away angle limits
- `DEFAULT_STUDY_MIN` (`25`) — default Pomodoro study block in minutes

## Structure

- `main.py` — application entry point
- `config.py` — default thresholds, paths, and constants
- `detectors/` — drowsiness, yawn, head pose, posture, and phone detectors
- `analytics/` — SQLite session logger, focus score tracker, streaks, Gemini coach, and PDF/CSV exporters
- `audio/` — TTS engine, priority/cooldown alarm manager, and default audio files
- `ui/` — CustomTkinter dashboard, webcam HUD, settings, soundboard, history, and focus report windows
- `utils/` — camera wrapper, rotating logger, and input validators
- `tests/` — unit tests

## Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT
