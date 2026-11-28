"""
ui/controls_panel.py - Session controls and status bar.
"""
import logging
from typing import Callable
import customtkinter as ctk
from ui.themes import (
    COLOR_BG_PANEL, COLOR_BG_WIDGET, COLOR_BG_DARK,
    COLOR_ACCENT, COLOR_ACCENT2, COLOR_SUCCESS, COLOR_DANGER, COLOR_WARNING, COLOR_ORANGE,
    COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY, COLOR_TEXT_MUTED,
    COLOR_FOCUS_MODE_IND, COLOR_BORDER,
    FONT_BODY, FONT_BODY_BOLD, FONT_SMALL, FONT_SUBTITLE
)

logger = logging.getLogger(__name__)

STATUS_COLORS = {
    'FOCUSED':     COLOR_SUCCESS,
    'DROWSY':      COLOR_DANGER,
    'PHONE ALERT': COLOR_ORANGE,
    'YAWNING':     COLOR_WARNING,
    'LOOKING AWAY': COLOR_WARNING,
    'BAD POSTURE': COLOR_WARNING,
    'FACE ABSENT': COLOR_DANGER,
    'PAUSED':      COLOR_TEXT_MUTED,
    'STOPPED':     COLOR_TEXT_MUTED,
    'CALIBRATING': COLOR_ACCENT,
    'FOCUS MODE':  COLOR_FOCUS_MODE_IND,
}

class ControlsPanel(ctk.CTkFrame):
    """
    Bottom bar containing:
    - Session buttons: START / PAUSE / STOP / FOCUS MODE / TAKE BREAK
    - Audio mode toggle switch
    - Status indicator pill
    """

    def __init__(self, parent,
                 on_start: Callable,
                 on_pause: Callable,
                 on_stop: Callable,
                 on_focus_mode: Callable,
                 on_break: Callable,
                 on_audio_mode_change: Callable,
                 **kwargs):
        super().__init__(parent, fg_color=COLOR_BG_PANEL,
                         corner_radius=0, **kwargs)
        self._on_start = on_start
        self._on_pause = on_pause
        self._on_stop = on_stop
        self._on_focus_mode = on_focus_mode
        self._on_break = on_break
        self._on_audio_mode_change = on_audio_mode_change
        self._focus_mode_active = False
        self._session_active = False
        self._paused = False
        self._audio_mode = ctk.StringVar(value='tts')
        self._build()

    def _build(self):
        # Single row layout
        self.columnconfigure((0, 1, 2, 3, 4, 5, 6), weight=1)

        # --- LEFT: Session Buttons ---
        btn_frame = ctk.CTkFrame(self, fg_color='transparent')
        btn_frame.pack(side='left', padx=16, pady=10)

        self._start_btn = ctk.CTkButton(
            btn_frame, text='▶ START', width=100,
            fg_color=COLOR_SUCCESS, text_color='#000000',
            hover_color='#00c060', font=FONT_BODY_BOLD,
            command=self._on_start
        )
        self._start_btn.pack(side='left', padx=4)

        self._pause_btn = ctk.CTkButton(
            btn_frame, text='⏸ PAUSE', width=100,
            fg_color=COLOR_BG_WIDGET, text_color=COLOR_TEXT_SECONDARY,
            hover_color=COLOR_BG_PANEL, font=FONT_BODY_BOLD,
            state='disabled', command=self._on_pause
        )
        self._pause_btn.pack(side='left', padx=4)

        self._stop_btn = ctk.CTkButton(
            btn_frame, text='⏹ STOP', width=100,
            fg_color=COLOR_BG_WIDGET, text_color=COLOR_TEXT_SECONDARY,
            hover_color=COLOR_BG_PANEL, font=FONT_BODY_BOLD,
            state='disabled', command=self._on_stop
        )
        self._stop_btn.pack(side='left', padx=4)

        self._focus_btn = ctk.CTkButton(
            btn_frame, text='🧘 FOCUS MODE', width=130,
            fg_color=COLOR_ACCENT2, text_color=COLOR_TEXT_PRIMARY,
            hover_color='#6620e0', font=FONT_BODY_BOLD,
            state='disabled', command=self._on_focus_mode
        )
        self._focus_btn.pack(side='left', padx=4)

        self._break_btn = ctk.CTkButton(
            btn_frame, text='☕ BREAK', width=100,
            fg_color=COLOR_BG_WIDGET, text_color=COLOR_TEXT_SECONDARY,
            hover_color=COLOR_BG_PANEL, font=FONT_BODY_BOLD,
            state='disabled', command=self._on_break
        )
        self._break_btn.pack(side='left', padx=4)

        # --- CENTER: Status Pill ---
        center_frame = ctk.CTkFrame(self, fg_color='transparent')
        center_frame.pack(side='left', expand=True)

        self._status_frame = ctk.CTkFrame(center_frame,
                                           fg_color=COLOR_BG_WIDGET,
                                           corner_radius=20)
        self._status_frame.pack(padx=20, pady=8)
        self._status_dot = ctk.CTkLabel(self._status_frame, text='●',
                                         font=('Segoe UI', 12),
                                         text_color=COLOR_TEXT_MUTED)
        self._status_dot.pack(side='left', padx=(12, 4))
        self._status_label = ctk.CTkLabel(self._status_frame, text='Not Started',
                                           font=FONT_BODY_BOLD,
                                           text_color=COLOR_TEXT_MUTED)
        self._status_label.pack(side='left', padx=(0, 14), pady=6)

        # --- RIGHT: Audio Mode Toggle ---
        audio_frame = ctk.CTkFrame(self, fg_color='transparent')
        audio_frame.pack(side='right', padx=16, pady=10)

        ctk.CTkLabel(audio_frame, text='Audio:', font=FONT_SMALL,
                     text_color=COLOR_TEXT_SECONDARY).pack(side='left', padx=(0, 6))

        self._tts_label = ctk.CTkLabel(audio_frame, text='🎙️ Voice',
                                        font=FONT_SMALL, text_color=COLOR_ACCENT)
        self._tts_label.pack(side='left')

        self._mode_toggle = ctk.CTkSwitch(
            audio_frame, text='', width=46,
            onvalue='fun', offvalue='tts',
            variable=self._audio_mode,
            command=self._audio_toggle_changed,
            progress_color=COLOR_ACCENT2
        )
        self._mode_toggle.pack(side='left', padx=4)

        self._fun_label = ctk.CTkLabel(audio_frame, text='🎉 Fun',
                                        font=FONT_SMALL,
                                        text_color=COLOR_TEXT_MUTED)
        self._fun_label.pack(side='left')

    def _audio_toggle_changed(self):
        mode = self._audio_mode.get()
        self._tts_label.configure(
            text_color=COLOR_ACCENT if mode == 'tts' else COLOR_TEXT_MUTED)
        self._fun_label.configure(
            text_color=COLOR_ACCENT2 if mode == 'fun' else COLOR_TEXT_MUTED)
        self._on_audio_mode_change(mode)

    # --- Public methods ---
    def set_session_active(self, active: bool):
        self._session_active = active
        if active:
            self._start_btn.configure(state='disabled',
                                       fg_color=COLOR_BG_WIDGET,
                                       text_color=COLOR_TEXT_MUTED)
            self._pause_btn.configure(state='normal',
                                       fg_color=COLOR_WARNING,
                                       text_color='#000000')
            self._stop_btn.configure(state='normal',
                                      fg_color=COLOR_DANGER,
                                      text_color=COLOR_TEXT_PRIMARY)
            self._focus_btn.configure(state='normal')
            self._break_btn.configure(state='normal')
        else:
            self._start_btn.configure(state='normal',
                                       fg_color=COLOR_SUCCESS,
                                       text_color='#000000')
            self._pause_btn.configure(state='disabled',
                                       fg_color=COLOR_BG_WIDGET,
                                       text_color=COLOR_TEXT_SECONDARY)
            self._stop_btn.configure(state='disabled',
                                      fg_color=COLOR_BG_WIDGET,
                                      text_color=COLOR_TEXT_SECONDARY)
            self._focus_btn.configure(state='disabled')
            self._break_btn.configure(state='disabled')

    def set_paused(self, paused: bool):
        self._paused = paused
        self._pause_btn.configure(
            text='▶ RESUME' if paused else '⏸ PAUSE',
            fg_color=COLOR_SUCCESS if paused else COLOR_WARNING,
            text_color='#000000'
        )

    def set_focus_mode(self, active: bool):
        self._focus_mode_active = active
        if active:
            self._focus_btn.configure(
                text='🔴 EXIT FOCUS', fg_color=COLOR_FOCUS_MODE_IND,
                hover_color='#990000'
            )
        else:
            self._focus_btn.configure(
                text='🧘 FOCUS MODE', fg_color=COLOR_ACCENT2,
                hover_color='#6620e0'
            )

    def set_status(self, status: str, color: str = ''):
        color = color or STATUS_COLORS.get(status, COLOR_TEXT_MUTED)
        self._status_label.configure(text=status, text_color=color)
        self._status_dot.configure(text_color=color)

    def set_audio_mode(self, mode: str):
        self._audio_mode.set(mode)
        self._audio_toggle_changed()

    def set_break_active(self, active: bool):
        self._break_btn.configure(
            text='⏰ END BREAK' if active else '☕ BREAK',
            fg_color=COLOR_SUCCESS if active else COLOR_BG_WIDGET,
            text_color='#000000' if active else COLOR_TEXT_SECONDARY
        )
