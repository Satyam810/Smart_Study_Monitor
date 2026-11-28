"""
ui/dashboard.py - Main application dashboard window.
Orchestrates all panels, session lifecycle, and detector callbacks.
"""
import time
import threading
import logging
from pathlib import Path
from typing import Optional
import customtkinter as ctk

from ui.themes import (
    COLOR_BG_DARK, COLOR_BG_PANEL, COLOR_ACCENT,
    COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY, COLOR_SUCCESS,
    COLOR_FOCUS_MODE_IND,
    FONT_TITLE, FONT_SMALL
)
from ui.webcam_panel import WebcamPanel, DetectionResult
from ui.stats_panel import StatsPanel
from ui.controls_panel import ControlsPanel

logger = logging.getLogger(__name__)


class Dashboard(ctk.CTkFrame):
    """
    Master frame that wires together:
    - WebcamPanel (left): live feed + all detectors
    - StatsPanel (right): metrics, timer, score
    - ControlsPanel (bottom): session controls
    - SessionManager: data recording
    - AlarmManager: audio alerts
    - FocusScoreTracker: real-time scoring
    - ConsistencyTracker: streak + goal progress
    """

    def __init__(self, parent, session_manager, alarm_manager,
                 user_config: dict, **kwargs):
        super().__init__(parent, fg_color=COLOR_BG_DARK, **kwargs)
        self._session_manager = session_manager
        self._alarm_manager = alarm_manager
        self._user_config = user_config
        self._session_id: Optional[str] = None
        self._session_active = False
        self._paused = False
        self._focus_mode = False
        self._session_start_time: Optional[float] = None
        self._elapsed_s: float = 0.0
        self._pause_start: Optional[float] = None

        # Pomodoro state
        self._pomo_block = 1
        self._pomo_study_s = user_config.get('study_minutes', 25) * 60
        self._pomo_short_s = user_config.get('short_break_minutes', 5) * 60
        self._pomo_long_s  = user_config.get('long_break_minutes', 15) * 60
        self._pomo_before_long = user_config.get('sessions_before_long', 4)
        self._pomo_is_break = False
        self._pomo_is_long_break = False
        self._pomo_block_start: Optional[float] = None
        self._timer_thread: Optional[threading.Thread] = None
        self._timer_running = False

        # Trackers & AI Coach
        from analytics.focus_score import FocusScoreTracker
        from analytics.consistency import ConsistencyTracker
        from analytics.llm_coach import LLMCoach
        self._focus_tracker = FocusScoreTracker()
        self._consistency = ConsistencyTracker(session_manager)
        self._llm_coach = LLMCoach()
        if user_config.get('gemini_api_key'):
            self._llm_coach.configure(user_config['gemini_api_key'])

        # Event counters
        self._drowsy_events = 0
        self._phone_events = 0
        self._away_events = 0
        self._posture_events = 0
        self._prev_phone = False
        self._prev_away = False
        self._prev_posture_ok = True
        self._last_log_s = -1.0

        self._build()
        self._load_streak_and_goal()

    # ─── Layout ───────────────────────────────────────────────────────────────

    def _build(self):
        # Top header bar
        header = ctk.CTkFrame(self, fg_color=COLOR_BG_PANEL,
                              corner_radius=0, height=48)
        header.pack(fill='x', side='top')
        header.pack_propagate(False)
        ctk.CTkLabel(header, text='🎓 Smart Study Monitor',
                     font=FONT_TITLE, text_color=COLOR_ACCENT).pack(
            side='left', padx=20, pady=8)
        self._user_label = ctk.CTkLabel(
            header,
            text=f"👤 {self._user_config.get('user_name', 'Friend')}",
            font=FONT_SMALL, text_color=COLOR_TEXT_SECONDARY
        )
        self._user_label.pack(side='right', padx=16)

        # Settings + Audio Manager buttons in header
        ctk.CTkButton(header, text='⚙ Settings', width=90,
                      fg_color='transparent', hover_color=COLOR_BG_DARK,
                      font=FONT_SMALL, text_color=COLOR_TEXT_SECONDARY,
                      command=self._open_settings).pack(side='right', padx=4)
        ctk.CTkButton(header, text='🎵 Audio', width=80,
                      fg_color='transparent', hover_color=COLOR_BG_DARK,
                      font=FONT_SMALL, text_color=COLOR_TEXT_SECONDARY,
                      command=self._open_audio_manager).pack(side='right', padx=4)
        ctk.CTkButton(header, text='📊 History', width=90,
                      fg_color='transparent', hover_color=COLOR_BG_DARK,
                      font=FONT_SMALL, text_color=COLOR_TEXT_SECONDARY,
                      command=self._open_history).pack(side='right', padx=4)

        # Main content area
        content = ctk.CTkFrame(self, fg_color='transparent')
        content.pack(fill='both', expand=True)

        # Webcam panel (left, takes most space)
        self._webcam = WebcamPanel(
            content,
            on_result_callback=self._on_detection_result,
            user_config=self._user_config,
        )
        self._webcam.pack(side='left', fill='both', expand=True, padx=(10, 4), pady=10)

        # Stats panel (right sidebar)
        self._stats = StatsPanel(content, width=280)
        self._stats.pack(side='right', fill='y', padx=(4, 10), pady=10)
        self._stats.pack_propagate(False)

        # Controls panel (bottom)
        self._controls = ControlsPanel(
            self,
            on_start=self.start_session,
            on_pause=self.toggle_pause,
            on_stop=self.stop_session,
            on_focus_mode=self.toggle_focus_mode,
            on_break=self.take_break,
            on_audio_mode_change=self._on_audio_mode_change,
        )
        self._controls.pack(fill='x', side='bottom', ipady=4)
        self._controls.set_audio_mode(self._user_config.get('audio_mode', 'tts'))

    # ─── Session Lifecycle ─────────────────────────────────────────────────────

    def start_session(self):
        if self._session_active:
            return
        logger.info('Starting study session')
        self._session_active = True
        self._paused = False
        self._focus_mode = False
        self._session_start_time = time.monotonic()
        self._elapsed_s = 0.0
        self._drowsy_events = self._phone_events = 0
        self._away_events = self._posture_events = 0
        self._prev_phone = False
        self._prev_away = False
        self._prev_posture_ok = True
        self._last_log_s = -1.0
        self._focus_tracker.reset()

        user = self._user_config.get('user_name', 'Friend')
        self._session_id = self._session_manager.start_session(
            user_name=user, is_focus_mode=False
        )

        self._webcam.start()
        self._controls.set_session_active(True)
        self._controls.set_focus_mode(False)
        self._stats.reset()
        self._stats.set_focus_mode(False)
        self._controls.set_status('CALIBRATING', COLOR_ACCENT)

        # Start timer thread
        self._timer_running = True
        self._pomo_block = 1
        self._pomo_is_break = False
        self._pomo_is_long_break = False
        self._pomo_block_start = time.monotonic()
        self._timer_thread = threading.Thread(
            target=self._timer_loop, daemon=True, name='timer-thread')
        self._timer_thread.start()

        self._alarm_manager.trigger('session_start', force=True)

    def stop_session(self):
        if not self._session_active:
            return
        logger.info('Stopping study session')
        self._session_active = False
        self._timer_running = False
        self._webcam.stop()
        self._controls.set_session_active(False)
        self._controls.set_status('STOPPED')
        self._stats.set_focus_mode(False)

        if self._session_id:
            summary = self._session_manager.end_session(self._session_id)
            if self._focus_mode:
                if summary is not None:
                    summary['streak'] = self._consistency.get_streak()
                    history = self._session_manager.get_history(days=30)
                    prev = [h for h in history if h.get('session_id') != self._session_id]
                    summary['last_session_score'] = (
                        prev[0].get('focus_score_avg') if prev else None
                    )
                self._show_focus_mode_report(summary or {})

        self._focus_mode = False
        self._alarm_manager.trigger('session_end', force=True)

    def toggle_pause(self):
        if not self._session_active:
            return
        self._paused = not self._paused
        self._webcam.pause(self._paused)
        self._controls.set_paused(self._paused)
        if self._paused:
            self._pause_start = time.monotonic()
            self._controls.set_status('PAUSED')
        else:
            if self._pause_start:
                self._session_start_time += time.monotonic() - self._pause_start
            self._controls.set_status('FOCUSED', COLOR_SUCCESS)

    def toggle_focus_mode(self):
        if not self._session_active:
            return
        self._focus_mode = not self._focus_mode
        self._webcam.set_focus_mode(self._focus_mode)
        self._controls.set_focus_mode(self._focus_mode)
        self._stats.set_focus_mode(self._focus_mode)
        key = 'focus_mode_on' if self._focus_mode else 'focus_mode_off'
        self._alarm_manager.trigger(key, force=True)
        logger.info(f'Focus mode: {self._focus_mode}')

    def take_break(self):
        """Manual break trigger."""
        self._pomo_is_break = True
        self._pomo_block_start = time.monotonic()
        self._alarm_manager.trigger('break_time', force=True)
        self._controls.set_break_active(True)
        self._controls.set_status('BREAK TIME', COLOR_SUCCESS)

    def initialize_with_config(self, config: dict):
        """Called after onboarding completes."""
        self._user_config = config
        self._alarm_manager.set_user_name(config.get('user_name', 'Friend'))
        self._alarm_manager.set_mode(config.get('audio_mode', 'tts'))
        self._user_label.configure(
            text=f"👤 {config.get('user_name', 'Friend')}")
        self._controls.set_audio_mode(config.get('audio_mode', 'tts'))
        self._pomo_study_s = config.get('study_minutes', 25) * 60
        self._pomo_short_s = config.get('short_break_minutes', 5) * 60
        self._pomo_long_s  = config.get('long_break_minutes', 15) * 60
        self._pomo_before_long = config.get('sessions_before_long', 4)
        self._llm_coach.configure(config.get('gemini_api_key', ''))
        self._webcam.apply_config(config)

    # ─── Detection Callback (called every frame from WebcamPanel) ──────────────

    def _on_detection_result(self, r: DetectionResult):
        if not self._session_active or self._paused:
            return

        elapsed = self._elapsed_s

        # Fire alarms (skip in focus mode)
        if not self._focus_mode:
            for alert_key in r.alerts_to_fire:
                self._alarm_manager.trigger(alert_key)

        # Count events (rising edge only)
        if r.is_drowsy:
            self._drowsy_events += 1
        if r.phone_detected and not self._prev_phone:
            self._phone_events += 1
        self._prev_phone = r.phone_detected
        if r.is_looking_away and not self._prev_away:
            self._away_events += 1
        self._prev_away = r.is_looking_away
        if not r.posture_ok and r.posture_calibrated and self._prev_posture_ok:
            self._posture_events += 1
        self._prev_posture_ok = r.posture_ok

        # Update focus score
        score = self._focus_tracker.update(
            is_drowsy=r.is_drowsy,
            phone_detected=r.phone_detected,
            is_looking_away=r.is_looking_away,
            posture_ok=r.posture_ok,
            yawn_count=r.yawn_count,
            elapsed_s=elapsed
        )

        # Check focus score milestone for alert
        from config import FOCUS_SCORE_OK
        if score < FOCUS_SCORE_OK and not self._focus_mode:
            self._alarm_manager.trigger('focus_drop')

        # Check study time milestone
        milestone = self._consistency.check_milestone(elapsed, score)
        if milestone and not self._focus_mode:
            key = 'milestone_60' if elapsed >= 3600 else 'milestone_25'
            self._alarm_manager.trigger(key, force=True)

        # Update UI
        self._stats.update_focus_score(score)
        self._stats.update_events(
            self._drowsy_events, self._phone_events,
            r.yawn_count, self._away_events, self._posture_events
        )
        if self._focus_mode:
            self._controls.set_status('FOCUS MODE (SILENT)', COLOR_FOCUS_MODE_IND)
        else:
            self._controls.set_status(r.status, r.status_color)

        # Log frame to DB (~1 Hz)
        if self._session_id and (elapsed - self._last_log_s >= 1.0 or r.alerts_to_fire):
            self._last_log_s = elapsed
            from analytics.session import FrameData
            fd = FrameData(
                timestamp=time.strftime('%Y-%m-%dT%H:%M:%S'),
                elapsed_s=elapsed,
                focus_score=score,
                ear_ratio=r.ear_ratio,
                is_drowsy=r.is_drowsy,
                is_yawning=r.is_yawning,
                yawn_count=r.yawn_count,
                head_yaw=r.head_yaw,
                head_pitch=r.head_pitch,
                is_looking_away=r.is_looking_away,
                phone_detected=r.phone_detected,
                posture_ok=r.posture_ok,
                alert_fired=','.join(r.alerts_to_fire) if r.alerts_to_fire else '',
                is_focus_mode=r.focus_mode
            )
            self._session_manager.log_frame(self._session_id, fd)

    # ─── Timer Loop (background thread) ───────────────────────────────────────

    def _timer_loop(self):
        while self._timer_running:
            if not self._paused and self._session_start_time:
                self._elapsed_s = time.monotonic() - self._session_start_time
            # Update stats panel timer
            self.after(0, lambda e=self._elapsed_s: self._stats.update_timer(e))
            # Update goal progress
            today_h = self._consistency.get_today_hours()
            goal_h = self._user_config.get('daily_goal_hours', 4.0)
            prog = today_h / max(goal_h, 0.01)
            self.after(0, lambda p=prog, t=today_h, g=goal_h:
                        self._stats.update_goal_progress(p, t, g))
            # Pomodoro countdown
            if self._pomo_block_start:
                elapsed_in_block = time.monotonic() - self._pomo_block_start
                if self._pomo_is_break:
                    block_s = self._pomo_long_s if self._pomo_is_long_break else self._pomo_short_s
                else:
                    block_s = self._pomo_study_s
                remaining = max(0.0, block_s - elapsed_in_block)
                self.after(0, lambda b=self._pomo_block, r=remaining, br=self._pomo_is_break:
                            self._stats.update_pomodoro(b, r, br))
                if remaining == 0:
                    self._advance_pomodoro()
            time.sleep(1.0)

    def _advance_pomodoro(self):
        """Called when a pomodoro block ends."""
        if self._pomo_is_break:
            self._pomo_is_break = False
            self._pomo_is_long_break = False
            self._pomo_block += 1
            self._controls.set_break_active(False)
        else:
            self._pomo_is_break = True
            self._pomo_is_long_break = (self._pomo_block % self._pomo_before_long == 0)
            self.after(0, lambda: self._alarm_manager.trigger('break_time', force=True))
            self.after(0, lambda: self._controls.set_break_active(True))
        self._pomo_block_start = time.monotonic()

    # ─── Utility ──────────────────────────────────────────────────────────────

    def _load_streak_and_goal(self):
        try:
            streak = self._consistency.get_streak()
            self._stats.update_streak(streak)
        except Exception as e:
            logger.debug(f'Streak load error: {e}')

    def _on_audio_mode_change(self, mode: str):
        self._alarm_manager.set_mode(mode)
        self._user_config['audio_mode'] = mode
        from ui.onboarding import save_user_config
        from config import USER_CONFIG_PATH
        save_user_config(USER_CONFIG_PATH, self._user_config)

    def _show_focus_mode_report(self, summary: dict):
        """Show full-screen focus mode end report."""
        try:
            from ui.focus_report import FocusReportWindow
            FocusReportWindow(self, summary=summary,
                              user_name=self._user_config.get('user_name', 'Friend'),
                              session_manager=self._session_manager,
                              llm_coach=self._llm_coach)
        except Exception as e:
            logger.warning(f'Could not show focus report: {e}')

    def _open_settings(self):
        try:
            from ui.settings_panel import SettingsWindow
            win = SettingsWindow(self, user_config=self._user_config,
                                 on_save=self._apply_settings)
            win.grab_set()
        except Exception as e:
            logger.error(f'Settings open error: {e}')

    def _open_audio_manager(self):
        try:
            from ui.audio_manager_panel import AudioManagerWindow
            win = AudioManagerWindow(self, alarm_manager=self._alarm_manager,
                                     user_config=self._user_config)
            win.grab_set()
        except Exception as e:
            logger.error(f'Audio manager open error: {e}')

    def _open_history(self):
        try:
            from ui.history_panel import HistoryWindow
            win = HistoryWindow(self, session_manager=self._session_manager)
            win.grab_set()
        except Exception as e:
            logger.error(f'History open error: {e}')

    def _apply_settings(self, new_config: dict):
        self._user_config.update(new_config)
        self._alarm_manager.set_user_name(new_config.get('user_name', 'Friend'))
        self._alarm_manager.set_volume(new_config.get('tts_volume', 0.9))
        self._pomo_study_s = new_config.get('study_minutes', 25) * 60
        self._pomo_short_s = new_config.get('short_break_minutes', 5) * 60
        self._pomo_long_s  = new_config.get('long_break_minutes', 15) * 60
        self._pomo_before_long = new_config.get('sessions_before_long', 4)
        self._llm_coach.configure(new_config.get('gemini_api_key', ''))
        self._webcam.apply_config(self._user_config)
        from ui.onboarding import save_user_config
        from config import USER_CONFIG_PATH
        save_user_config(USER_CONFIG_PATH, self._user_config)
        logger.info('Settings applied')
