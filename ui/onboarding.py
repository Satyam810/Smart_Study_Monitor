"""
ui/onboarding.py - First-run onboarding wizard for Smart Study Monitor.
Collects user name, daily goal, and preferred audio mode.
"""
import json
import logging
from pathlib import Path
from typing import Callable, Optional
import customtkinter as ctk
from ui.themes import (
    COLOR_BG_DARK, COLOR_BG_PANEL, COLOR_BG_WIDGET, COLOR_ACCENT,
    COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY, COLOR_TEXT_MUTED,
    COLOR_SUCCESS, COLOR_DANGER,
    FONT_TITLE, FONT_SUBTITLE, FONT_BODY, FONT_SMALL, FONT_BODY_BOLD
)

logger = logging.getLogger(__name__)

DEFAULT_CONFIG = {
    'user_name': 'Friend',
    'daily_goal_hours': 4.0,
    'audio_mode': 'tts',
    'study_minutes': 25,
    'short_break_minutes': 5,
    'long_break_minutes': 15,
    'sessions_before_long': 4,
    'gemini_api_key': '',
    'tts_volume': 0.9,
    'tts_rate': 175,
    'fun_audio_assignments': {},
    'onboarding_complete': False,
}

def load_user_config(path) -> dict:
    try:
        p = Path(path)
        if p.exists():
            with open(p, 'r', encoding='utf-8') as f:
                data = json.load(f)
            # Merge with defaults for any missing keys
            merged = DEFAULT_CONFIG.copy()
            merged.update(data)
            return merged
    except Exception as e:
        logger.warning(f'Could not load user config: {e}')
    return DEFAULT_CONFIG.copy()

def save_user_config(path, config: dict):
    try:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
    except Exception as e:
        logger.error(f'Could not save user config: {e}')

class OnboardingWizard(ctk.CTkToplevel):
    """
    3-step first-run wizard:
      Step 1: Welcome + enter name
      Step 2: Set daily study goal (slider)
      Step 3: Choose default audio mode
    Calls on_complete_callback(config: dict) when done.
    """
    STEPS = 3

    def __init__(self, parent, on_complete_callback: Callable):
        super().__init__(parent)
        self.on_complete = on_complete_callback
        self._config = DEFAULT_CONFIG.copy()
        self._step = 0

        self.title('Welcome to Smart Study Monitor')
        self.geometry('520x420')
        self.resizable(False, False)
        self.configure(fg_color=COLOR_BG_DARK)
        self.grab_set()  # modal

        # Progress dots frame at top
        self._dot_frame = ctk.CTkFrame(self, fg_color='transparent')
        self._dot_frame.pack(pady=(20, 0))
        self._dots = []
        for i in range(self.STEPS):
            d = ctk.CTkLabel(self._dot_frame, text='●', font=('Segoe UI', 14),
                             text_color=COLOR_ACCENT if i == 0 else COLOR_TEXT_SECONDARY)
            d.pack(side='left', padx=4)
            self._dots.append(d)

        # Content frame
        self._content = ctk.CTkFrame(self, fg_color=COLOR_BG_PANEL, corner_radius=16)
        self._content.pack(fill='both', expand=True, padx=30, pady=16)

        # Navigation buttons
        self._btn_frame = ctk.CTkFrame(self, fg_color='transparent')
        self._btn_frame.pack(pady=(0, 20))
        self._back_btn = ctk.CTkButton(self._btn_frame, text='← Back', width=100,
                                       fg_color=COLOR_BG_WIDGET, hover_color=COLOR_BG_PANEL,
                                       command=self._prev_step)
        self._back_btn.pack(side='left', padx=8)
        self._next_btn = ctk.CTkButton(self._btn_frame, text='Next →', width=120,
                                       fg_color=COLOR_ACCENT, text_color='#000000',
                                       hover_color='#00b8e0', command=self._next_step)
        self._next_btn.pack(side='left', padx=8)

        self._render_step()

    def _clear_content(self):
        for w in self._content.winfo_children():
            w.destroy()

    def _update_dots(self):
        for i, d in enumerate(self._dots):
            d.configure(text_color=COLOR_ACCENT if i == self._step else COLOR_TEXT_SECONDARY)

    def _render_step(self):
        self._clear_content()
        self._update_dots()
        if self._step == 0:   self._step_name()
        elif self._step == 1: self._step_goal()
        elif self._step == 2: self._step_audio()
        self._back_btn.configure(state='normal' if self._step > 0 else 'disabled')
        last = self._step == self.STEPS - 1
        self._next_btn.configure(text='Finish ✓' if last else 'Next →',
                                 fg_color=COLOR_SUCCESS if last else COLOR_ACCENT,
                                 text_color='#000000')

    # --- Step 1: Name ---
    def _step_name(self):
        ctk.CTkLabel(self._content, text='👋 Welcome!', font=FONT_TITLE,
                     text_color=COLOR_TEXT_PRIMARY).pack(pady=(24, 4))
        ctk.CTkLabel(self._content, text="Let's personalise your experience.",
                     font=FONT_BODY, text_color=COLOR_TEXT_SECONDARY).pack(pady=(0, 20))
        ctk.CTkLabel(self._content, text='What should I call you?',
                     font=FONT_BODY_BOLD, text_color=COLOR_TEXT_PRIMARY).pack()
        self._name_var = ctk.StringVar(value=self._config.get('user_name', ''))
        e = ctk.CTkEntry(self._content, textvariable=self._name_var, width=280,
                         placeholder_text='Enter your name...',
                         font=FONT_BODY, fg_color=COLOR_BG_WIDGET)
        e.pack(pady=12)
        e.focus()
        ctk.CTkLabel(self._content, text='(Used in voice alerts: "Hey [Name], wake up!")',
                     font=FONT_SMALL, text_color=COLOR_TEXT_MUTED).pack()

    # --- Step 2: Daily Goal ---
    def _step_goal(self):
        ctk.CTkLabel(self._content, text='🎯 Daily Study Goal',
                     font=FONT_TITLE, text_color=COLOR_TEXT_PRIMARY).pack(pady=(24, 4))
        ctk.CTkLabel(self._content, text='How many hours do you want to study each day?',
                     font=FONT_BODY, text_color=COLOR_TEXT_SECONDARY).pack(pady=(0, 16))
        self._goal_var = ctk.DoubleVar(value=self._config.get('daily_goal_hours', 4.0))
        self._goal_label = ctk.CTkLabel(self._content,
                                        text=f"{self._goal_var.get():.1f} hours / day",
                                        font=FONT_SUBTITLE, text_color=COLOR_ACCENT)
        self._goal_label.pack(pady=(0, 8))
        slider = ctk.CTkSlider(self._content, from_=0.5, to=12.0,
                               number_of_steps=23, variable=self._goal_var,
                               command=self._goal_changed, width=280,
                               progress_color=COLOR_ACCENT)
        slider.pack(pady=4)
        ctk.CTkLabel(self._content, text='0.5h                                12h',
                     font=FONT_SMALL, text_color=COLOR_TEXT_MUTED).pack()
        ctk.CTkLabel(self._content,
                     text='This can be changed anytime in Settings.',
                     font=FONT_SMALL, text_color=COLOR_TEXT_MUTED).pack(pady=(12, 0))

    def _goal_changed(self, val):
        self._goal_label.configure(text=f'{val:.1f} hours / day')

    # --- Step 3: Audio Mode ---
    def _step_audio(self):
        ctk.CTkLabel(self._content, text='🔊 Alert Style',
                     font=FONT_TITLE, text_color=COLOR_TEXT_PRIMARY).pack(pady=(24, 4))
        ctk.CTkLabel(self._content,
                     text='How should the app alert you when distracted?',
                     font=FONT_BODY, text_color=COLOR_TEXT_SECONDARY).pack(pady=(0, 16))
        self._audio_var = ctk.StringVar(value=self._config.get('audio_mode', 'tts'))
        r1 = ctk.CTkRadioButton(self._content,
                                text='🎙️  Professional Voice  (calm, motivating TTS)',
                                variable=self._audio_var, value='tts',
                                font=FONT_BODY, text_color=COLOR_TEXT_PRIMARY,
                                fg_color=COLOR_ACCENT)
        r1.pack(anchor='w', padx=40, pady=6)
        r2 = ctk.CTkRadioButton(self._content,
                                text='🎉  Fun Audio  (upload your own MP3s / memes)',
                                variable=self._audio_var, value='fun',
                                font=FONT_BODY, text_color=COLOR_TEXT_PRIMARY,
                                fg_color=COLOR_ACCENT)
        r2.pack(anchor='w', padx=40, pady=6)
        ctk.CTkLabel(self._content,
                     text='You can switch modes anytime with one click.',
                     font=FONT_SMALL, text_color=COLOR_TEXT_MUTED).pack(pady=(12, 0))

    def _validate_current_step(self) -> Optional[str]:
        """Returns error message string or None if valid."""
        if self._step == 0:
            name = self._name_var.get().strip()
            if not name:
                return 'Please enter your name.'
            if len(name) > 30:
                return 'Name must be 30 characters or less.'
        return None

    def _next_step(self):
        error = self._validate_current_step()
        if error:
            # Show error briefly on button
            self._next_btn.configure(text=f'⚠ {error}', fg_color=COLOR_DANGER)
            self.after(2000, self._render_step)
            return
        self._save_step_data()
        if self._step < self.STEPS - 1:
            self._step += 1
            self._render_step()
        else:
            self._finish()

    def _prev_step(self):
        if self._step > 0:
            self._step -= 1
            self._render_step()

    def _save_step_data(self):
        if self._step == 0:
            name = self._name_var.get().strip().title()[:30]
            self._config['user_name'] = name if name else 'Friend'
        elif self._step == 1:
            self._config['daily_goal_hours'] = round(self._goal_var.get(), 1)
        elif self._step == 2:
            self._config['audio_mode'] = self._audio_var.get()

    def _finish(self):
        self._save_step_data()
        self._config['onboarding_complete'] = True
        logger.info(f"Onboarding complete for user: {self._config['user_name']}")
        self.destroy()
        self.on_complete(self._config)
