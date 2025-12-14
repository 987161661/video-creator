import os
import random
import requests
from moviepy import *
from moviepy import afx
from loguru import logger

class BGMManager:
    def __init__(self, assets_dir="assets/music"):
        self.assets_dir = assets_dir
        os.makedirs(self.assets_dir, exist_ok=True)
        self.default_bgm_url = "https://www.soundhelix.com/examples/mp3/SoundHelix-Song-1.mp3" 

    def get_bgm_clip(self, duration):
        """
        Get background music clip, auto-loop and adjust volume
        """
        music_files = [f for f in os.listdir(self.assets_dir) if f.endswith(('.mp3', '.wav'))]
        
        bgm_path = None
        if music_files:
            bgm_path = os.path.join(self.assets_dir, random.choice(music_files))
            logger.info(f"🎵 Using local BGM: {bgm_path}")
        else:
            default_path = os.path.join(self.assets_dir, "default_bgm.mp3")
            if not os.path.exists(default_path):
                logger.info("Local music not found, downloading default BGM...")
                try:
                    response = requests.get(self.default_bgm_url, stream=True)
                    with open(default_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)
                    bgm_path = default_path
                except Exception as e:
                    logger.warning(f"BGM download failed: {e}")
            else:
                bgm_path = default_path

        if bgm_path and os.path.exists(bgm_path):
            try:
                bgm_clip = AudioFileClip(bgm_path)
                bgm_clip = bgm_clip.with_effects([afx.AudioLoop(duration=duration)])
                bgm_clip = bgm_clip.with_duration(duration)
                bgm_clip = bgm_clip.with_volume_scaled(0.12)
                bgm_clip = bgm_clip.with_effects([afx.AudioFadeOut(duration=2)])
                return bgm_clip
            except Exception as e:
                logger.error(f"BGM processing error: {e}")
                return None
        return None

class SFXManager:
    def __init__(self, assets_dir="assets/sfx"):
        self.assets_dir = assets_dir
        os.makedirs(self.assets_dir, exist_ok=True)
        self.default_sfx_url = "https://actions.google.com/sounds/v1/cartoon/pop.ogg" # Google open sounds

    def get_random_sfx(self):
        """
        Get a random sound effect from assets
        """
        if not os.path.exists(self.assets_dir):
            return None
            
        sfx_files = [f for f in os.listdir(self.assets_dir) if f.endswith(('.mp3', '.wav', '.ogg'))]
        if not sfx_files:
            # Download default SFX if empty
            default_filename = "default_pop.ogg"
            default_path = os.path.join(self.assets_dir, default_filename)
            
            if not os.path.exists(default_path):
                try:
                    logger.info("Downloading default SFX...")
                    headers = {'User-Agent': 'Mozilla/5.0'}
                    response = requests.get(self.default_sfx_url, headers=headers, stream=True)
                    with open(default_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)
                    
                    # Verify file size (prevent HTML error pages)
                    if os.path.getsize(default_path) < 1024:
                         logger.warning("Downloaded SFX too small, likely error. Deleting.")
                         os.remove(default_path)
                         return None
                         
                    sfx_files = [default_filename]
                except Exception as e:
                    logger.warning(f"SFX download failed: {e}")
                    return None
            else:
                 sfx_files = [default_filename]
            
        selected_file = random.choice(sfx_files)
        return os.path.join(self.assets_dir, selected_file)

    def add_sfx_to_audio(self, main_audio, sfx_path, start_time=0):
        """
        Overlay SFX onto main audio (Not used yet, just helper)
        """
        # Logic to be implemented in VideoMaker composition phase
        pass
