"""
analytics/report_generator.py
Generates PDF and CSV session reports using reportlab and pandas.
"""
import logging
import csv
from pathlib import Path
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


class ReportGenerator:
    """
    Generates two types of reports from session summary data:
    1. PDF report with charts (using reportlab)
    2. CSV export of frame-by-frame logs
    """

    def __init__(self, session_manager):
        self._sm = session_manager

    def generate_pdf(self, session_id: str, output_dir: Path) -> Optional[Path]:
        """
        Generate a PDF session report.
        Returns the output Path on success, None on failure.
        """
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import cm
            from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                             Table, TableStyle, HRFlowable)
            from reportlab.lib.enums import TA_CENTER, TA_LEFT
        except ImportError:
            logger.error('reportlab not installed. Cannot generate PDF.')
            return None

        summary = self._sm.get_session_summary(session_id)
        if not summary:
            logger.error(f'No session found: {session_id}')
            return None

        output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        out_path = output_dir / f'session_report_{timestamp}.pdf'

        doc = SimpleDocTemplate(
            str(out_path),
            pagesize=A4,
            rightMargin=2*cm, leftMargin=2*cm,
            topMargin=2*cm, bottomMargin=2*cm
        )
        styles = getSampleStyleSheet()

        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Title'],
            fontSize=22,
            textColor=colors.HexColor('#00d4ff'),
            spaceAfter=6
        )
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=13,
            textColor=colors.HexColor('#7b2ff7'),
            spaceBefore=12,
            spaceAfter=4
        )
        body_style = styles['BodyText']
        body_style.fontSize = 11

        story = []

        # --- Header ---
        story.append(Paragraph('\U0001f393 Smart Study Monitor', title_style))
        story.append(Paragraph('Session Report', styles['Heading1']))
        story.append(HRFlowable(width='100%', thickness=1,
                                 color=colors.HexColor('#2a2a4a')))
        story.append(Spacer(1, 0.3*cm))

        # --- Summary table ---
        try:
            start_dt = datetime.fromisoformat(summary.get('start_time', '')
                                              ).strftime('%d %b %Y, %H:%M')
        except Exception:
            start_dt = summary.get('start_time', 'Unknown')[:16]

        dur_s = summary.get('duration_s', 0)
        dur_str = f"{int(dur_s//3600)}h {int((dur_s%3600)//60)}m"
        score = summary.get('focus_score_avg', 0)
        focus_mode = 'Yes' if summary.get('is_focus_mode') else 'No'

        meta_data = [
            ['Date & Time', start_dt],
            ['Duration', dur_str],
            ['Focus Score', f"{score:.0f} / 100"],
            ['Focus Mode', focus_mode],
            ['User', summary.get('user_name', '-')],
        ]
        meta_table = Table(meta_data, colWidths=[4*cm, 9*cm])
        meta_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#1a1a2e')),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#b0b0c0')),
            ('TEXTCOLOR', (1, 0), (1, -1), colors.black),
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ROWBACKGROUNDS', (0, 0), (-1, -1),
             [colors.HexColor('#f8f8ff'), colors.white]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 0.5*cm))

        # --- Distraction Breakdown ---
        story.append(Paragraph('Distraction Breakdown', heading_style))
        dur_s = max(dur_s, 1)
        drowsy_s = summary.get('drowsy_s', 0)
        phone_s  = summary.get('phone_s', 0)
        away_s   = summary.get('away_s', 0)
        posture_s = summary.get('posture_bad_s', 0)
        focused_s = dur_s - drowsy_s - phone_s - away_s

        breakdown_data = [
            ['Category', 'Duration', 'Percentage'],
            ['\u2705 Focused',          _fmt_time(focused_s), f"{focused_s/dur_s*100:.1f}%"],
            ['\U0001f634 Drowsy',        _fmt_time(drowsy_s),  f"{drowsy_s/dur_s*100:.1f}%"],
            ['\U0001f4f1 Phone Usage',   _fmt_time(phone_s),   f"{phone_s/dur_s*100:.1f}%"],
            ['\U0001f440 Looking Away',  _fmt_time(away_s),    f"{away_s/dur_s*100:.1f}%"],
            ['\U0001fa91 Bad Posture',   _fmt_time(posture_s), f"{posture_s/dur_s*100:.1f}%"],
        ]
        bd_table = Table(breakdown_data, colWidths=[6*cm, 4*cm, 3*cm])
        bd_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#16213e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1),
             [colors.HexColor('#f0f4ff'), colors.white]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(bd_table)
        story.append(Spacer(1, 0.5*cm))

        # --- Event Counts ---
        story.append(Paragraph('Event Summary', heading_style))
        event_data = [
            ['Metric', 'Count'],
            ['Yawns detected',   str(summary.get('yawn_count', 0))],
            ['Total alerts fired', str(summary.get('alert_count', 0))],
            ['Best focus score', f"{summary.get('focus_score_max', 0):.0f} / 100"],
            ['Lowest focus score', f"{summary.get('focus_score_min', 0):.0f} / 100"],
        ]
        ev_table = Table(event_data, colWidths=[8*cm, 4*cm])
        ev_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#16213e')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1),
             [colors.HexColor('#f0f4ff'), colors.white]),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
            ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ]))
        story.append(ev_table)
        story.append(Spacer(1, 0.5*cm))

        # --- Footer ---
        story.append(HRFlowable(width='100%', thickness=0.5,
                                 color=colors.HexColor('#cccccc')))
        story.append(Spacer(1, 0.2*cm))
        story.append(Paragraph(
            'Generated by Smart Study Monitor — Keep studying, keep growing! \U0001f393',
            ParagraphStyle('Footer', parent=styles['Normal'],
                           fontSize=9, textColor=colors.gray,
                           alignment=TA_CENTER)
        ))

        doc.build(story)
        logger.info(f'PDF report generated: {out_path}')
        return out_path

    def export_csv(self, session_id: str, output_dir: Path) -> Optional[Path]:
        """
        Export frame-by-frame logs as CSV.
        Returns the output Path on success, None on failure.
        """
        try:
            import sqlite3
            from config import DB_PATH
            conn = sqlite3.connect(DB_PATH)
            conn.row_factory = sqlite3.Row
            cur = conn.cursor()
            cur.execute(
                'SELECT * FROM frame_logs WHERE session_id = ? ORDER BY elapsed_s',
                (session_id,)
            )
            rows = cur.fetchall()
            conn.close()

            if not rows:
                logger.warning(f'No frame logs for session {session_id}')
                return None

            output_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            out_path = output_dir / f'session_logs_{timestamp}.csv'

            with open(out_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                for row in rows:
                    writer.writerow(dict(row))

            logger.info(f'CSV exported: {out_path}')
            return out_path

        except Exception as e:
            logger.error(f'CSV export failed: {e}')
            return None


def _fmt_time(seconds: float) -> str:
    """Format seconds as 'Xm Ys' string."""
    m = int(seconds // 60)
    s = int(seconds % 60)
    if m == 0:
        return f'{s}s'
    return f'{m}m {s}s'
