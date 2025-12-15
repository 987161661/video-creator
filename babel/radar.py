from babel.modules.radar import RadarService
from typing import List, Dict
from loguru import logger

class Radar:
    def __init__(self):
        self.service = RadarService()

    def scan_hacker_news(self, limit=5, min_score=100) -> List[Dict]:
        """
        Legacy adapter for scan_hacker_news
        """
        logger.info(f"📡 正在扫描 HackerNews (Top {limit})...")
        results = self.service.scan("Hacker News", count=limit*2)
        # Filter by score if possible (heat string parsing)
        filtered = []
        for r in results:
            try:
                # Heat format: "🔥 123 pts"
                score = int(r['heat'].replace('🔥', '').replace('pts', '').strip())
            except:
                score = 0
            
            if score >= min_score:
                filtered.append({
                    'source': 'HackerNews',
                    'title': r['title'],
                    'url': r['url'],
                    'score': score,
                    'comments_url': r['url'] # simplistic
                })
        return filtered[:limit]

    def scan_product_hunt(self, limit=5) -> List[Dict]:
        """
        Legacy adapter for scan_product_hunt
        """
        logger.info(f"🐱 正在扫描 ProductHunt...")
        results = self.service.scan("Product Hunt", count=limit)
        adapted = []
        for r in results:
            adapted.append({
                'source': 'ProductHunt',
                'title': r['title'],
                'url': r['url'],
                'summary': r.get('summary', ''),
                'score': 0
            })
        return adapted

    def scan_all(self, limit_per_source=3) -> List[Dict]:
        """
        Comprehensive scan using the new Service
        """
        results = []
        # We can now scan more than just HN and PH
        # Default mix for the CLI tool
        sources = ["Hacker News", "Product Hunt", "GitHub Trending", "36Kr"]
        
        for src in sources:
            logger.info(f"Scanning {src}...")
            items = self.service.scan(src, count=limit_per_source)
            for item in items:
                results.append({
                    'source': src,
                    'title': item['title'],
                    'url': item['url'],
                    'summary': item.get('summary', ''),
                    'score': item.get('heat', '')
                })
        return results
