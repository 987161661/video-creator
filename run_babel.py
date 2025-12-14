import os
import time
from dotenv import load_dotenv
from loguru import logger
from babel.radar import Radar
from babel.fetcher import Fetcher
from babel.transcoder import Transcoder

from babel.video_maker import make_video_sync

# 加载配置
load_dotenv()

# 确保输出目录存在
os.makedirs("output/articles", exist_ok=True)
os.makedirs("output/videos", exist_ok=True)

def main():
    logger.info("🗼 巴别塔引擎 (Babel Tower) 启动...")
    
    # 1. 初始化模块
    radar = Radar()
    fetcher = Fetcher()
    transcoder = Transcoder()

    # 2. 扫描热点
    stories = radar.scan_all(limit_per_source=1) # 调试模式，每种只抓1个，节省时间
    
    if not stories:
        logger.info("未发现符合条件的热点，休息一下...")
        return

    # 3. 循环处理
    for story in stories:
        logger.info(f"Processing [{story['source']}]: {story['title']}")
        
        # 3.1 抓取
        raw_content = fetcher.fetch_content(story['url'])
        
        # 如果是ProductHunt，Jina抓取的内容可能不够丰富，我们可以把RSS里的summary也拼进去
        if story['source'] == 'ProductHunt' and 'summary' in story:
            raw_content = f"Product Summary: {story['summary']}\n\n" + raw_content

        if not raw_content or len(raw_content) < 100:
            logger.warning("内容太短或抓取失败，跳过。")
            continue

        # 3.2 转码
        # ProductHunt 偏向种草，HackerNews 偏向硬核
        if story['source'] == 'ProductHunt':
            styles = ["xiaohongshu"]
        else:
            styles = ["xiaohongshu"] # 暂时只生成小红书风格以测试视频
        
        for style in styles:
            article = transcoder.transcode(story['title'], raw_content, style=style)
            
            # 3.3 保存文章
            safe_title = "".join([c for c in story['title'] if c.isalnum() or c in " -_"])[:50]
            # 文件名前缀加上来源
            prefix = "PH" if story['source'] == "ProductHunt" else "HN"
            article_filename = f"output/articles/[{prefix}] {safe_title}_{style}.md"
            
            with open(article_filename, "w", encoding="utf-8") as f:
                f.write(article)
            
            logger.success(f"✅ 已生成文章: {article_filename}")

            # 3.4 生成视频 (如果是小红书风格)
            if style == "xiaohongshu":
                video_filename = f"output/videos/[{prefix}] {safe_title}_{style}.mp4"
                
                # 专门生成口播文案 (逐字稿)
                logger.info(f"✍️ 正在为 {safe_title} 撰写口播文案...")
                script = transcoder.generate_script(story['title'], raw_content, style=style)
                
                if not script:
                    logger.warning("口播文案生成失败，跳过视频制作。")
                    continue
                
                # 简单的关键词提取：直接用标题 + Technology
                # 去掉非字母字符
                clean_title = "".join([c for c in story['title'] if c.isalnum() or c == " "])
                keywords = f"{clean_title} Technology"
                
                try:
                    logger.info(f"🎥 正在为 {safe_title} 生成视频...")
                    make_video_sync(script, style, keywords, video_filename)
                except Exception as e:
                    logger.error(f"视频生成失败: {e}")
        
        # 避免请求过快
        time.sleep(2)

    logger.info("🎉 所有任务处理完成！")

if __name__ == "__main__":
    main()
