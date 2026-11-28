# Smart Study Monitor

Smart Study Monitor is a **local desktop application** (not a web app) built with Python, OpenCV, MediaPipe, YOLOv8, and CustomTkinter. It runs directly on your machine using your webcam to monitor focus, drowsiness, posture, head orientation, and phone distractions in real time—without uploading any video to external servers.

## What It Does

- **Drowsiness Detection**: Tracks Eye Aspect Ratio (EAR) with soft and hard closed-eye thresholds.
- **Yawn Tracking**: Monitors Mouth Aspect Ratio (MAR) and escalates from silent logging to HUD/audio reminders when yawns spike.
- **Head Pose**: Uses 3D `solvePnP` yaw/pitch estimation to detect when you look away from the screen.
- **Posture Calibration**: Captures a 3-second baseline at session start via MediaPipe Pose to flag forward lean and slouching.
- **Phone Detection**: Runs YOLOv8n (`yolov8n.pt`) locally to detect cell phones in frame.
- **Dual Audio Alerts**: Switch between offline `pyttsx3` voice alerts (personalized with your name) and custom `.mp3` / `.wav` soundboard files via `pygame`.
- **Session Analytics**: Logs sessions to a local SQLite database (`data/study_monitor.db`), tracks streaks and daily goals, and exports PDF/CSV reports.

## Local Installation

### Prerequisites
- **Python 3.10 or 3.11** (recommended)
- A working **webcam** and speakers/headphones
- **Git LFS** (optional, for pulling `yolov8n.pt`; if not installed, Ultralytics will auto-download it on first run)

### Steps
```bash
git clone https://github.com/Satyam810/Smart_Study_Monitor.git
cd Smart_Study_Monitor

# Create and activate a virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows (PowerShell / CMD)
# source .venv/bin/activate   # macOS / Linux

# Install dependencies
pip install -r requirements.txt

# Run the application
python main.py
```

## How to Use

1. **First-Run Setup**: On the first launch, the onboarding wizard asks for your name, daily study goal (hours), and default alert mode (**Professional Voice** or **Fun Audio**).
2. **Start Monitoring**: Click **START** in the bottom bar. Sit upright facing the camera for the first **3 seconds** so posture calibration can lock in your baseline.
3. **Session Controls**:
   - **PAUSE / RESUME**: Temporarily pause webcam detection and the session timer.
   - **FOCUS MODE**: Hides on-screen alert banners and mutes audio alerts while still recording telemetry for an end-of-session summary report.
   - **BREAK**: Starts a Pomodoro break timer manually (or wait for automatic study/break transitions).
   - **Audio Toggle**: Switch between **Voice** (TTS) and **Fun** (custom MP3/WAV) anytime.
4. **Top Bar Panels**:
   - **History**: View 7-day study bar charts, a 30-day activity heatmap, all-time stats, and past sessions.
   - **Audio**: Upload `.mp3`/`.wav` files and assign them to specific alerts for Fun Audio mode.
   - **Settings**: Update your name, daily goal, volume, Pomodoro durations, detector thresholds, or add a free **Gemini API key** (stored locally in `data/user_config.json`) to enable post-session AI coaching tips.

## Configuration

Default thresholds and timers are defined in [`config.py`](config.py):

- `EAR_THRESHOLD` (`11.0`) — eye-closure threshold (`100 * eye_height / face_width`)
- `MAR_THRESHOLD` (`0.55`) — yawn detection threshold
- `PHONE_CONFIDENCE` (`0.50`) — minimum YOLOv8 confidence for phone alerts
- `HEAD_YAW_LIMIT` / `HEAD_PITCH_LIMIT` (`30.0°` / `25.0°`) — looking-away angle limits
- `DEFAULT_STUDY_MIN` (`25`) — default Pomodoro study block in minutes

## Project Structure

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
