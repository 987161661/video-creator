import os
import re
from edge_tts import Communicate
from moviepy import *
from loguru import logger

class Voiceover:
    def __init__(self):
        # 不同的配音角色
        self.voices = {
            "xiaohongshu": "zh-CN-XiaoxiaoNeural", # 活泼女声
            "tech_blogger": "zh-CN-YunxiNeural"    # 稳重男声
        }

    async def generate_audio_with_subtitles(self, text: str, style: str, output_path: str):
        """
        生成语音文件，并返回字幕信息
        """
        voice = self.voices.get(style, "zh-CN-XiaoxiaoNeural")
        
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
            temp_file = f"temp_voice_{i}.mp3"
            try:
                logger.info(f"正在生成语音片段 {i}: {sentence[:20]}...")
                communicate = Communicate(sentence, voice)
                await communicate.save(temp_file)
            except Exception as e:
                logger.error(f"语音生成失败 (片段 {i}): {e}")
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
