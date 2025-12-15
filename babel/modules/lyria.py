import os
import asyncio
import wave
from google import genai
from google.genai import types
from loguru import logger

class LyriaComposer:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        if self.api_key:
            # Use v1alpha for Lyria RealTime as per search results
            self.client = genai.Client(api_key=self.api_key, http_options={'api_version': 'v1alpha'})
        else:
            self.client = None
            logger.warning("GEMINI_API_KEY not found. LyriaComposer will fail.")
        
        self.model = 'models/lyria-realtime-exp'

    async def generate_music(self, prompt: str, output_path: str, duration_seconds: int = 30):
        """
        Generate music using Gemini Lyria RealTime model via WebSockets.
        """
        if not self.client:
            logger.error("LyriaComposer: No API Key")
            return None

        logger.info(f"🎵 Generating music with Lyria: '{prompt}' for {duration_seconds}s...")
        
        # Audio parameters (standard for Lyria)
        channels = 1 # Lyria output is usually mono or stereo? Search said 2 channels in example `wav.fromScratch(2, ...)` but let's check chunks.
        # Actually search result #4 `wav.fromScratch(2, 48000, "16", audioData)` implies stereo 48kHz.
        # But `wave` module in python needs correct params.
        # Let's collect raw PCM first.
        
        audio_chunks_data = []
        
        try:
            async def receive_audio(session):
                while True:
                    async for message in session.receive():
                        if message.server_content and message.server_content.audio_chunks:
                            chunk = message.server_content.audio_chunks[0]
                            audio_chunks_data.append(chunk.data)
                    await asyncio.sleep(0.01)

            async with self.client.aio.live.music.connect(model=self.model) as session:
                # Start receiving task
                # In Python 3.11+ TaskGroup is nice, but let's use asyncio.create_task for compatibility if needed.
                # Project seems to be Python 3.12 (from terminal logs), so TaskGroup is available.
                # However, to keep it simple and avoid nesting issues, let's use create_task.
                
                recv_task = asyncio.create_task(receive_audio(session))

                # Send prompts
                await session.set_weighted_prompts(
                    prompts=[
                        types.WeightedPrompt(text=prompt, weight=1.0),
                    ]
                )
                
                # Config
                await session.set_music_generation_config(
                    config=types.LiveMusicGenerationConfig(bpm=90, temperature=1.0)
                )

                # Play
                await session.play()
                
                # Record for duration
                logger.info(f"Recording music stream for {duration_seconds}s...")
                await asyncio.sleep(duration_seconds)
                
                # Stop (how to stop? closing session context should do it)
                # recv_task.cancel() # We will cancel it after exiting context or explicitly
        
        except Exception as e:
            logger.error(f"Lyria generation failed: {e}")
            return None

        if not audio_chunks_data:
            logger.warning("No audio data received from Lyria.")
            return None

        # Save to WAV
        # Lyria format: 48kHz, 16-bit. 
        # Channels: The cookbook example used 2 channels.
        
        raw_data = b"".join(audio_chunks_data)
        
        try:
            with wave.open(output_path, "wb") as wf:
                wf.setnchannels(2) # Stereo
                wf.setsampwidth(2) # 16-bit = 2 bytes
                wf.setframerate(48000)
                wf.writeframes(raw_data)
            
            logger.success(f"🎵 Music saved to {output_path}")
            return output_path
        except Exception as e:
            logger.error(f"Failed to save WAV: {e}")
            return None
