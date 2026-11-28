import sqlite3
import uuid
from datetime import datetime
import threading
import logging
from dataclasses import dataclass
from typing import Optional, List, Dict, Any

logger = logging.getLogger(__name__)

@dataclass
class FrameData:
    """Single frame snapshot stored every second."""
    timestamp: str         # ISO format
    elapsed_s: float
    focus_score: float
    ear_ratio: float
    is_drowsy: bool
    is_yawning: bool
    yawn_count: int
    head_yaw: float
    head_pitch: float
    is_looking_away: bool
    phone_detected: bool
    posture_ok: bool
    alert_fired: str       # alert key or empty string
    is_focus_mode: bool

@dataclass
class Session:
    """Manages one study session: recording, storing, querying."""
    session_id: str        # uuid4
    start_time: datetime
    user_name: str
    is_focus_mode: bool

class SessionManager:
    def __init__(self, db_path: str = "study_monitor.db"):
        self.db_path = db_path
        self.lock = threading.Lock()
        self._init_db()
        self.batch_queue = []
        self.BATCH_SIZE = 30
        
    def _init_db(self):
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS sessions (
                            session_id TEXT PRIMARY KEY,
                            user_name TEXT,
                            start_time TEXT,
                            end_time TEXT,
                            duration_s REAL,
                            focus_score_avg REAL,
                            focus_score_min REAL,
                            focus_score_max REAL,
                            drowsy_s REAL,
                            phone_s REAL,
                            away_s REAL,
                            posture_bad_s REAL,
                            yawn_count INTEGER,
                            alert_count INTEGER,
                            is_focus_mode INTEGER,
                            notes TEXT
                        );
                    """)
                    cursor.execute("""
                        CREATE TABLE IF NOT EXISTS frame_logs (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            session_id TEXT,
                            timestamp TEXT,
                            elapsed_s REAL,
                            focus_score REAL,
                            ear_ratio REAL,
                            is_drowsy INTEGER,
                            is_yawning INTEGER,
                            yawn_count INTEGER,
                            head_yaw REAL,
                            head_pitch REAL,
                            is_looking_away INTEGER,
                            phone_detected INTEGER,
                            posture_ok INTEGER,
                            alert_fired TEXT,
                            FOREIGN KEY(session_id) REFERENCES sessions(session_id)
                        );
                    """)
                    conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Database initialization failed: {e}")

    def start_session(self, user_name: str, is_focus_mode: bool) -> str:
        session_id = str(uuid.uuid4())
        start_time = datetime.now().isoformat()
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        INSERT INTO sessions (session_id, user_name, start_time, is_focus_mode)
                        VALUES (?, ?, ?, ?)
                    """, (session_id, user_name, start_time, int(is_focus_mode)))
                    conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Failed to start session: {e}")
        return session_id

    def log_frame(self, session_id: str, frame_data: FrameData):
        should_flush = False
        with self.lock:
            self.batch_queue.append((session_id, frame_data))
            should_flush = len(self.batch_queue) >= self.BATCH_SIZE
        if should_flush:
            self._flush_batch()

    def _flush_batch(self):
        with self.lock:
            if not self.batch_queue:
                return
            batch = self.batch_queue.copy()
            self.batch_queue.clear()
        
        data_to_insert = [
            (
                s_id,
                f.timestamp,
                f.elapsed_s,
                f.focus_score,
                f.ear_ratio,
                int(f.is_drowsy),
                int(f.is_yawning),
                f.yawn_count,
                f.head_yaw,
                f.head_pitch,
                int(f.is_looking_away),
                int(f.phone_detected),
                int(f.posture_ok),
                f.alert_fired
            )
            for s_id, f in batch
        ]
        
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.executemany("""
                        INSERT INTO frame_logs (
                            session_id, timestamp, elapsed_s, focus_score, ear_ratio,
                            is_drowsy, is_yawning, yawn_count, head_yaw, head_pitch,
                            is_looking_away, phone_detected, posture_ok, alert_fired
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, data_to_insert)
                    conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Failed to log frames: {e}")

    def end_session(self, session_id: str, notes: str = '') -> dict:
        self._flush_batch()
        end_time = datetime.now().isoformat()
        summary = {}
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    conn.row_factory = sqlite3.Row
                    cursor = conn.cursor()
                    
                    cursor.execute("""
                        SELECT 
                            MAX(elapsed_s) as duration_s,
                            AVG(focus_score) as focus_score_avg,
                            MIN(focus_score) as focus_score_min,
                            MAX(focus_score) as focus_score_max,
                            SUM(is_drowsy) as drowsy_s,
                            SUM(phone_detected) as phone_s,
                            SUM(is_looking_away) as away_s,
                            SUM(CASE WHEN posture_ok = 0 THEN 1 ELSE 0 END) as posture_bad_s,
                            MAX(yawn_count) as yawn_count,
                            SUM(CASE WHEN alert_fired != '' THEN 1 ELSE 0 END) as alert_count
                        FROM frame_logs
                        WHERE session_id = ?
                    """, (session_id,))
                    
                    row = cursor.fetchone()
                    if row and row['duration_s'] is not None:
                        summary = dict(row)
                    else:
                        summary = {
                            'duration_s': 0, 'focus_score_avg': 0, 'focus_score_min': 0, 'focus_score_max': 0,
                            'drowsy_s': 0, 'phone_s': 0, 'away_s': 0, 'posture_bad_s': 0,
                            'yawn_count': 0, 'alert_count': 0
                        }
                    
                    summary['end_time'] = end_time
                    summary['notes'] = notes
                    
                    cursor.execute("""
                        UPDATE sessions 
                        SET end_time = ?, duration_s = ?, focus_score_avg = ?, focus_score_min = ?, focus_score_max = ?,
                            drowsy_s = ?, phone_s = ?, away_s = ?, posture_bad_s = ?, yawn_count = ?, alert_count = ?, notes = ?
                        WHERE session_id = ?
                    """, (
                        end_time, summary.get('duration_s', 0), summary.get('focus_score_avg', 0), summary.get('focus_score_min', 0), summary.get('focus_score_max', 0),
                        summary.get('drowsy_s', 0), summary.get('phone_s', 0), summary.get('away_s', 0), summary.get('posture_bad_s', 0), summary.get('yawn_count', 0), summary.get('alert_count', 0), notes,
                        session_id
                    ))
                    conn.commit()
        except sqlite3.Error as e:
            logger.error(f"Failed to end session: {e}")
        return self.get_session_summary(session_id)

    def get_session_summary(self, session_id: str) -> dict:
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    conn.row_factory = sqlite3.Row
                    cursor = conn.cursor()
                    cursor.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,))
                    row = cursor.fetchone()
                    return dict(row) if row else {}
        except sqlite3.Error as e:
            logger.error(f"Failed to get session summary: {e}")
            return {}

    def get_history(self, days: int = 30) -> list[dict]:
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    conn.row_factory = sqlite3.Row
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT * FROM sessions 
                        WHERE start_time >= date('now', ?) 
                        ORDER BY start_time DESC
                    """, (f'-{days} days',))
                    return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Failed to get history: {e}")
            return []

    def get_daily_hours(self, days: int = 7) -> list[dict]:
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    conn.row_factory = sqlite3.Row
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT 
                            date(start_time) as date,
                            SUM(duration_s) / 3600.0 as hours,
                            AVG(focus_score_avg) as avg_focus
                        FROM sessions
                        WHERE start_time >= date('now', ?)
                        GROUP BY date(start_time)
                        ORDER BY date ASC
                    """, (f'-{days} days',))
                    return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"Failed to get daily hours: {e}")
            return []

    def get_streak(self) -> int:
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT DISTINCT date(start_time) 
                        FROM sessions 
                        ORDER BY date(start_time) DESC
                    """)
                    dates = [row[0] for row in cursor.fetchall()]
                    
                    if not dates:
                        return 0
                        
                    streak = 0
                    current_date = datetime.now().date()
                    import datetime as dt
                    date_objs = [dt.datetime.strptime(d, "%Y-%m-%d").date() for d in dates]
                    
                    if date_objs[0] < current_date - dt.timedelta(days=1):
                        return 0
                        
                    check_date = date_objs[0]
                    for d in date_objs:
                        if d == check_date:
                            streak += 1
                            check_date -= dt.timedelta(days=1)
                        else:
                            break
                    return streak
        except Exception as e:
            logger.error(f"Failed to calculate streak: {e}")
            return 0

    def get_all_time_stats(self) -> dict:
        stats = {
            'total_hours': 0.0,
            'total_sessions': 0,
            'best_score': 0.0,
            'avg_daily_hours': 0.0,
            'longest_streak': self.get_streak()
        }
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    conn.row_factory = sqlite3.Row
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT 
                            COUNT(*) as total_sessions,
                            SUM(duration_s) / 3600.0 as total_hours,
                            MAX(focus_score_avg) as best_score
                        FROM sessions
                    """)
                    row = cursor.fetchone()
                    if row:
                        stats['total_sessions'] = row['total_sessions'] or 0
                        stats['total_hours'] = row['total_hours'] or 0.0
                        stats['best_score'] = row['best_score'] or 0.0
                        
                    cursor.execute("SELECT COUNT(DISTINCT date(start_time)) as days FROM sessions")
                    days_row = cursor.fetchone()
                    days = days_row['days'] if days_row else 1
                    days = max(days, 1)
                    stats['avg_daily_hours'] = stats['total_hours'] / days
        except sqlite3.Error as e:
            logger.error(f"Failed to get all time stats: {e}")
        return stats
