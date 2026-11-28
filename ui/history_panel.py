"""
ui/history_panel.py - Session history and analytics popup.
"""
import logging
from datetime import datetime, timedelta
import customtkinter as ctk
import tkinter as tk

from ui.themes import (
    COLOR_BG_DARK, COLOR_BG_PANEL, COLOR_BG_WIDGET, COLOR_ACCENT,
    COLOR_SUCCESS, COLOR_WARNING, COLOR_DANGER,
    COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY, COLOR_TEXT_MUTED, COLOR_BORDER,
    FONT_SUBTITLE, FONT_BODY, FONT_BODY_BOLD, FONT_SMALL, FONT_TINY,
    get_focus_color
)

logger = logging.getLogger(__name__)


class HistoryWindow(ctk.CTkToplevel):
    """Session history popup with Weekly chart, Heatmap, All-Time stats, Sessions list."""

    def __init__(self, parent, session_manager):
        super().__init__(parent)
        self._sm = session_manager
        self.title('Study History & Analytics')
        self.geometry('700x600')
        self.resizable(True, True)
        self.configure(fg_color=COLOR_BG_DARK)
        self._build()
        self._load_data()

    def _build(self):
        self._tabs = ctk.CTkTabview(
            self, fg_color=COLOR_BG_PANEL,
            segmented_button_selected_color=COLOR_ACCENT,
            segmented_button_unselected_color=COLOR_BG_WIDGET,
            text_color=COLOR_TEXT_PRIMARY
        )
        self._tabs.pack(fill='both', expand=True, padx=12, pady=12)
        for name in ('Weekly', 'Heatmap', 'All-Time', 'Sessions'):
            self._tabs.add(name)
        self._build_weekly()
        self._build_heatmap()
        self._build_alltime()
        self._build_sessions()

    def _build_weekly(self):
        tab = self._tabs.tab('Weekly')
        ctk.CTkLabel(tab, text='Study Hours — Last 7 Days',
                     font=FONT_SUBTITLE, text_color=COLOR_ACCENT).pack(pady=(12, 4))
        self._weekly_canvas = tk.Canvas(tab, height=160, bg=COLOR_BG_PANEL,
                                         highlightthickness=0)
        self._weekly_canvas.pack(fill='x', padx=20, pady=8)
        self._weekly_info = ctk.CTkLabel(tab, text='',
                                          font=FONT_SMALL, text_color=COLOR_TEXT_SECONDARY)
        self._weekly_info.pack()

    def _draw_weekly_bars(self, data: list):
        c = self._weekly_canvas
        c.delete('all')
        c.update_idletasks()
        W = c.winfo_width() or 600
        H, MAX_BAR, PAD_BOT = 150, 100, 30
        n = len(data)
        if not n:
            c.create_text(W//2, H//2, text='No data yet.',
                           fill=COLOR_TEXT_MUTED, font=('Segoe UI', 11))
            return
        max_h = max((float(d.get('hours') or 0.0) for d in data), default=1.0) or 1.0
        bar_w = min(40, (W - 40) // n)
        x0 = (W - bar_w * n) // 2
        for i, d in enumerate(data):
            x = x0 + i * bar_w
            hours = float(d.get('hours') or 0.0)
            score = float(d.get('avg_focus') or 75.0)
            bh = int((hours / max_h) * MAX_BAR)
            color = get_focus_color(score)
            y_top = H - PAD_BOT - bh
            y_bot = H - PAD_BOT
            if bh > 0:
                c.create_rectangle(x+3, y_top, x+bar_w-3, y_bot,
                                    fill=color, outline='', width=0)
            if bh > 18:
                c.create_text(x+bar_w//2, y_top+10,
                               text=f'{hours:.1f}h', fill='#000000',
                               font=('Segoe UI', 8, 'bold'))
            try:
                dt = datetime.strptime(d['date'], '%Y-%m-%d')
                day = dt.strftime('%a')
            except Exception:
                day = '?'
            c.create_text(x+bar_w//2, H-14, text=day,
                           fill=COLOR_TEXT_SECONDARY, font=('Segoe UI', 9))
        total = sum(float(d.get('hours') or 0.0) for d in data)
        avg = total / n if n else 0.0
        self._weekly_info.configure(text=f'Total: {total:.1f}h | Daily avg: {avg:.1f}h')

    def _build_heatmap(self):
        tab = self._tabs.tab('Heatmap')
        ctk.CTkLabel(tab, text='30-Day Study Heatmap',
                     font=FONT_SUBTITLE, text_color=COLOR_ACCENT).pack(pady=(12, 4))
        self._heatmap_canvas = tk.Canvas(tab, height=160, bg=COLOR_BG_PANEL,
                                          highlightthickness=0)
        self._heatmap_canvas.pack(fill='x', padx=20, pady=8)
        leg = ctk.CTkFrame(tab, fg_color='transparent')
        leg.pack()
        for text, color in [('> 2h', COLOR_SUCCESS), ('1-2h', COLOR_WARNING),
                             ('< 1h', COLOR_DANGER), ('None', COLOR_BG_WIDGET)]:
            f = ctk.CTkFrame(leg, fg_color='transparent')
            f.pack(side='left', padx=10)
            tk.Canvas(f, width=14, height=14, bg=color,
                      highlightthickness=1, highlightbackground=COLOR_BORDER
                      ).pack(side='left')
            ctk.CTkLabel(f, text=text, font=FONT_TINY,
                         text_color=COLOR_TEXT_SECONDARY).pack(side='left', padx=3)

    def _draw_heatmap(self, daily_map: dict):
        c = self._heatmap_canvas
        c.delete('all')
        today = datetime.now().date()
        days = [(today - timedelta(days=29-i)) for i in range(30)]
        cols, cell, pad = 10, 32, 6
        x0, y0 = 16, 16
        for i, day in enumerate(days):
            col, row = i % cols, i // cols
            x = x0 + col * (cell + pad)
            y = y0 + row * (cell + pad)
            h = float(daily_map.get(str(day)) or 0.0)
            color = (COLOR_SUCCESS if h >= 2.0 else COLOR_WARNING if h >= 1.0
                     else COLOR_DANGER if h > 0.0 else COLOR_BG_WIDGET)
            c.create_rectangle(x, y, x+cell, y+cell,
                                fill=color, outline=COLOR_BORDER, width=1)
            c.create_text(x+cell//2, y+cell//2, text=str(day.day),
                           fill=COLOR_TEXT_PRIMARY, font=('Segoe UI', 9))

    def _build_alltime(self):
        tab = self._tabs.tab('All-Time')
        self._alltime_frame = ctk.CTkScrollableFrame(tab, fg_color='transparent')
        self._alltime_frame.pack(fill='both', expand=True, padx=12, pady=12)

    def _draw_alltime(self, stats: dict):
        for w in self._alltime_frame.winfo_children():
            w.destroy()
        tot_h = float(stats.get('total_hours') or 0.0)
        tot_s = int(stats.get('total_sessions') or 0)
        best_sc = float(stats.get('best_score') or 0.0)
        avg_d = float(stats.get('avg_daily_hours') or 0.0)
        streak = int(stats.get('longest_streak') or 0)
        items = [
            ('⏱ Total Study Time',    f"{tot_h:.1f} hours"),
            ('📚 Total Sessions',   str(tot_s)),
            ('🏆 Best Focus Score', f"{best_sc:.0f} / 100"),
            ('📅 Daily Average',    f"{avg_d:.1f} hours"),
            ('🔥 Longest Streak',   f"{streak} days"),
        ]
        for label, value in items:
            row = ctk.CTkFrame(self._alltime_frame, fg_color=COLOR_BG_WIDGET,
                               corner_radius=10)
            row.pack(fill='x', pady=4)
            ctk.CTkLabel(row, text=label, font=FONT_BODY,
                         text_color=COLOR_TEXT_SECONDARY, anchor='w').pack(
                side='left', padx=16, pady=10)
            ctk.CTkLabel(row, text=value, font=FONT_BODY_BOLD,
                         text_color=COLOR_ACCENT).pack(side='right', padx=16)

    def _build_sessions(self):
        tab = self._tabs.tab('Sessions')
        self._sessions_scroll = ctk.CTkScrollableFrame(tab, fg_color='transparent')
        self._sessions_scroll.pack(fill='both', expand=True, padx=8, pady=8)

    def _draw_sessions(self, history: list):
        for w in self._sessions_scroll.winfo_children():
            w.destroy()
        if not history:
            ctk.CTkLabel(self._sessions_scroll, text='No sessions yet. Start studying!',
                         font=FONT_BODY, text_color=COLOR_TEXT_MUTED).pack(pady=20)
            return
        for s in reversed(history[:50]):
            try:
                dt = datetime.fromisoformat(s.get('start_time', ''))
                date_str = dt.strftime('%d %b %Y  %H:%M')
            except Exception:
                date_str = str(s.get('start_time', ''))[:16]
            dur_s = float(s.get('duration_s') or 0.0)
            dur_min = int(dur_s // 60)
            score = float(s.get('focus_score_avg') or 0.0)
            color = get_focus_color(score)
            fm = '🧘 ' if s.get('is_focus_mode') else ''
            row = ctk.CTkFrame(self._sessions_scroll, fg_color=COLOR_BG_WIDGET,
                               corner_radius=8)
            row.pack(fill='x', pady=2)
            ctk.CTkLabel(row, text=f'{fm}{date_str}  |  {dur_min} min',
                         font=FONT_SMALL, text_color=COLOR_TEXT_SECONDARY,
                         anchor='w').pack(side='left', padx=12, pady=6)
            ctk.CTkLabel(row, text=f'{score:.0f}%', font=FONT_BODY_BOLD,
                         text_color=color).pack(side='right', padx=12)

    def _load_data(self):
        try:
            weekly = self._sm.get_daily_hours(days=7)
            self.after(100, lambda: self._draw_weekly_bars(weekly))

            history = self._sm.get_history(days=30)
            daily_map = {}
            for s in history:
                try:
                    d = str(datetime.fromisoformat(
                        s.get('start_time', '')).date())
                    daily_map[d] = daily_map.get(d, 0) + s.get('duration_s', 0) / 3600
                except Exception:
                    pass
            self.after(100, lambda: self._draw_heatmap(daily_map))

            alltime = self._sm.get_all_time_stats()
            self.after(100, lambda: self._draw_alltime(alltime))
            self.after(100, lambda: self._draw_sessions(history))
        except Exception as e:
            logger.error(f'History load error: {e}')