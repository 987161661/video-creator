import requests
from loguru import logger
from bs4 import BeautifulSoup

class Fetcher:
    def fetch_content(self, url: str) -> str:
        """
        Attempts to fetch clean content from a URL.
        Strategy 1: Jina Reader (LLM-friendly markdown).
        Strategy 2: Direct fetch with BeautifulSoup fallback.
        """
        # Strategy 1: Jina Reader
        jina_url = f"https://r.jina.ai/{url}"
        logger.info(f"🕷️ Trying Jina Reader: {url}")
        
        try:
            response = requests.get(jina_url, timeout=15)
            if response.status_code == 200 and len(response.text) > 100:
                content = response.text
                if len(content) > 10000:
                    content = content[:10000] + "\n...(content truncated)"
                return content
            else:
                logger.warning(f"Jina failed (Status {response.status_code}), trying direct fetch...")
        except Exception as e:
            logger.warning(f"Jina error: {e}, trying direct fetch...")

        # Strategy 2: Direct Fetch
        logger.info(f"🕷️ Trying Direct Fetch: {url}")
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
                "Referer": "https://www.google.com/"
            }
            resp = requests.get(url, headers=headers, timeout=15)
            if resp.status_code == 200:
                resp.encoding = resp.apparent_encoding
                soup = BeautifulSoup(resp.text, 'html.parser')
                
                # Remove scripts and styles
                for script in soup(["script", "style", "nav", "footer", "header", "iframe", "noscript"]):
                    script.decompose()

                # Get text
                text = soup.get_text(separator='\n')
                
                # Simple cleanup
                lines = (line.strip() for line in text.splitlines())
                chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                clean_text = '\n'.join(chunk for chunk in chunks if chunk)
                
                if len(clean_text) > 10000:
                    clean_text = clean_text[:10000] + "\n...(content truncated)"
                
                return clean_text
            else:
                logger.error(f"Direct fetch failed: {resp.status_code}")
                return ""
        except Exception as e:
            logger.error(f"Direct fetch exception: {e}")
            return ""

