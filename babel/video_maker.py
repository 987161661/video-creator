import os
import asyncio
import random
from moviepy import *
from moviepy import afx, vfx
from loguru import logger
from dotenv import load_dotenv

from babel.modules.voice import Voiceover
from babel.modules.visuals import Visuals
from babel.modules.audio import BGMManager, SFXManager
from babel.modules.thumbnail import ThumbnailGenerator
from babel.modules.lyria import LyriaComposer

load_dotenv()

class VideoMaker:
    def __init__(self):
        self.voiceover = Voiceover()
        self.visuals = Visuals()
        self.bgm_manager = BGMManager()
        self.sfx_manager = SFXManager()
        self.thumbnail_generator = ThumbnailGenerator()
        self.lyria_composer = LyriaComposer()
        
        # Font setup
        self.font_path = "C:/Windows/Fonts/msyhbd.ttc" 
        if not os.path.exists(self.font_path):
             self.font_path = "C:/Windows/Fonts/msyh.ttc"
        if not os.path.exists(self.font_path):
             self.font_path = "C:/Windows/Fonts/simhei.ttf"

    def zoom_in_effect(self, clip, zoom_ratio=0.04):
        """
        Ken Burns effect (Slow Zoom)
        """
        return clip.resized(lambda t: 1 + zoom_ratio * (t / clip.duration))

    async def create_video(self, text: str, style: str, keywords: str, output_file: str):
        logger.info(f"🎬 Start Video Production: {output_file}")
        
        # 1. Generate Voiceover & Subtitles
        audio_path = output_file.replace(".mp4", ".mp3")
        text_processed = text[:500]
        subtitles = await self.voiceover.generate_audio_with_subtitles(text_processed, style, audio_path)
        
        # 2. Prepare Visual Assets (Pexels + Local Inserts)
        video_clips = []
        
        # Search Pexels
        video_urls = self.visuals.search_video(keywords, count=3)
        # Get Local Inserts
        local_inserts = self.visuals.get_local_inserts(count=2)
        
        # Download Pexels videos
        downloaded_videos = []
        for i, url in enumerate(video_urls):
            tmp_vid = f"temp_vid_{i}.mp4"
            if self.visuals.download_file(url, tmp_vid):
                downloaded_videos.append(tmp_vid)
        
        # Mix assets (Shuffle Pexels and Inserts)
        all_visual_assets = downloaded_videos + local_inserts
        random.shuffle(all_visual_assets)
        
        if not all_visual_assets:
            logger.info("Using solid color background...")
            clip = ColorClip(size=(720, 1280), color=(100,50,50), duration=10)
            video_clips.append(clip)
        else:
            logger.info(f"Processing {len(all_visual_assets)} visual clips...")
            for asset_path in all_visual_assets:
                try:
                    clip = VideoFileClip(asset_path)
                    
                    # Aspect Fill Logic
                    target_w, target_h = 720, 1280
                    ratio_target = target_w / target_h
                    ratio_clip = clip.w / clip.h
                    
                    if ratio_clip > ratio_target:
                        new_h = target_h
                        new_w = int(clip.w * (target_h / clip.h))
                        clip = clip.resized(height=new_h)
                        clip = clip.cropped(x_center=new_w/2, width=target_w)
                    else:
                        new_w = target_w
                        new_h = int(clip.h * (target_w / clip.w))
                        clip = clip.resized(width=new_w)
                        clip = clip.cropped(y_center=new_h/2, height=target_h)
                        
                    clip = clip.resized(new_size=(target_w, target_h))
                    
                    # Apply Ken Burns
                    clip = self.zoom_in_effect(clip)
                    
                    video_clips.append(clip)
                except Exception as e:
                    logger.warning(f"Failed to process clip {asset_path}: {e}")

        # 3. Compose Base Video
        if not video_clips:
             logger.error("No valid video clips created.")
             return

        audio_clip = AudioFileClip(audio_path)
        duration = audio_clip.duration
        
        final_video_clips = []
        # Calculate start times for SFX placement
        clip_start_times = []
        current_video_time = 0
        
        # We need enough clips to cover 'duration' considering 1s overlap
        # Approximate needed raw duration = duration + (num_clips * 1)
        # We loop until we cover it.
        
        while current_video_time < duration:
            for clip in video_clips:
                # Add CrossFade
                sub_clip = clip.with_effects([vfx.CrossFadeIn(1)])
                final_video_clips.append(sub_clip)
                
                # Track start time of this clip in the timeline
                if len(final_video_clips) == 1:
                    clip_start = 0
                else:
                    # Starts 1s before the previous one ends? 
                    # No, concatenate with padding=-1 means it overlaps the END of previous.
                    # So it starts at (Previous_Start + Previous_Duration - 1)
                    prev_start = clip_start_times[-1]
                    prev_dur = final_video_clips[-2].duration
                    clip_start = prev_start + prev_dur - 1
                
                clip_start_times.append(clip_start)
                
                # Update coverage
                current_video_time = clip_start + sub_clip.duration
                
                if current_video_time >= duration:
                    break
            if current_video_time >= duration:
                break
        
        base_video = concatenate_videoclips(final_video_clips, method="compose", padding=-1)
        
        # 4. Audio Mixing (Voice + BGM + SFX)
        final_audio = audio_clip
        
        # BGM (Use Lyria if available, else fallback to BGMManager)
        lyria_bgm_path = "assets/music/generated_lyria.wav"
        
        # Create prompt for Lyria based on keywords/style
        lyria_prompt = f"background music, {style}, {keywords}"
        generated_bgm = await self.lyria_composer.generate_music(lyria_prompt, lyria_bgm_path, duration_seconds=int(duration)+5)
        
        if generated_bgm and os.path.exists(generated_bgm):
             try:
                 bgm_clip = AudioFileClip(generated_bgm)
                 # Loop if shorter (though we generated enough), trim if longer
                 if bgm_clip.duration < duration:
                     bgm_clip = afx.audio_loop(bgm_clip, duration=duration)
                 bgm_clip = bgm_clip.subclipped(0, duration)
                 bgm_clip = bgm_clip.with_volume_scaled(0.15) # Low volume for background
             except Exception as e:
                 logger.warning(f"Failed to load Lyria BGM: {e}")
                 bgm_clip = self.bgm_manager.get_bgm_clip(duration)
        else:
             bgm_clip = self.bgm_manager.get_bgm_clip(duration)

        audio_layers = [audio_clip]
        if bgm_clip:
            audio_layers.append(bgm_clip)
            
        # SFX at transitions
        for i, start_time in enumerate(clip_start_times):
            if i == 0: continue # Skip start
            
            # Don't add SFX if it's past the audio duration
            if start_time > duration: 
                continue
                
            sfx_path = self.sfx_manager.get_random_sfx()
            if sfx_path:
                try:
                    sfx = AudioFileClip(sfx_path).with_start(start_time)
                    sfx = sfx.with_volume_scaled(0.3)
                    audio_layers.append(sfx)
                except Exception as e:
                    logger.warning(f"SFX error: {e}")
        
        if len(audio_layers) > 1:
            final_audio = CompositeAudioClip(audio_layers)
            
        base_video = base_video.with_audio(final_audio)
        base_video = base_video.with_duration(duration)

        # 5. Generate Subtitles
        subtitle_clips = []
        for sub in subtitles:
            display_text = sub['text'] + "\n"
            txt_clip = TextClip(
                text=display_text,
                font=self.font_path,
                font_size=38,
                color='#FFD700',
                stroke_color='black',
                stroke_width=2,
                method='caption',
                size=(680, None),
                text_align='center',
                interline=10
            )
            txt_clip = txt_clip.with_start(sub['start']).with_end(sub['end'])
            txt_clip = txt_clip.with_position(('center', 920))
            subtitle_clips.append(txt_clip)

        final = CompositeVideoClip([base_video] + subtitle_clips)
        
        # 6. Export Video
        final.write_videofile(output_file, fps=24, codec="libx264", audio_codec="aac")
        logger.success(f"✅ Video Created: {output_file}")
        
        # 7. Generate Cover (Thumbnail)
        cover_path = output_file.replace(".mp4", ".jpg")
        # Try to use the first downloaded video frame or search for an image
        bg_image = None
        
        # Strategy 1: Search for a dedicated image
        image_urls = self.visuals.search_image(keywords, count=1)
        if image_urls:
            temp_img = "temp_cover_bg.jpg"
            if self.visuals.download_file(image_urls[0], temp_img):
                bg_image = temp_img
        
        # Strategy 2: If no image, use the first video clip's first frame
        if not bg_image and downloaded_videos:
            try:
                # Extract frame from first video
                # Note: This is complex without saving, so we skip for now or rely on image search
                pass 
            except:
                pass

        # Generate the cover
        # Use first 10-15 chars of text as title if keywords are too short
        title = keywords if len(keywords) > 5 else text[:15]
        subtitle_text = "点击观看完整视频" # Click to watch
        
        self.thumbnail_generator.create_cover(title, subtitle_text, bg_image, cover_path)
        
        # Cleanup
        for f in downloaded_videos:
            try:
                os.remove(f)
            except:
                pass
        if bg_image and os.path.exists(bg_image):
            try:
                os.remove(bg_image)
            except:
                pass

def make_video_sync(text, style, keywords, output_file):
    maker = VideoMaker()
    asyncio.run(maker.create_video(text, style, keywords, output_file))
