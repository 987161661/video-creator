import requests
from loguru import logger

class Fetcher:
    def fetch_content(self, url: str) -> str:
        """
        使用 Jina Reader 将任意网页转换为干净的 Markdown
        Jina Reader 是一个对 LLM 极度友好的免费服务
        """
        jina_url = f"https://r.jina.ai/{url}"
        logger.info(f"🕷️ 正在抓取并清洗内容: {url}")
        
        try:
            # Jina 不需要 API Key，直接拼 URL 即可
            response = requests.get(jina_url, timeout=30)
            if response.status_code == 200:
                content = response.text
                # 简单截断，避免太长爆 Token
                if len(content) > 10000:
                    content = content[:10000] + "\n...(content truncated)"
                return content
            else:
                logger.error(f"Jina 抓取失败: {response.status_code}")
                return ""
        except Exception as e:
            logger.error(f"抓取异常: {e}")
            return ""
