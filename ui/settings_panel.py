"""
ui/settings_panel.py - Settings popup window with 4 tabs.
"""
import logging
from typing import Callable
import customtkinter as ctk
from tkinter import messagebox

from config import EAR_THRESHOLD, PHONE_CONFIDENCE, HEAD_YAW_LIMIT
from ui.themes import (
    COLOR_BG_DARK, COLOR_BG_PANEL, COLOR_BG_WIDGET, COLOR_ACCENT, COLOR_SUCCESS, COLOR_DANGER,
    COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY, COLOR_TEXT_MUTED,
    FONT_TITLE, FONT_BODY, FONT_BODY_BOLD, FONT_SMALL
)

logger = logging.getLogger(__name__)


class SettingsWindow(ctk.CTkToplevel):
    """Settings popup with Profile, Timer, Detection, and AI Coach tabs."""

    def __init__(self, parent, user_config: dict, on_save: Callable):
        super().__init__(parent)
        self._config = dict(user_config)
        self._on_save = on_save
        self.title('Settings')
        self.geometry('520x520')
        self.resizable(False, False)
        self.configure(fg_color=COLOR_BG_DARK)
        self._build()
        self._load_values()

    def _build(self):
        ctk.CTkLabel(self, text='Settings', font=FONT_TITLE,
                     text_color=COLOR_ACCENT).pack(pady=(16, 8))
        self._tabs = ctk.CTkTabview(
            self, fg_color=COLOR_BG_PANEL,
            segmented_button_selected_color=COLOR_ACCENT,
            segmented_button_selected_hover_color='#00b0d0',
            segmented_button_unselected_color=COLOR_BG_WIDGET,
            text_color=COLOR_TEXT_PRIMARY
        )
        self._tabs.pack(fill='both', expand=True, padx=16, pady=(0, 8))
        for name in ('Profile', 'Timer', 'Detection', 'AI Coach'):
            self._tabs.add(name)
        self._build_profile()
        self._build_timer()
        self._build_detection()
        self._build_ai()

        btns = ctk.CTkFrame(self, fg_color='transparent')
        btns.pack(pady=10)
        ctk.CTkButton(btns, text='Save', width=120, fg_color=COLOR_SUCCESS,
                      text_color='#000000', font=FONT_BODY_BOLD,
                      command=self._save).pack(side='left', padx=8)
        ctk.CTkButton(btns, text='Cancel', width=100, fg_color=COLOR_BG_WIDGET,
                      command=self.destroy).pack(side='left', padx=8)

    def _build_profile(self):
        tab = self._tabs.tab('Profile')
        ctk.CTkLabel(tab, text='Your Name', font=FONT_BODY_BOLD,
                     text_color=COLOR_TEXT_PRIMARY).pack(anchor='w', padx=20, pady=(14, 2))
        self._name_entry = ctk.CTkEntry(tab, width=320, fg_color=COLOR_BG_WIDGET)
        self._name_entry.pack(padx=20, pady=(0, 6))

        self._goal_var = ctk.DoubleVar()
        self._goal_disp = self._labeled_slider(
            tab, 'Daily Study Goal', self._goal_var, 0.5, 12.0, 23,
            lambda v: f'{float(v):.1f} hours / day')

        self._vol_var = ctk.DoubleVar()
        self._vol_disp = self._labeled_slider(
            tab, 'Alert Volume', self._vol_var, 0.0, 1.0, 20,
            lambda v: f'{int(float(v)*100)}%')

    def _build_timer(self):
        tab = self._tabs.tab('Timer')
        self._study_var = ctk.IntVar()
        self._study_disp = self._labeled_slider(
            tab, 'Study Block Duration', self._study_var, 10, 60, 50,
            lambda v: f'{int(float(v))} minutes')
        self._short_var = ctk.IntVar()
        self._short_disp = self._labeled_slider(
            tab, 'Short Break', self._short_var, 1, 30, 29,
            lambda v: f'{int(float(v))} minutes')
        self._long_var = ctk.IntVar()
        self._long_disp = self._labeled_slider(
            tab, 'Long Break', self._long_var, 5, 60, 55,
            lambda v: f'{int(float(v))} minutes')
        self._sessions_var = ctk.IntVar()
        self._sessions_disp = self._labeled_slider(
            tab, 'Sessions Before Long Break', self._sessions_var, 2, 8, 6,
            lambda v: f'{int(float(v))} sessions')

    def _build_detection(self):
        tab = self._tabs.tab('Detection')
        self._ear_var = ctk.DoubleVar()
        self._ear_disp = self._labeled_slider(
            tab, 'Eye Closure Threshold (EAR)', self._ear_var, 8.0, 15.0, 70,
            lambda v: f'{float(v):.1f}')
        self._phone_var = ctk.DoubleVar()
        self._phone_disp = self._labeled_slider(
            tab, 'Phone Detection Confidence', self._phone_var, 0.30, 0.90, 60,
            lambda v: f'{int(float(v)*100)}%')
        self._yaw_var = ctk.DoubleVar()
        self._yaw_disp = self._labeled_slider(
            tab, 'Head Turn Alert Limit', self._yaw_var, 15, 50, 35,
            lambda v: f'{int(float(v))}°')

    def _build_ai(self):
        tab = self._tabs.tab('AI Coach')
        ctk.CTkLabel(tab,
                     text='Gemini AI generates personalised insights\nafter each session.',
                     font=FONT_BODY, text_color=COLOR_TEXT_SECONDARY,
                     justify='center').pack(pady=(14, 8))
        ctk.CTkLabel(tab, text='Gemini API Key', font=FONT_BODY_BOLD,
                     text_color=COLOR_TEXT_PRIMARY).pack(anchor='w', padx=20)
        self._api_entry = ctk.CTkEntry(tab, show='*', width=360,
                                       placeholder_text='AIzaSy...',
                                       fg_color=COLOR_BG_WIDGET)
        self._api_entry.pack(pady=6, padx=20)
        ctk.CTkButton(tab, text='Show / Hide', width=110, fg_color=COLOR_BG_WIDGET,
                      command=self._toggle_api_vis).pack()
        ctk.CTkLabel(tab,
                     text='Get a free key at aistudio.google.com\nStored locally only. Never uploaded.',
                     font=FONT_SMALL, text_color=COLOR_TEXT_MUTED,
                     justify='center').pack(pady=(10, 0))

    def _labeled_slider(self, parent, label, var, from_, to, steps, fmt):
        ctk.CTkLabel(parent, text=label, font=FONT_BODY_BOLD,
                     text_color=COLOR_TEXT_PRIMARY).pack(
            anchor='w', padx=20, pady=(12, 2))
        disp = ctk.CTkLabel(parent, text=fmt(var.get()),
                             font=FONT_SMALL, text_color=COLOR_ACCENT)
        disp.pack(anchor='w', padx=20)
        def _upd(v): disp.configure(text=fmt(v))
        ctk.CTkSlider(parent, from_=from_, to=to, number_of_steps=steps,
                      variable=var, command=_upd, width=320,
                      progress_color=COLOR_ACCENT).pack(padx=20, pady=(2, 4))
        return disp

    def _load_values(self):
        self._name_entry.insert(0, self._config.get('user_name', ''))
        self._goal_var.set(self._config.get('daily_goal_hours', 4.0))
        self._vol_var.set(self._config.get('tts_volume', 0.9))
        self._study_var.set(self._config.get('study_minutes', 25))
        self._short_var.set(self._config.get('short_break_minutes', 5))
        self._long_var.set(self._config.get('long_break_minutes', 15))
        self._sessions_var.set(self._config.get('sessions_before_long', 4))
        self._ear_var.set(self._config.get('ear_threshold', EAR_THRESHOLD))
        self._phone_var.set(self._config.get('phone_confidence', PHONE_CONFIDENCE))
        self._yaw_var.set(self._config.get('head_yaw_limit', HEAD_YAW_LIMIT))
        self._api_entry.insert(0, self._config.get('gemini_api_key', ''))

    def _toggle_api_vis(self):
        self._api_entry.configure(
            show='' if self._api_entry.cget('show') == '*' else '*')

    def _save(self):
        name = self._name_entry.get().strip().title()[:30]
        if not name:
            messagebox.showwarning('Invalid', 'Please enter a name.', parent=self)
            return
        self._config.update({
            'user_name': name,
            'daily_goal_hours': round(float(self._goal_var.get()), 1),
            'tts_volume': round(float(self._vol_var.get()), 2),
            'study_minutes': int(self._study_var.get()),
            'short_break_minutes': int(self._short_var.get()),
            'long_break_minutes': int(self._long_var.get()),
            'sessions_before_long': int(self._sessions_var.get()),
            'ear_threshold': round(float(self._ear_var.get()), 1),
            'phone_confidence': round(float(self._phone_var.get()), 2),
            'head_yaw_limit': int(self._yaw_var.get()),
            'gemini_api_key': self._api_entry.get().strip(),
        })
        self._on_save(self._config)
        self.destroy()