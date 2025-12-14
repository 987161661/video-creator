import requests
import feedparser
from typing import List, Dict
from loguru import logger

class Radar:
    def __init__(self):
        self.hn_api = "https://hacker-news.firebaseio.com/v0"
        self.ph_rss = "https://www.producthunt.com/feed"

    def scan_hacker_news(self, limit=5, min_score=100) -> List[Dict]:
        """
        扫描 HackerNews Top Stories，只返回高分内容
        """
        logger.info(f"📡 正在扫描 HackerNews (Top {limit}, Min Score {min_score})...")
        try:
            top_ids = requests.get(f"{self.hn_api}/topstories.json").json()[:limit*2] # 多抓一点以便过滤
        except Exception as e:
            logger.error(f"HN API 连接失败: {e}")
            return []

        candidates = []
        for sid in top_ids:
            if len(candidates) >= limit:
                break
                
            try:
                item = requests.get(f"{self.hn_api}/item/{sid}.json").json()
                if not item or 'url' not in item:
                    continue
                
                score = item.get('score', 0)
                if score < min_score:
                    continue

                logger.success(f"🔥 [HN] 发现热点: {item['title']} (Score: {score})")
                candidates.append({
                    'source': 'HackerNews',
                    'title': item['title'],
                    'url': item['url'],
                    'score': score,
                    'comments_url': f"https://news.ycombinator.com/item?id={sid}"
                })
            except Exception as e:
                logger.warning(f"跳过条目 {sid}: {e}")
        
        return candidates

    def scan_product_hunt(self, limit=5) -> List[Dict]:
        """
        扫描 ProductHunt RSS 获取最新发布的产品
        """
        logger.info(f"🐱 正在扫描 ProductHunt RSS...")
        try:
            feed = feedparser.parse(self.ph_rss)
            candidates = []
            
            for entry in feed.entries[:limit]:
                logger.success(f"🚀 [PH] 发现新品: {entry.title}")
                candidates.append({
                    'source': 'ProductHunt',
                    'title': entry.title,
                    'url': entry.link,
                    'summary': entry.summary, # RSS里通常有简短介绍
                    'score': 0 # RSS不带实时分数，暂置为0
                })
            return candidates
        except Exception as e:
            logger.error(f"ProductHunt RSS 解析失败: {e}")
            return []

    def scan_all(self, limit_per_source=3) -> List[Dict]:
        """
        综合扫描所有源
        """
        results = []
        results.extend(self.scan_hacker_news(limit=limit_per_source))
        results.extend(self.scan_product_hunt(limit=limit_per_source))
        return results
