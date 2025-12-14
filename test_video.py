from babel.video_maker import make_video_sync
from babel.transcoder import Transcoder
import os
from loguru import logger

def test():
    # 模拟一个输入
    title = "Google Vids"
    content = """
    Google has launched Google Vids, an AI-powered video creation app for work. 
    It sits alongside Docs, Sheets, and Slides. 
    It can generate a storyboard from a prompt, suggest scenes, and add stock footage.
    It's designed for employee training, updates, and pitches.
    """
    
    output_video = "output/videos/google_vids_script_test.mp4"
    os.makedirs("output/videos", exist_ok=True)

    # 1. 生成口播稿
    transcoder = Transcoder()
    logger.info("正在生成测试脚本...")
    script = transcoder.generate_script(title, content, style="xiaohongshu")
    
    if not script:
        logger.warning("脚本生成失败，使用默认测试脚本")
        script = """
家人们！打工人有救了！你知道做公司宣传片有多头疼吗？写脚本、找素材、剪辑...没个三五天根本搞不定！

现在谷歌放大招了！直接给你塞了个AI视频神器进办公全家桶！它就是Google Vids！跟文档表格幻灯片平起平坐！

你只要动动嘴皮子说需求，AI立马给你生成分镜脚本！连素材库都帮你配好现成视频！什么员工培训、项目汇报、产品推介...分分钟搞定！

再也不用求着设计部加班了！打工人的摸鱼时间这不就来了吗？想知道具体怎么玩的，赶紧点赞！评论区喊"求教程"的姐妹多的话，我下期手把手教你们薅羊毛！
        """.strip()

    logger.info(f"生成的脚本内容:\n{script}")

    # 2. 制作视频
    logger.info("开始生成视频...")
    # 关键词用 "technology office"
    make_video_sync(script, "xiaohongshu", "technology office", output_video)

if __name__ == "__main__":
    test()
