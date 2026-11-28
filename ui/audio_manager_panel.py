"""
ui/audio_manager_panel.py - Audio library manager popup window.
"""
import shutil
import logging
from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk

from config import AUDIO_LIBRARY_DIR, MAX_AUDIO_FILE_MB, DATA_DIR
from config import (ALERT_DROWSY, ALERT_FACE_ABSENT, ALERT_PHONE, ALERT_YAWN,
                    ALERT_HEAD, ALERT_POSTURE, ALERT_BREAK, ALERT_MILESTONE,
                    ALERT_FOCUS_DROP)
from ui.themes import (
    COLOR_BG_DARK, COLOR_BG_PANEL, COLOR_BG_WIDGET,
    COLOR_ACCENT, COLOR_ACCENT2, COLOR_DANGER, COLOR_SUCCESS,
    COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY, COLOR_TEXT_MUTED, COLOR_BORDER,
    FONT_SUBTITLE, FONT_BODY, FONT_BODY_BOLD, FONT_SMALL
)

logger = logging.getLogger(__name__)

ALERT_LABELS = {
    ALERT_DROWSY:       (chr(0x1F634), 'Drowsy / Sleeping'),
    ALERT_FACE_ABSENT:  (chr(0x1F47B), 'Face Absent'),
    ALERT_PHONE:        (chr(0x1F4F1), 'Phone Detected'),
    ALERT_YAWN:         (chr(0x1F62E), 'Yawning'),
    ALERT_HEAD:         (chr(0x1F440), 'Looking Away'),
    ALERT_POSTURE:      (chr(0x1FA91), 'Bad Posture'),
    ALERT_BREAK:        (chr(0x2615),  'Break Time'),
    ALERT_MILESTONE:    (chr(0x1F3C6), 'Milestone'),
    ALERT_FOCUS_DROP:   (chr(0x1F4C9), 'Focus Drop'),
}


class AudioManagerWindow(ctk.CTkToplevel):
    def __init__(self, parent, alarm_manager, user_config: dict):
        super().__init__(parent)
        self._alarm = alarm_manager
        self._config = user_config
        self.title('Audio Manager')
        self.geometry('660x600')
        self.resizable(True, True)
        self.configure(fg_color=COLOR_BG_DARK)
        self._assignment_vars = {}
        self._option_menus = {}
        self._build()
        self._refresh_library()
        self._load_assignments()

    def _build(self):
        top = ctk.CTkFrame(self, fg_color=COLOR_BG_PANEL, corner_radius=0, height=54)
        top.pack(fill='x')
        top.pack_propagate(False)
        ctk.CTkLabel(top, text='Alert Mode:', font=FONT_BODY,
                     text_color=COLOR_TEXT_SECONDARY).pack(side='left', padx=16, pady=16)
        self._mode_var = ctk.StringVar(value=self._alarm.get_mode())
        ctk.CTkRadioButton(
            top, text='Professional Voice',
            variable=self._mode_var, value='tts',
            command=self._mode_changed, font=FONT_BODY,
            text_color=COLOR_TEXT_PRIMARY, fg_color=COLOR_ACCENT
        ).pack(side='left', padx=12)
        ctk.CTkRadioButton(
            top, text='Fun Audio',
            variable=self._mode_var, value='fun',
            command=self._mode_changed, font=FONT_BODY,
            text_color=COLOR_TEXT_PRIMARY, fg_color=COLOR_ACCENT2
        ).pack(side='left', padx=12)

        scroll = ctk.CTkScrollableFrame(self, fg_color='transparent')
        scroll.pack(fill='both', expand=True, padx=10, pady=8)

        ctk.CTkLabel(scroll, text='Alert Sound Assignments (Fun Audio Mode)',
                     font=FONT_SUBTITLE, text_color=COLOR_ACCENT).pack(
            anchor='w', pady=(8, 4))
        ctk.CTkFrame(scroll, height=1, fg_color=COLOR_BORDER).pack(fill='x', pady=(0, 8))

        for key, (icon, label) in ALERT_LABELS.items():
            row = ctk.CTkFrame(scroll, fg_color=COLOR_BG_WIDGET, corner_radius=8)
            row.pack(fill='x', pady=2)
            ctk.CTkLabel(row, text=f'{icon}  {label}', font=FONT_BODY,
                         text_color=COLOR_TEXT_PRIMARY, width=190,
                         anchor='w').pack(side='left', padx=12, pady=6)
            var = ctk.StringVar(value='(none)')
            self._assignment_vars[key] = var
            om = ctk.CTkOptionMenu(
                row, variable=var, values=['(none)'], width=210,
                fg_color=COLOR_BG_DARK, button_color=COLOR_ACCENT,
                command=lambda v, k=key: self._assign_audio(k, v)
            )
            om.pack(side='left', padx=8)
            self._option_menus[key] = om
            ctk.CTkButton(
                row, text='Preview', width=80, fg_color=COLOR_BG_PANEL,
                command=lambda k=key: self._preview_assigned(k)
            ).pack(side='right', padx=8, pady=4)

        ctk.CTkLabel(scroll, text='Your Audio Library',
                     font=FONT_SUBTITLE, text_color=COLOR_ACCENT).pack(
            anchor='w', pady=(18, 4))
        ctk.CTkFrame(scroll, height=1, fg_color=COLOR_BORDER).pack(fill='x', pady=(0, 8))
        self._library_frame = ctk.CTkFrame(scroll, fg_color='transparent')
        self._library_frame.pack(fill='x')

        ctk.CTkButton(
            scroll, text='+ Upload New Audio',
            fg_color=COLOR_SUCCESS, text_color='#000000',
            hover_color='#00b850', font=FONT_BODY_BOLD,
            command=self._upload_audio
        ).pack(pady=12)

    def _mode_changed(self):
        self._alarm.set_mode(self._mode_var.get())
        self._config['audio_mode'] = self._mode_var.get()

    def _get_library_files(self) -> list:
        return sorted([f for f in AUDIO_LIBRARY_DIR.iterdir()
                       if f.suffix.lower() in ('.mp3', '.wav')])

    def _refresh_library(self):
        for w in self._library_frame.winfo_children():
            w.destroy()
        files = self._get_library_files()
        opts = ['(none)'] + [f.name for f in files]
        for om in self._option_menus.values():
            om.configure(values=opts)
        if not files:
            ctk.CTkLabel(self._library_frame,
                         text='No audio files yet. Click Upload to add some!',
                         font=FONT_SMALL, text_color=COLOR_TEXT_MUTED).pack(pady=8)
            return
        for f in files:
            row = ctk.CTkFrame(self._library_frame, fg_color=COLOR_BG_WIDGET,
                               corner_radius=8)
            row.pack(fill='x', pady=2)
            size_kb = max(1, f.stat().st_size // 1024)
            ctk.CTkLabel(row, text=f.name, font=FONT_BODY,
                         text_color=COLOR_TEXT_PRIMARY,
                         anchor='w').pack(side='left', padx=12, pady=6,
                                          fill='x', expand=True)
            ctk.CTkLabel(row, text=f'{size_kb} KB', font=FONT_SMALL,
                         text_color=COLOR_TEXT_MUTED).pack(side='left', padx=8)
            ctk.CTkButton(
                row, text='Play', width=50,
                fg_color=COLOR_ACCENT, text_color='#000000',
                command=lambda fp=f: self._preview_file(str(fp))
            ).pack(side='right', padx=(2, 8), pady=4)
            ctk.CTkButton(
                row, text='Delete', width=75,
                fg_color=COLOR_DANGER,
                command=lambda fp=f: self._delete_file(fp)
            ).pack(side='right', padx=2, pady=4)

    def _load_assignments(self):
        assignments = self._alarm.get_fun_audio_assignments()
        for key, var in self._assignment_vars.items():
            if key in assignments:
                assigned = Path(assignments[key]).name
                var.set(assigned)

    def _assign_audio(self, alert_key: str, filename: str):
        if filename == '(none)':
            self._alarm.set_fun_audio(alert_key, None)
        else:
            self._alarm.set_fun_audio(alert_key, str(AUDIO_LIBRARY_DIR / filename))
        self._alarm.save_assignments(DATA_DIR / 'audio_assignments.json')

    def _preview_assigned(self, alert_key: str):
        assignments = self._alarm.get_fun_audio_assignments()
        if alert_key in assignments:
            self._preview_file(assignments[alert_key])

    def _preview_file(self, filepath: str):
        try:
            self._alarm.preview_audio(filepath)
        except Exception as e:
            messagebox.showerror('Preview Error', str(e), parent=self)

    def _upload_audio(self):
        paths = filedialog.askopenfilenames(
            parent=self, title='Select audio file(s)',
            filetypes=[('Audio files', '*.mp3 *.wav'), ('All files', '*.*')]
        )
        imported = 0
        for p in paths:
            if self._import_audio(Path(p)):
                imported += 1
        if imported:
            self._refresh_library()

    def _import_audio(self, src: Path) -> bool:
        if src.suffix.lower() not in ('.mp3', '.wav'):
            messagebox.showwarning('Invalid File',
                                   f'{src.name} must be an MP3 or WAV file.',
                                   parent=self)
            return False
        size_mb = src.stat().st_size / 1048576
        if size_mb > MAX_AUDIO_FILE_MB:
            messagebox.showwarning('File Too Large',
                                   f'{src.name} exceeds the {MAX_AUDIO_FILE_MB} MB limit.',
                                   parent=self)
            return False
        dest = AUDIO_LIBRARY_DIR / src.name
        if dest.exists():
            if not messagebox.askyesno('File Exists',
                                       f'{src.name} already exists. Replace it?',
                                       parent=self):
                return False
        shutil.copy2(src, dest)
        logger.info(f'Imported audio: {src.name}')
        return True

    def _delete_file(self, filepath: Path):
        if messagebox.askyesno(
            'Confirm Delete',
            f'Delete "{filepath.name}" from your library?\nThis cannot be undone.',
            parent=self
        ):
            try:
                filepath.unlink()
                self._refresh_library()
                logger.info(f'Deleted audio: {filepath.name}')
            except Exception as e:
                messagebox.showerror('Delete Error', str(e), parent=self)