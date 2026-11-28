import json
import logging
import re
import urllib.request
import urllib.error

logger = logging.getLogger(__name__)

class LLMCoach:
    """Generates AI coaching insights from session data using Gemini API."""
    
    def __init__(self):
        self.api_key = None
        self.endpoint = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"
        
    def is_available(self) -> bool:
        return bool(self.api_key)
        
    def configure(self, api_key: str):
        self.api_key = api_key
        
    def generate_insight(self, session_summary: dict, history: list[dict]) -> str:
        """
        Sends session data to Gemini and returns coaching text.
        Returns a fallback message if API unavailable or fails.
        Has a 15-second timeout.
        Strips markdown from response for clean display.
        """
        if not self.is_available():
            return 'Set your Gemini API key in Settings to unlock AI coaching insights.'
            
        prompt = self._build_prompt(session_summary, history)
        
        data = {
            "contents": [{"parts": [{"text": prompt}]}]
        }
        
        req = urllib.request.Request(
            f"{self.endpoint}?key={self.api_key}",
            data=json.dumps(data).encode('utf-8'),
            headers={'Content-Type': 'application/json'},
            method='POST'
        )
        
        try:
            with urllib.request.urlopen(req, timeout=15) as response:
                result = json.loads(response.read().decode('utf-8'))
                
                try:
                    text = result['candidates'][0]['content']['parts'][0]['text']
                    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
                    text = re.sub(r'\*(.*?)\*', r'\1', text)
                    text = re.sub(r'#(.*)', r'\1', text)
                    return text.strip()
                except (KeyError, IndexError) as e:
                    logger.error(f"Unexpected API response format: {e}")
                    return 'AI coaching temporarily unavailable. Check your internet connection.'
                    
        except urllib.error.URLError as e:
            logger.error(f"API request failed: {e}")
            return 'AI coaching temporarily unavailable. Check your internet connection.'
        except Exception as e:
            logger.error(f"Unexpected error in AI coach: {e}")
            return 'AI coaching temporarily unavailable. Check your internet connection.'
    
    def _build_prompt(self, session_summary: dict, history: list[dict]) -> str:
        """Builds the prompt with session stats."""
        duration = round(session_summary.get('duration_s', 0) / 60, 1)
        score = round(session_summary.get('focus_score_avg', 0), 1)
        date = session_summary.get('start_time', 'Unknown')
        drowsy_min = round(session_summary.get('drowsy_s', 0) / 60, 1)
        phone_min = round(session_summary.get('phone_s', 0) / 60, 1)
        away_min = round(session_summary.get('away_s', 0) / 60, 1)
        yawns = session_summary.get('yawn_count', 0)
        
        prev_score = "N/A"
        if history and len(history) > 0:
            prev_score = round(history[0].get('focus_score_avg', 0), 1)
            
        return f"""You are a warm, encouraging study productivity coach for students. 
Analyze this study session and give exactly 3 specific, actionable tips.
Be honest but supportive. Use simple language. Max 160 words total.

Session: {duration} min | Focus Score: {score}/100 | Date: {date}
Drowsy: {drowsy_min} min | Phone: {phone_min} min | Looked Away: {away_min} min
Yawns: {yawns} | Peak focus: N/A
Previous session score: {prev_score}/100

Format your response as 3 numbered tips only. No intro, no outro."""
