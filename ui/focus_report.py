import logging
import os
import random
import threading
import tkinter as tk
from tkinter import messagebox
from datetime import datetime
from typing import Optional

import customtkinter as ctk

from ui.themes import (
    COLOR_BG_DARK, COLOR_BG_PANEL, COLOR_BG_WIDGET,
    COLOR_ACCENT, COLOR_ACCENT2, COLOR_SUCCESS, COLOR_WARNING, COLOR_DANGER,
    COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY, COLOR_TEXT_MUTED, COLOR_BORDER,
    FONT_TITLE, FONT_SUBTITLE, FONT_BODY, FONT_BODY_BOLD, FONT_SMALL, FONT_TINY,
    get_focus_color
)

logger = logging.getLogger(__name__)

class FocusReportWindow(ctk.CTkToplevel):
    """
    Full-screen Focus Mode session report displayed after session ends.
    
    Shows:
    - Header: session date/time, duration
    - Large focus score display with color ring arc (drawn on Canvas)
    - Breakdown: Focused time%, Drowsy time, Phone time, Away time, Yawns, Posture events
    - Comparison vs last session (up/down arrow with delta)
    - Consistency streak badge
    - AI coach insight text (if available)
    - Motivational quote
    - Action buttons: Export PDF, Go to Home (close)
    """
    
    def __init__(self, parent, summary: dict, user_name: str, session_manager, llm_coach=None):
        super().__init__(parent)
        self.title('Session Complete')
        self.attributes('-fullscreen', False)
        self.state('zoomed')
        self.configure(fg_color=COLOR_BG_DARK)
        
        self.summary = summary
        self.user_name = user_name
        self.session_manager = session_manager
        self.llm_coach = llm_coach
        
        self._ai_label = None
        
        # Build UI
        self._build(summary)
        
        # Load AI Insight
        self._load_ai_insight(summary, llm_coach)
        
    def _build(self, summary: dict):
        scrollable_frame = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scrollable_frame.pack(fill="both", expand=True, padx=40, pady=40)
        
        # 1. Header bar
        header_frame = ctk.CTkFrame(scrollable_frame, fg_color=COLOR_SUCCESS, corner_radius=10, height=80)
        header_frame.pack(fill="x", pady=(0, 20))
        header_frame.pack_propagate(False)
        
        title_label = ctk.CTkLabel(
            header_frame, 
            text="✅ FOCUS SESSION COMPLETE", 
            font=FONT_TITLE, 
            text_color=COLOR_TEXT_PRIMARY
        )
        title_label.pack(side="left", padx=30)
        
        date_str = datetime.now().strftime("%B %d, %Y - %I:%M %p")
        date_label = ctk.CTkLabel(
            header_frame, 
            text=date_str, 
            font=FONT_SUBTITLE, 
            text_color=COLOR_TEXT_PRIMARY
        )
        date_label.pack(side="right", padx=30)
        
        # 2. Score + Duration row
        top_cards_frame = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
        top_cards_frame.pack(fill="x", pady=10)
        top_cards_frame.grid_columnconfigure((0, 1), weight=1)
        
        # Left card: Focus Score
        score = float(summary.get("focus_score", summary.get("focus_score_avg", 0)) or 0)
        score_color = get_focus_color(score)
        
        score_card = ctk.CTkFrame(top_cards_frame, fg_color=COLOR_BG_PANEL, corner_radius=15)
        score_card.grid(row=0, column=0, padx=(0, 10), sticky="nsew")
        
        ctk.CTkLabel(score_card, text="Focus Score", font=FONT_SUBTITLE, text_color=COLOR_TEXT_SECONDARY).pack(pady=(20, 0))
        
        canvas = tk.Canvas(score_card, width=200, height=200, bg=COLOR_BG_PANEL, highlightthickness=0)
        canvas.pack(pady=20)
        self._draw_score_ring(canvas, score, score_color)
        
        # Right card: Duration
        dur_s = float(summary.get("duration_s", 0) or 0)
        duration = int(summary.get("duration_minutes", round(dur_s / 60)))
        hours = duration // 60
        mins = duration % 60
        duration_str = f"{hours}h {mins}m" if hours > 0 else f"{mins}m"
        
        duration_card = ctk.CTkFrame(top_cards_frame, fg_color=COLOR_BG_PANEL, corner_radius=15)
        duration_card.grid(row=0, column=1, padx=(10, 0), sticky="nsew")
        
        ctk.CTkLabel(duration_card, text="Duration", font=FONT_SUBTITLE, text_color=COLOR_TEXT_SECONDARY).pack(pady=(20, 0))
        ctk.CTkLabel(duration_card, text=duration_str, font=(FONT_TITLE[0], 48, "bold"), text_color=COLOR_TEXT_PRIMARY).pack(expand=True)
        
        # 3. What Happened section
        stats_frame = ctk.CTkFrame(scrollable_frame, fg_color=COLOR_BG_PANEL, corner_radius=15)
        stats_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(stats_frame, text="What Happened", font=FONT_SUBTITLE, text_color=COLOR_TEXT_PRIMARY).pack(anchor="w", padx=30, pady=(20, 10))
        
        def add_stat_row(parent, label_text, value_text, percentage, bar_color):
            row = ctk.CTkFrame(parent, fg_color="transparent")
            row.pack(fill="x", padx=30, pady=10)
            row.grid_columnconfigure(1, weight=1)
            
            ctk.CTkLabel(row, text=label_text, font=FONT_BODY, text_color=COLOR_TEXT_SECONDARY, width=150, anchor="w").grid(row=0, column=0, sticky="w")
            
            if percentage is not None:
                pb = ctk.CTkProgressBar(row, fg_color=COLOR_BG_WIDGET, progress_color=bar_color, height=12)
                pb.grid(row=0, column=1, padx=20, sticky="ew")
                pb.set(percentage / 100.0)
            else:
                ctk.CTkFrame(row, fg_color="transparent").grid(row=0, column=1) # spacer
            
            ctk.CTkLabel(row, text=value_text, font=FONT_BODY_BOLD, text_color=COLOR_TEXT_PRIMARY, width=100, anchor="e").grid(row=0, column=2, sticky="e")
            
        drowsy_min = int(summary.get("drowsy_minutes", round(float(summary.get("drowsy_s", 0) or 0) / 60)))
        phone_min = int(summary.get("phone_minutes", round(float(summary.get("phone_s", 0) or 0) / 60)))
        away_min = int(summary.get("away_minutes", round(float(summary.get("away_s", 0) or 0) / 60)))
        focused_min = int(summary.get("focused_minutes", max(0, duration - drowsy_min - phone_min - away_min)))
        
        safe_duration = max(duration, 1)
        focused_pct = (focused_min / safe_duration) * 100
        drowsy_pct = (drowsy_min / safe_duration) * 100
        phone_pct = (phone_min / safe_duration) * 100
        away_pct = (away_min / safe_duration) * 100
        
        add_stat_row(stats_frame, "Focused Time", f"{focused_min} min ({focused_pct:.0f}%)", focused_pct, COLOR_SUCCESS)
        add_stat_row(stats_frame, "Drowsy Moments", f"{drowsy_min} min ({drowsy_pct:.0f}%)", drowsy_pct, COLOR_DANGER)
        add_stat_row(stats_frame, "Phone Distractions", f"{phone_min} min ({phone_pct:.0f}%)", phone_pct, COLOR_WARNING)
        add_stat_row(stats_frame, "Looked Away", f"{away_min} min ({away_pct:.0f}%)", away_pct, COLOR_ACCENT2)
        add_stat_row(stats_frame, "Yawns Detected", str(summary.get("yawns_count", summary.get("yawn_count", 0))), None, None)
        add_stat_row(stats_frame, "Posture Alerts", str(summary.get("posture_alerts", int(summary.get("posture_bad_s", 0) or 0))), None, None)
        
        # 4. vs Last Session row
        comp_frame = ctk.CTkFrame(scrollable_frame, fg_color=COLOR_BG_PANEL, corner_radius=15)
        comp_frame.pack(fill="x", pady=10)
        
        last_score = summary.get("last_session_score", None)
        if last_score is None:
            comp_text = "First session! Great start."
            comp_color = COLOR_SUCCESS
        else:
            delta = score - last_score
            if delta > 0:
                comp_text = f"↑ {delta} pts better than last session!"
                comp_color = COLOR_SUCCESS
            elif delta < 0:
                comp_text = f"↓ {abs(delta)} pts worse than last session."
                comp_color = COLOR_DANGER
            else:
                comp_text = "Same score as last session."
                comp_color = COLOR_TEXT_SECONDARY
                
        ctk.CTkLabel(comp_frame, text=comp_text, font=FONT_BODY_BOLD, text_color=comp_color).pack(pady=20)
        
        # 5. Streak badge
        streak = summary.get("streak", 1)
        streak_text = f"🔥 {streak} day streak!"
        ctk.CTkLabel(scrollable_frame, text=streak_text, font=FONT_SUBTITLE, text_color=COLOR_ACCENT).pack(pady=15)
        
        # 6. AI Insight card
        ai_frame = ctk.CTkFrame(scrollable_frame, fg_color=COLOR_BG_PANEL, corner_radius=15, border_width=2, border_color=COLOR_ACCENT)
        ai_frame.pack(fill="x", pady=10)
        
        ctk.CTkLabel(ai_frame, text="AI Coach Insight", font=FONT_SUBTITLE, text_color=COLOR_TEXT_PRIMARY).pack(anchor="w", padx=30, pady=(20, 0))
        self._ai_label = ctk.CTkLabel(
            ai_frame, 
            text="Generating AI insight...", 
            font=FONT_BODY, 
            text_color=COLOR_TEXT_SECONDARY, 
            wraplength=1000, 
            justify="left"
        )
        self._ai_label.pack(anchor="w", padx=30, pady=20, fill="x")
        
        # 7. Quote
        quote_text = self._get_random_quote()
        if quote_text:
            ctk.CTkLabel(
                scrollable_frame, 
                text=quote_text, 
                font=(FONT_BODY[0], 16, "italic"), 
                text_color=COLOR_TEXT_MUTED
            ).pack(pady=30)
            
        # 8. Action buttons row
        btn_frame = ctk.CTkFrame(scrollable_frame, fg_color="transparent")
        btn_frame.pack(pady=20)
        
        export_btn = ctk.CTkButton(
            btn_frame, 
            text="Export PDF", 
            fg_color=COLOR_ACCENT, 
            font=FONT_BODY_BOLD, 
            height=40,
            command=lambda: self._export_pdf(summary)
        )
        export_btn.pack(side="left", padx=10)
        
        close_btn = ctk.CTkButton(
            btn_frame, 
            text="Go to Home", 
            fg_color=COLOR_SUCCESS, 
            font=FONT_BODY_BOLD, 
            height=40,
            command=self.destroy
        )
        close_btn.pack(side="left", padx=10)
        
    def _load_ai_insight(self, summary, llm_coach):
        if not llm_coach:
            self._ai_label.configure(text="Set your Gemini API key in Settings to unlock AI coaching.")
            return
            
        def fetch_insight():
            try:
                insight = llm_coach.generate_insight(summary, history=[])
                self.after(0, lambda: self._ai_label.configure(text=insight, text_color=COLOR_TEXT_PRIMARY))
            except Exception as e:
                logger.error(f"Error fetching AI insight: {e}")
                self.after(0, lambda: self._ai_label.configure(text="Failed to load AI insight."))
                
        threading.Thread(target=fetch_insight, daemon=True).start()
        
    def _export_pdf(self, summary):
        try:
            from analytics.report_generator import ReportGenerator
            from config import SESSIONS_DIR
            session_id = summary.get("session_id")
            if not session_id:
                messagebox.showwarning("Export PDF", "No session ID available to export.")
                return
            generator = ReportGenerator(self.session_manager)
            out_path = generator.generate_pdf(session_id, SESSIONS_DIR)
            if out_path:
                messagebox.showinfo("Export PDF", f"PDF generated successfully:\n{out_path}")
            else:
                messagebox.showwarning("Export PDF", "Could not generate PDF report.")
        except ImportError:
            messagebox.showinfo("Export PDF", "Install reportlab to enable PDF export.")
        except Exception as e:
            logger.error(f"PDF Export Error: {e}")
            messagebox.showerror("Export PDF Error", str(e))
            
    def _get_random_quote(self) -> str:
        quote_path = os.path.join(os.path.dirname(__file__), "..", "assets", "quotes.txt")
        try:
            with open(quote_path, "r", encoding="utf-8") as f:
                quotes = [line.strip() for line in f if line.strip()]
            if quotes:
                return random.choice(quotes)
        except Exception as e:
            logger.debug(f"Could not load quotes file: {e}")
        return ""
        
    def _draw_score_ring(self, canvas, score, color):
        width = int(canvas['width'])
        height = int(canvas['height'])
        x0, y0 = 15, 15
        x1, y1 = width - 15, height - 15
        
        # Background arc (full circle)
        canvas.create_arc(
            x0, y0, x1, y1, 
            start=0, extent=359.9, 
            style="arc", 
            outline=COLOR_BG_WIDGET, 
            width=20
        )
        
        # Foreground arc (score)
        extent = (score / 100.0) * -359.9
        canvas.create_arc(
            x0, y0, x1, y1, 
            start=90, extent=extent, 
            style="arc", 
            outline=color, 
            width=20
        )
        
        # Text in center
        font = (FONT_TITLE[0], 36, "bold")
        canvas.create_text(
            width/2, height/2, 
            text=f"{int(score)}%", 
            font=font, 
            fill=COLOR_TEXT_PRIMARY
        )
