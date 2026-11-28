"""
ui/themes.py - Color palette and font constants for Smart Study Monitor.
"""
from typing import Tuple

# --- Color Palette ---
COLOR_BG_DARK = '#0f0f1a'
COLOR_BG_PANEL = '#1a1a2e'
COLOR_BG_WIDGET = '#16213e'
COLOR_ACCENT = '#00d4ff'
COLOR_ACCENT2 = '#7b2ff7'
COLOR_SUCCESS = '#00e676'
COLOR_WARNING = '#ffea00'
COLOR_DANGER = '#ff4444'
COLOR_ORANGE = '#ff9800'
COLOR_TEXT_PRIMARY = '#ffffff'
COLOR_TEXT_SECONDARY = '#b0b0c0'
COLOR_TEXT_MUTED = '#606080'
COLOR_BORDER = '#2a2a4a'
COLOR_FOCUS_MODE_BG = '#0a0015'
COLOR_FOCUS_MODE_IND = '#cc0000'

def get_focus_color(score: float) -> str:
    if score >= 80: return COLOR_SUCCESS
    if score >= 55: return COLOR_WARNING
    return COLOR_DANGER

# --- Font tuples (for customtkinter / tkinter) ---
FONT_TITLE       = ('Segoe UI', 22, 'bold')
FONT_SUBTITLE    = ('Segoe UI', 14, 'bold')
FONT_BODY        = ('Segoe UI', 12)
FONT_BODY_BOLD   = ('Segoe UI', 12, 'bold')
FONT_SMALL       = ('Segoe UI', 10)
FONT_TINY        = ('Segoe UI', 9)
FONT_MONO        = ('Consolas', 11)
FONT_SCORE_BIG   = ('Segoe UI', 48, 'bold')
FONT_TIMER       = ('Segoe UI', 36, 'bold')
FONT_SCORE_RING  = ('Segoe UI', 28, 'bold')
