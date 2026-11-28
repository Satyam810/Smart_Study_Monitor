import random
import threading
import queue
import logging
from typing import Optional

try:
    import pyttsx3
    HAS_PYTTSX3 = True
except ImportError:
    HAS_PYTTSX3 = False

logger = logging.getLogger(__name__)

MESSAGES = {
    'drowsy_soft':     ['Hey {name}, stay focused.', 'Eyes open, {name}. Keep going.'],
    'drowsy_hard':     ['Wake up {name}! You are falling asleep. Sit up straight.',
                        '{name}, wake up! Splash some water on your face.'],
    'face_absent':     ['Please come back to your desk, {name}.', 
                        'Stay in front of the camera, {name}.'],
    'phone':           ['Put your phone away, {name}. Stay committed.',
                        'Your future matters more than your phone, {name}.'],
    'yawn_tired':      ['You have yawned several times, {name}. Consider a short break.',
                        'Feeling sleepy, {name}? A 2-minute break might help.'],
    'head_away':       ['Eyes on your work, {name}.',
                        'Hey {name}, look at your screen.'],
    'posture':         ['Sit up straight, {name}. Good posture keeps you alert.',
                        'You are leaning too close to the screen, {name}. Sit back.'],
    'focus_drop':      ['Your focus is dropping, {name}. Take a breath and refocus.',
                        'Stay strong, {name}. You are almost there.'],
    'milestone_25':    ['Amazing, {name}! 25 minutes of pure focus. Keep it up!'],
    'milestone_60':    ['One full hour of studying, {name}! You are doing great!'],
    'break_time':      ['Time for a break, {name}. Step away, breathe, and come back refreshed.',
                        'Break time, {name}. Drink some water and rest your eyes.'],
    'session_start':   ['Study session started. Good luck, {name}!'],
    'session_end':     ['Session complete, {name}. Well done!'],
    'focus_mode_on':   ['Focus mode activated. All sounds are off. Study well, {name}!'],
    'focus_mode_off':  ['Focus mode ended. Here is your session summary, {name}.'],
}

class TTSEngine:
    """Thread-safe offline TTS using pyttsx3. Runs in background thread."""
    
    def __init__(self):
        self.user_name = "Friend"
        self.rate = 150
        self.volume = 1.0
        
        self._queue = queue.PriorityQueue()
        self._stop_event = threading.Event()
        self._speaking = False
        self._engine = None
        
        if not HAS_PYTTSX3:
            logger.warning("pyttsx3 not installed. TTSEngine will be a no-op.")
        
        self._worker_thread = threading.Thread(target=self._worker, daemon=True)
        self._worker_thread.start()
        
    def configure(self, rate: int, volume: float, user_name: str) -> None:
        self.rate = rate
        self.volume = volume
        self.user_name = user_name
        
    def speak(self, text: str, priority: int = 0) -> None:
        if not HAS_PYTTSX3:
            return
            
        # If text matches a predefined key, use a random message
        if text in MESSAGES:
            template = random.choice(MESSAGES[text])
            spoken_text = template.format(name=self.user_name)
        else:
            spoken_text = text.format(name=self.user_name) if '{name}' in text else text
            
        # PriorityQueue uses lowest number first, so use negative for high priority
        queue_priority = -priority 
        self._queue.put((queue_priority, spoken_text))
        
    def is_speaking(self) -> bool:
        return self._speaking
        
    def stop(self) -> None:
        if self._engine:
            try:
                self._engine.stop()
            except Exception as e:
                logger.debug(f"Error stopping TTS engine: {e}")
        
        # Clear queue
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
                
    def shutdown(self) -> None:
        self.stop()
        self._stop_event.set()
        
        # Send a dummy item to wake up the worker
        self._queue.put((0, ""))
        self._worker_thread.join(timeout=2.0)
        
    def _worker(self) -> None:
        if not HAS_PYTTSX3:
            return
            
        try:
            self._engine = pyttsx3.init()
        except Exception as e:
            logger.error(f"Failed to initialize pyttsx3: {e}")
            return
            
        while not self._stop_event.is_set():
            try:
                priority, text = self._queue.get(timeout=1.0)
                if self._stop_event.is_set() or not text:
                    continue
                    
                self._speaking = True
                try:
                    self._engine.setProperty('rate', self.rate)
                    self._engine.setProperty('volume', self.volume)
                    self._engine.say(text)
                    self._engine.runAndWait()
                except Exception as e:
                    logger.error(f"Error during speech synthesis: {e}")
                finally:
                    self._speaking = False
                    
            except queue.Empty:
                continue
