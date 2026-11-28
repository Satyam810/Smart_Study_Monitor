import random
from typing import Optional
from .session import SessionManager

class ConsistencyTracker:
    """Tracks daily goals, streaks, and study time trends."""
    
    QUOTES = [
        "The secret of getting ahead is getting started.",
        "It always seems impossible until it's done.",
        "Don't watch the clock; do what it does. Keep going.",
        "Success is not final, failure is not fatal.",
        "Believe you can and you're halfway there."
    ]
    
    def __init__(self, session_manager: SessionManager):
        self.session_manager = session_manager
    
    def get_streak(self) -> int:
        return self.session_manager.get_streak()
        
    def get_daily_goal_hours(self, user_config: dict) -> float:
        return float(user_config.get('daily_goal_hours', 2.0))
        
    def get_today_hours(self) -> float:
        daily = self.session_manager.get_daily_hours(days=1)
        if daily and len(daily) > 0:
            val = daily[0].get('hours')
            return float(val) if val is not None else 0.0
        return 0.0
        
    def get_goal_progress(self, user_config: dict) -> float:
        goal = self.get_daily_goal_hours(user_config)
        if goal <= 0:
            return 1.0
        today = self.get_today_hours()
        return min(1.0, today / goal)
        
    def get_weekly_summary(self) -> dict:
        daily = self.session_manager.get_daily_hours(days=7)
        dates = [d.get('date', '') for d in daily]
        hours = [float(d.get('hours') or 0.0) for d in daily]
        scores = [float(d.get('avg_focus') or 0.0) for d in daily]
        return {'dates': dates, 'hours': hours, 'scores': scores}
        
    def get_personal_bests(self) -> dict:
        stats = self.session_manager.get_all_time_stats()
        return {
            'best_score': stats.get('best_score', 0.0),
            'best_day': 'N/A',
            'longest_session': 0.0
        }
        
    def get_motivational_quote(self) -> str:
        return random.choice(self.QUOTES)
        
    def check_milestone(self, elapsed_s: float, focus_score: float) -> Optional[str]:
        minutes = elapsed_s / 60.0
        if 25.0 <= minutes < 25.05 and focus_score > 70:
            return "25 minutes focused! Great job!"
        if 60.0 <= minutes < 60.05:
            return "1 hour reached! Consider a quick break."
        if 120.0 <= minutes < 120.05:
            return "2 hours! Time for a solid break."
        if focus_score > 90 and minutes > 10 and int(minutes) % 15 == 0 and minutes - int(minutes) < 0.05:
            return "Incredible focus! Keep it up."
        return None
