import os
import re
import wave
import time
import asyncio
from google import genai
from google.genai import types
from google.api_core import exceptions
from moviepy import *
from loguru import logger

class Voiceover:
    def __init__(self):
        # Initialize Gemini Client
        self.api_key = os.getenv("GEMINI_API_KEY")
        if self.api_key:
            self.client = genai.Client(api_key=self.api_key)
        else:
            self.client = None
            logger.warning("GEMINI_API_KEY not found. Voiceover may fail if not using mocks.")

        # Voice mapping: Maps style to Gemini Voice Names
        # Available Gemini voices: Puck, Charon, Kore, Fenrir, Aoede
        self.voices = {
            "xiaohongshu": "Kore",  # Female, Cheerful? Kore is usually female.
            "tech_blogger": "Fenrir" # Male, Deep? Fenrir is usually male.
        }

    def save_wave_file(self, filename, pcm, channels=1, rate=24000, sample_width=2):
       with wave.open(filename, "wb") as wf:
          wf.setnchannels(channels)
          wf.setsampwidth(sample_width)
          wf.setframerate(rate)
          wf.writeframes(pcm)

    async def generate_audio_with_subtitles(self, text: str, style: str, output_path: str):
        """
        Generate audio using Gemini TTS and return subtitles.
        """
        voice_name = self.voices.get(style, "Kore")
        
        # 简单分句 (支持逗号分割长句)
        # 先按大标点分割
        raw_sentences = re.split(r'([。！？\n])', text)
        raw_sentences = ["".join(i) for i in zip(raw_sentences[0::2], raw_sentences[1::2]) if i[0]]
        if not raw_sentences and text:
            raw_sentences = [text]

        sentences = []
        for s in raw_sentences:
            # 如果句子太长 (>20字)，尝试按逗号进一步分割
            if len(s) > 20:
                sub_parts = re.split(r'([，,])', s)
                # 重新组合：内容+标点
                temp_parts = []
                for i in range(0, len(sub_parts)-1, 2):
                    temp_parts.append(sub_parts[i] + sub_parts[i+1])
                if len(sub_parts) % 2 != 0:
                    temp_parts.append(sub_parts[-1])
                
                sentences.extend([p for p in temp_parts if p.strip()])
            else:
                sentences.append(s)

        final_audio_clips = []
        subtitles = [] # [(start, end, text), ...]
        current_time = 0.0

        temp_files = []

        for i, sentence in enumerate(sentences):
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # 生成单句音频
            temp_file = f"temp_voice_{i}.wav" # Gemini output is typically PCM/WAV friendly
            
            max_retries = 3
            retry_count = 0
            success = False

            while retry_count < max_retries and not success:
                try:
                    logger.info(f"正在生成语音片段 {i} (Gemini): {sentence[:20]}...")
                    
                    if not self.client:
                        raise Exception("Gemini Client not initialized")

                    # Gemini TTS Call
                    response = self.client.models.generate_content(
                        model="gemini-2.5-flash-preview-tts", # As per docs
                        contents=sentence,
                        config=types.GenerateContentConfig(
                            response_modalities=["AUDIO"],
                            speech_config=types.SpeechConfig(
                                voice_config=types.VoiceConfig(
                                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                        voice_name=voice_name,
                                    )
                                )
                            ),
                        )
                    )
                    
                    # Check for audio data
                    if response.candidates and response.candidates[0].content.parts[0].inline_data:
                        audio_data = response.candidates[0].content.parts[0].inline_data.data
                        self.save_wave_file(temp_file, audio_data)
                        success = True
                    else:
                        raise Exception("No audio data returned from Gemini")

                except Exception as e:
                    error_str = str(e)
                    if "429" in error_str or "RESOURCE_EXHAUSTED" in error_str:
                        wait_time = 60 # Default wait time
                        logger.warning(f"触发速率限制 (429)，暂停 {wait_time} 秒后重试... ({retry_count+1}/{max_retries})")
                        # Try to parse retry time from error message if possible, but 60s is safe
                        await asyncio.sleep(wait_time) 
                        retry_count += 1
                    else:
                        logger.error(f"语音生成失败 (片段 {i}): {e}")
                        break # Non-retryable error
            
            if not success:
                logger.warning(f"跳过片段 {i}: {sentence[:10]}...")
                continue

            temp_files.append(temp_file)
            
            # 获取时长
            try:
                clip = AudioFileClip(temp_file)
                duration = clip.duration
                final_audio_clips.append(clip)
                
                subtitles.append({
                    "start": current_time,
                    "end": current_time + duration,
                    "text": sentence
                })
                current_time += duration
            except Exception as e:
                logger.warning(f"音频片段处理失败: {e}")

        # 合并音频
        if final_audio_clips:
            final_audio = concatenate_audioclips(final_audio_clips)
            final_audio.write_audiofile(output_path, logger=None)
            
            # 清理 Clip 对象以释放文件句柄
            for clip in final_audio_clips:
                clip.close()
        
        # 清理临时文件
        for f in temp_files:
            try:
                if os.path.exists(f):
                    os.remove(f)
            except:
                pass

        return subtitles
