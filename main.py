"""
main.py - Smart Study Monitor
Entry point. Initializes the app and launches the GUI.
"""
import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from utils.logger import get_logger
from utils.camera import CameraManager
from analytics.session import SessionManager  
from analytics.focus_score import FocusScoreTracker
from analytics.consistency import ConsistencyTracker
from audio.alarm_manager import AlarmManager
from config import DB_PATH, USER_CONFIG_PATH, DATA_DIR, CAMERA_INDEX, CAMERA_WIDTH, CAMERA_HEIGHT

import customtkinter as ctk
from ui.onboarding import load_user_config, save_user_config, DEFAULT_CONFIG, OnboardingWizard

logger = get_logger('main')

def main():
    logger.info('Starting Smart Study Monitor')
    
    # Set CustomTkinter appearance
    ctk.set_appearance_mode('dark')
    ctk.set_default_color_theme('blue')
    
    # Load user config
    config = load_user_config(USER_CONFIG_PATH)
    
    # Initialize core services
    session_manager = SessionManager(DB_PATH)
    alarm_manager = AlarmManager(user_name=config.get('user_name', 'Friend'))
    alarm_manager.set_mode(config.get('audio_mode', 'tts'))
    alarm_manager.set_volume(config.get('tts_volume', 0.9))
    alarm_manager.load_assignments(DATA_DIR / 'audio_assignments.json')
    
    # Import dashboard here to avoid circular imports at module level
    from ui.dashboard import Dashboard
    
    # Create main window
    root = ctk.CTk()
    root.title('Smart Study Monitor')
    root.geometry('1200x750')
    root.minsize(1000, 650)
    
    # Show onboarding if first run
    if not config.get('onboarding_complete', False):
        def on_onboarding_complete(new_config):
            save_user_config(USER_CONFIG_PATH, new_config)
            config.update(new_config)
            alarm_manager.set_user_name(new_config.get('user_name', 'Friend'))
            alarm_manager.set_mode(new_config.get('audio_mode', 'tts'))
            app.initialize_with_config(new_config)
        
        wizard = OnboardingWizard(root, on_onboarding_complete)
        wizard.grab_set()
    
    # Launch dashboard
    app = Dashboard(
        root,
        session_manager=session_manager,
        alarm_manager=alarm_manager,
        user_config=config,
    )
    app.pack(fill='both', expand=True)
    
    # Handle clean shutdown
    def on_close():
        logger.info('Shutting down Smart Study Monitor')
        alarm_manager.stop_all()
        app.stop_session()
        root.destroy()
    
    root.protocol('WM_DELETE_WINDOW', on_close)
    logger.info('GUI launched successfully')
    root.mainloop()

if __name__ == '__main__':
    main()
