"""
ui/stats_panel.py - Real-time statistics display panel.
"""
import logging
import tkinter as tk
import customtkinter as ctk
from ui.themes import (
    COLOR_BG_PANEL, COLOR_BG_WIDGET, COLOR_BG_DARK,
    COLOR_ACCENT, COLOR_SUCCESS, COLOR_WARNING, COLOR_DANGER, COLOR_ORANGE,
    COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY, COLOR_TEXT_MUTED,
    COLOR_FOCUS_MODE_IND, COLOR_BORDER,
    FONT_TITLE, FONT_SUBTITLE, FONT_BODY, FONT_BODY_BOLD,
    FONT_SMALL, FONT_TINY, FONT_SCORE_RING, FONT_TIMER,
    get_focus_color
)

logger = logging.getLogger(__name__)

class StatsPanel(ctk.CTkFrame):
    """
    Right-side panel showing:
    - Focus score ring (animated canvas)
    - Session timer
    - Pomodoro block info
    - Event counters (drowsy, phone, yawns, away, posture)
    - Daily goal progress bar
    - Streak badge
    - Mode indicator
    """

    RING_SIZE = 140
    RING_WIDTH = 14

    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color=COLOR_BG_PANEL, corner_radius=12, **kwargs)
        self._score = 0.0
        self._build()

    def _build(self):
        # -- Mode indicator --
        self._mode_label = ctk.CTkLabel(self, text='NORMAL MODE',
                                        font=FONT_SMALL,
                                        text_color=COLOR_TEXT_MUTED)
        self._mode_label.pack(pady=(12, 2))

        # -- Focus Score Ring --
        ring_frame = ctk.CTkFrame(self, fg_color='transparent')
        ring_frame.pack(pady=(4, 0))
        self._canvas = tk.Canvas(ring_frame,
                                  width=self.RING_SIZE, height=self.RING_SIZE,
                                  bg=COLOR_BG_PANEL, highlightthickness=0)
        self._canvas.pack()
        self._draw_ring(0.0, COLOR_DANGER)

        # -- Score label subtitle --
        ctk.CTkLabel(self, text='Focus Score', font=FONT_SMALL,
                     text_color=COLOR_TEXT_SECONDARY).pack(pady=(2, 8))

        sep = ctk.CTkFrame(self, height=1, fg_color=COLOR_BORDER)
        sep.pack(fill='x', padx=16, pady=4)

        # -- Session Timer --
        timer_frame = ctk.CTkFrame(self, fg_color='transparent')
        timer_frame.pack(pady=4)
        ctk.CTkLabel(timer_frame, text='⏱', font=('Segoe UI', 14),
                     text_color=COLOR_TEXT_SECONDARY).pack(side='left', padx=(0,4))
        self._timer_label = ctk.CTkLabel(timer_frame, text='00:00:00',
                                          font=FONT_TIMER,
                                          text_color=COLOR_ACCENT)
        self._timer_label.pack(side='left')

        # -- Pomodoro info --
        self._pomo_label = ctk.CTkLabel(self, text='🍅 Block 1 of 4 | Break in 25:00',
                                         font=FONT_SMALL, text_color=COLOR_TEXT_SECONDARY)
        self._pomo_label.pack(pady=(2, 6))

        sep2 = ctk.CTkFrame(self, height=1, fg_color=COLOR_BORDER)
        sep2.pack(fill='x', padx=16, pady=4)

        # -- Event Counters --
        counters_frame = ctk.CTkFrame(self, fg_color=COLOR_BG_WIDGET, corner_radius=8)
        counters_frame.pack(fill='x', padx=14, pady=4)

        self._counter_labels = {}
        events = [
            ('drowsy',  '😴', 'Drowsy Events', COLOR_DANGER),
            ('phone',   '📱', 'Phone Events',  COLOR_ORANGE),
            ('yawns',   '😮', 'Yawns',         COLOR_WARNING),
            ('away',    '👀', 'Looked Away',   COLOR_ACCENT),
            ('posture', '🪑', 'Posture',        COLOR_TEXT_SECONDARY),
        ]
        for key, icon, label, color in events:
            row = ctk.CTkFrame(counters_frame, fg_color='transparent')
            row.pack(fill='x', padx=10, pady=2)
            ctk.CTkLabel(row, text=f'{icon} {label}:',
                         font=FONT_SMALL, text_color=COLOR_TEXT_SECONDARY,
                         anchor='w').pack(side='left')
            lbl = ctk.CTkLabel(row, text='0', font=FONT_BODY_BOLD,
                                text_color=color, anchor='e')
            lbl.pack(side='right')
            self._counter_labels[key] = lbl

        sep3 = ctk.CTkFrame(self, height=1, fg_color=COLOR_BORDER)
        sep3.pack(fill='x', padx=16, pady=6)

        # -- Daily Goal Progress --
        goal_frame = ctk.CTkFrame(self, fg_color='transparent')
        goal_frame.pack(fill='x', padx=14, pady=2)
        goal_top = ctk.CTkFrame(goal_frame, fg_color='transparent')
        goal_top.pack(fill='x')
        ctk.CTkLabel(goal_top, text='Daily Goal', font=FONT_SMALL,
                     text_color=COLOR_TEXT_SECONDARY).pack(side='left')
        self._goal_text = ctk.CTkLabel(goal_top, text='0.0 / 4.0 h',
                                        font=FONT_SMALL, text_color=COLOR_ACCENT)
        self._goal_text.pack(side='right')
        self._goal_bar = ctk.CTkProgressBar(goal_frame, height=8,
                                             progress_color=COLOR_ACCENT)
        self._goal_bar.pack(fill='x', pady=(4, 0))
        self._goal_bar.set(0)

        # -- Streak --
        self._streak_label = ctk.CTkLabel(self, text='🔥 0 day streak',
                                           font=FONT_SMALL, text_color=COLOR_TEXT_MUTED)
        self._streak_label.pack(pady=(6, 12))

    # -- RING DRAWING --
    def _draw_ring(self, score: float, color: str):
        self._canvas.delete('all')
        s = self.RING_SIZE
        w = self.RING_WIDTH
        pad = w + 4

        # Background ring
        self._canvas.create_arc(pad, pad, s - pad, s - pad,
                                  start=90, extent=360,
                                  outline=COLOR_BG_WIDGET, width=w, style='arc')
        # Score arc
        extent = (score / 100.0) * 360
        if extent > 0:
            self._canvas.create_arc(pad, pad, s - pad, s - pad,
                                      start=90, extent=-extent,
                                      outline=color, width=w, style='arc')
        # Score text in center
        cx, cy = s // 2, s // 2
        self._canvas.create_text(cx, cy,
                                   text=f'{int(score)}%',
                                   fill=color,
                                   font=FONT_SCORE_RING)

    # -- PUBLIC UPDATE METHODS --
    def update_focus_score(self, score: float):
        self._score = score
        color = get_focus_color(score)
        self._draw_ring(score, color)

    def update_timer(self, elapsed_s: float):
        h = int(elapsed_s // 3600)
        m = int((elapsed_s % 3600) // 60)
        s = int(elapsed_s % 60)
        self._timer_label.configure(text=f'{h:02d}:{m:02d}:{s:02d}')

    def update_pomodoro(self, block_num: int, remaining_s: float, is_break: bool):
        rm = int(remaining_s // 60)
        rs = int(remaining_s % 60)
        phase = 'Study' if is_break else 'Break'
        self._pomo_label.configure(
            text=f'🍅 Block {block_num} | {phase} in {rm:02d}:{rs:02d}'
        )

    def update_events(self, drowsy: int, phone: int, yawns: int,
                       away: int, posture: int):
        self._counter_labels['drowsy'].configure(text=str(drowsy))
        self._counter_labels['phone'].configure(text=str(phone))
        self._counter_labels['yawns'].configure(text=str(yawns))
        self._counter_labels['away'].configure(text=str(away))
        self._counter_labels['posture'].configure(text=str(posture))

    def update_goal_progress(self, progress: float,
                              today_hours: float, goal_hours: float):
        self._goal_bar.set(min(progress, 1.0))
        self._goal_text.configure(text=f'{today_hours:.1f} / {goal_hours:.1f} h')
        color = COLOR_SUCCESS if progress >= 1.0 else COLOR_ACCENT
        self._goal_bar.configure(progress_color=color)

    def update_streak(self, streak_days: int):
        if streak_days == 0:
            self._streak_label.configure(text='Start your streak today! 💪',
                                          text_color=COLOR_TEXT_MUTED)
        else:
            self._streak_label.configure(
                text=f'🔥 {streak_days} day streak!',
                text_color=COLOR_WARNING if streak_days >= 7 else COLOR_ACCENT
            )

    def set_focus_mode(self, active: bool):
        if active:
            self._mode_label.configure(text='🔴 FOCUS MODE ACTIVE',
                                        text_color=COLOR_FOCUS_MODE_IND)
        else:
            self._mode_label.configure(text='NORMAL MODE',
                                        text_color=COLOR_TEXT_MUTED)

    def reset(self):
        self.update_focus_score(0.0)
        self.update_timer(0)
        self.update_events(0, 0, 0, 0, 0)
        self.update_goal_progress(0, 0, 4)
        self.set_focus_mode(False)
        self._pomo_label.configure(text='🍅 Block 1 of 4 | Break in 25:00')
