import requests
import random
import xml.etree.ElementTree as ET
from datetime import datetime
from bs4 import BeautifulSoup
from loguru import logger
import re

# Configuration of Sources
SOURCES = {
    "Platform": {
        "Tech Geeks": {
            "Hacker News": {"type": "api_hn", "url": "https://hacker-news.firebaseio.com/v0/topstories.json"},
            "Reddit": {"type": "json_reddit_custom", "url": "https://www.reddit.com"},
            "Product Hunt": {"type": "rss", "url": "https://www.producthunt.com/feed"},
            "GitHub Trending": {"type": "html_github", "url": "https://github.com/trending"},
            "Hugging Face": {"type": "html_hf", "url": "https://huggingface.co/papers"}
        },
        "Social Hot": {
            "Weibo Hot": {"type": "html_weibo", "url": "https://s.weibo.com/top/summary?cate=realtimehot"},
            "Zhihu Hot": {"type": "html_zhihu", "url": "https://www.zhihu.com/billboard"},
            "36Kr": {"type": "html_36kr", "url": "https://36kr.com/newsflashes"},
            "Bilibili Hot": {"type": "api_bilibili", "url": "https://api.bilibili.com/x/web-interface/ranking/v2?rid=0&type=all"},
            "Douyin Hot": {"type": "api_douyin", "url": "https://www.iesdouyin.com/web/api/v2/hotsearch/billboard/word/"}
        },
        "Finance": {
            "WallstreetCN": {"type": "html_wscn", "url": "https://wallstreetcn.com/live/global"},
            "CailianPress": {"type": "html_cls", "url": "https://www.cls.cn/telegraph"}
        },
        "Academic": {
            "ArXiv (CS)": {"type": "rss", "url": "http://export.arxiv.org/rss/cs"},
            "Papers with Code": {"type": "html_pwc", "url": "https://paperswithcode.com/"}
        }
    },
    "Topic": {
        "Technology": ["Hacker News", "Product Hunt", "GitHub Trending", "36Kr"],
        "Programming": ["Reddit", "GitHub Trending", "Hugging Face"],
        "Finance": ["WallstreetCN", "CailianPress", "36Kr"],
        "AI & Data": ["ArXiv (CS)", "Papers with Code", "Hugging Face"],
        "General News": ["Weibo Hot", "Zhihu Hot", "Bilibili Hot"]
    }
}

class RadarService:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
            "Referer": "https://www.google.com/"
        }
        self.timeout = 15

    def get_platforms(self):
        return list(SOURCES["Platform"].keys())

    def get_sources_by_platform(self, platform):
        return list(SOURCES["Platform"].get(platform, {}).keys())

    def get_sources_by_topic(self, topic):
        # Returns a list of source names for the topic
        return SOURCES["Topic"].get(topic, [])

    def scan(self, target_name, count=10, **kwargs):
        """
        Scans the target source.
        """
        results = []
        
        # 1. Resolve Target URL/Type
        target_info = None
        for region in SOURCES["Platform"].values():
            if target_name in region:
                target_info = region[target_name]
                break
        
        if not target_info:
            logger.warning(f"Target {target_name} not found in config, using mock.")
            return self._mock_fetch(target_name, count)

        source_type = target_info['type']
        url = target_info['url']
        
        try:
            if source_type == 'api_hn':
                results = self._fetch_hn(url, count)
            elif source_type == 'json_reddit_custom':
                # Default to 'popular' if not specified or just generic Reddit
                subreddit = kwargs.get('subreddit', 'popular')
                results = self._fetch_reddit(url, count, subreddit=subreddit)
            elif source_type == 'rss':
                results = self._fetch_rss(url, target_name, count)
            elif source_type == 'html_weibo':
                results = self._fetch_weibo(url, count)
            elif source_type == 'html_zhihu':
                results = self._fetch_zhihu(url, count)
            elif source_type == 'html_36kr':
                results = self._fetch_36kr(url, count)
            elif source_type == 'html_github':
                results = self._fetch_github(url, count)
            elif source_type == 'api_bilibili':
                results = self._fetch_bilibili(url, count)
            elif source_type == 'html_pwc':
                results = self._fetch_pwc(url, count)
            elif source_type == 'html_hf':
                results = self._fetch_hf(url, count)
            elif source_type == 'html_wscn':
                results = self._fetch_wscn(url, count)
            elif source_type == 'html_cls':
                results = self._fetch_cls(url, count)
            elif source_type == 'api_douyin':
                results = self._fetch_douyin(url, count)
            else:
                results = self._mock_fetch(target_name, count)
        except Exception as e:
            logger.error(f"Error scanning {target_name}: {e}")
            return self._mock_fetch(target_name, count)

        # Deduplicate results by title
        unique_results = []
        seen_titles = set()
        for r in results:
            t = r['title'].strip().lower()
            if t not in seen_titles:
                seen_titles.add(t)
                unique_results.append(r)
        
        # Re-index IDs
        for i, r in enumerate(unique_results):
            r['id'] = i + 1
            
        return unique_results[:count]

    # --- Fetcher Implementations ---

    def _fetch_hn(self, url, count):
        results = []
        resp = requests.get(url, headers=self.headers, timeout=self.timeout)
        ids = resp.json()[:count]
        for i, item_id in enumerate(ids):
            try:
                item_resp = requests.get(f"https://hacker-news.firebaseio.com/v0/item/{item_id}.json", timeout=5)
                item = item_resp.json()
                results.append({
                    "title": item.get('title'),
                    "url": item.get('url', f"https://news.ycombinator.com/item?id={item_id}"),
                    "heat": f"🔥 {item.get('score', 0)} pts",
                    "time": datetime.fromtimestamp(item.get('time', 0)).strftime('%Y-%m-%d %H:%M'),
                    "source": "Hacker News"
                })
            except:
                continue
        return results

    def _fetch_reddit(self, base_url, count, subreddit="popular"):
        results = []
        # Reddit requires a unique User-Agent
        headers = self.headers.copy()
        headers["User-Agent"] = "python:spammer:v1.0 (by /u/spammer)"
        
        target_url = f"{base_url}/r/{subreddit}/top.json?limit={count*2}"
        
        resp = requests.get(target_url, headers=headers, timeout=self.timeout)
        if resp.status_code != 200:
             # Try without 'r/popular' just in case
             target_url = f"{base_url}/top.json?limit={count*2}"
             resp = requests.get(target_url, headers=headers, timeout=self.timeout)

        data = resp.json()
        posts = data['data']['children']
        for post in posts[:count]:
            p = post['data']
            results.append({
                "title": p.get('title'),
                "url": f"https://reddit.com{p.get('permalink')}",
                "heat": f"🔥 {p.get('ups', 0)}",
                "time": datetime.fromtimestamp(p.get('created_utc', 0)).strftime('%Y-%m-%d %H:%M'),
                "source": f"Reddit ({p.get('subreddit')})"
            })
        return results

    def _fetch_rss(self, url, source_name, count):
        results = []
        try:
            resp = requests.get(url, headers=self.headers, timeout=self.timeout)
            resp.encoding = 'utf-8' 
            
            # Remove potential encoding declaration if it conflicts
            content = resp.content
            
            root = ET.fromstring(content)
            
            # Try RSS 2.0
            items = root.findall('./channel/item')
            if not items:
                # Try RSS 1.0 (RDF)
                items = root.findall('.//{http://purl.org/rss/1.0/}item')
            if not items:
                # Try Atom
                items = root.findall('.//{http://www.w3.org/2005/Atom}entry')

            for item in items[:count]:
                # Title
                title_node = item.find('title')
                if title_node is None:
                    title_node = item.find('{http://www.w3.org/2005/Atom}title')
                title = title_node.text if title_node is not None else "No Title"
                
                # Link
                link = ""
                link_node = item.find('link')
                if link_node is not None:
                    if link_node.text:
                        link = link_node.text
                    elif link_node.get('href'): # Atom style
                        link = link_node.get('href')
                else:
                    link_node = item.find('{http://www.w3.org/2005/Atom}link')
                    if link_node is not None:
                        link = link_node.get('href')

                # Description
                desc = ""
                desc_node = item.find('description')
                if desc_node is None:
                    desc_node = item.find('{http://www.w3.org/2005/Atom}summary')
                if desc_node is not None:
                    desc = desc_node.text

                results.append({
                    "title": title.replace('\n', ' ').strip(),
                    "url": link,
                    "heat": "🔥 New",
                    "time": datetime.now().strftime('%Y-%m-%d %H:%M'),
                    "source": source_name,
                    "summary": desc[:300] + "..." if desc else ""
                })
        except Exception as e:
            logger.error(f"RSS Parse Error for {url}: {e}")
            
        return results

    def _fetch_weibo(self, url, count):
        results = []
        # Weibo often needs a cookie to show full list or avoid redirect
        headers = self.headers.copy()
        headers['Cookie'] = 'SUB=_2AkMSb-f7f8NxqwJRmP0SzGvhZYt1yw_EieKoeMyMJRMxHRl-yT9kqnAbtRB6PTE6_5_t_oX6qH6x_q_q_q_q; _T_WM=1'
        
        resp = requests.get(url, headers=headers, timeout=self.timeout)
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        # New selector might be needed, but usually it's in a table
        # Try finding the main list
        items = soup.select('td.td-02 > a')
        if not items:
            items = soup.select('div.data a') # Fallback for some mobile views

        for item in items[:count]:
            title = item.get_text().strip()
            link = item.get('href')
            if link.startswith('/'):
                link = f"https://s.weibo.com{link}"
            elif link.startswith('javascript'):
                continue
            
            # Heat
            heat = "Hot"
            try:
                heat_node = item.find_parent('td').find_next_sibling('td')
                if heat_node:
                    heat = heat_node.get_text().strip()
            except:
                pass
            
            results.append({
                "title": title,
                "url": link,
                "heat": f"🔥 {heat}",
                "time": datetime.now().strftime('%Y-%m-%d %H:%M'),
                "source": "Weibo Hot"
            })
        return results

    def _fetch_zhihu(self, url, count):
        results = []
        # Try HTML scraping of Billboard which is often more accessible than API
        billboard_url = "https://www.zhihu.com/billboard"
        headers = self.headers.copy()
        headers['Cookie'] = 'd_c0="AAB..."' # Minimal cookie might help, but let's try standard first
        
        try:
            resp = requests.get(billboard_url, headers=headers, timeout=self.timeout)
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # Selector for Billboard items
            items = soup.select('.HotList-item')
            
            for item in items[:count]:
                title_node = item.select_one('.HotList-itemTitle')
                if not title_node: continue
                title = title_node.get_text().strip()
                
                link_node = item.select_one('a.HotList-itemBody')
                link = link_node.get('href') if link_node else ""
                if link and not link.startswith('http'):
                    link = f"https://www.zhihu.com{link}"
                
                heat_node = item.select_one('.HotList-itemMetrics')
                heat = heat_node.get_text().strip() if heat_node else "Hot"
                
                results.append({
                    "title": title,
                    "url": link,
                    "heat": f"🔥 {heat}",
                    "time": datetime.now().strftime('%Y-%m-%d %H:%M'),
                    "source": "Zhihu Hot"
                })
                
            if not results:
                # Fallback to API if HTML fails
                raise Exception("HTML parsing returned no items")
                
        except Exception as e:
            logger.warning(f"Zhihu HTML failed: {e}, trying API...")
            # Fallback to API logic (simplified from before)
            try:
                api_url = "https://www.zhihu.com/api/v3/feed/topstory/hot-lists/total?limit=50&desktop=true"
                resp = requests.get(api_url, headers=self.headers, timeout=self.timeout)
                data = resp.json()
                items = data.get('data', [])
                for item in items[:count]:
                    target = item.get('target', {})
                    title = target.get('title')
                    link = target.get('link_url', f"https://www.zhihu.com/question/{target.get('id')}")
                    heat = item.get('detail_text', 'Hot')
                    results.append({
                        "title": title,
                        "url": link.replace("api.zhihu.com", "www.zhihu.com"),
                        "heat": f"🔥 {heat}",
                        "time": datetime.now().strftime('%Y-%m-%d %H:%M'),
                        "source": "Zhihu Hot"
                    })
            except Exception as api_e:
                logger.error(f"Zhihu API also failed: {api_e}")
                return []
            
        return results

    def _fetch_36kr(self, url, count):
        results = []
        resp = requests.get(url, headers=self.headers, timeout=self.timeout)
        soup = BeautifulSoup(resp.text, 'html.parser')
        # 36Kr Newsflashes: .item-title or .news-item
        items = soup.select('.item-title')
        if not items:
             items = soup.select('a.item-title') 

        for item in items[:count]:
            title = item.get_text().strip()
            link = item.get('href')
            if not link and item.find_parent('a'):
                link = item.find_parent('a').get('href')
                
            if link and not link.startswith('http'):
                link = f"https://36kr.com{link}"
                
            results.append({
                "title": title,
                "url": link,
                "heat": "🔥 News",
                "time": datetime.now().strftime('%Y-%m-%d %H:%M'),
                "source": "36Kr"
            })
        return results
    
    def _fetch_github(self, url, count):
        results = []
        resp = requests.get(url, headers=self.headers, timeout=self.timeout)
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        # GitHub Trending: article.Box-row
        articles = soup.select('article.Box-row')
        for art in articles[:count]:
            h2 = art.select_one('h2 a')
            if not h2: h2 = art.select_one('h1 a')
            if not h2: continue
            
            title = h2.get('href').strip().lstrip('/') # user/repo
            link = f"https://github.com{h2.get('href')}"
            
            desc_node = art.select_one('p')
            desc = desc_node.get_text().strip() if desc_node else ""
            
            stars = "0"
            # Star icon is usually followed by count
            # Try finding the link to stargazers
            stars_link = art.select_one('a[href$="/stargazers"]')
            if stars_link:
                stars = stars_link.get_text().strip()
            
            results.append({
                "title": title,
                "url": link,
                "heat": f"⭐ {stars}",
                "time": datetime.now().strftime('%Y-%m-%d %H:%M'),
                "source": "GitHub Trending",
                "summary": desc
            })
        return results

    def _fetch_bilibili(self, url, count):
        results = []
        resp = requests.get(url, headers=self.headers, timeout=self.timeout)
        data = resp.json()
        items = data.get('data', {}).get('list', [])
        for item in items[:count]:
            title = item.get('title')
            link = item.get('short_link_v2') or item.get('short_link') or f"https://www.bilibili.com/video/{item.get('bvid')}"
            stats = item.get('stat', {})
            view = stats.get('view', 0)
            
            results.append({
                "title": title,
                "url": link,
                "heat": f"▶️ {view}",
                "time": datetime.now().strftime('%Y-%m-%d %H:%M'),
                "source": "Bilibili Hot",
                "summary": item.get('desc', '')
            })
        return results

    def _fetch_pwc(self, url, count):
        results = []
        resp = requests.get(url, headers=self.headers, timeout=self.timeout)
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        # PWC Home: .paper-card
        items = soup.select('.paper-card') 
        if not items:
            items = soup.select('div.row.infinite-item') # Fallback
            
        for item in items[:count]:
            title_node = item.select_one('h1 a') or item.select_one('h2 a') or item.select_one('h3 a')
            if not title_node: continue
            
            title = title_node.get_text().strip()
            link = title_node.get('href')
            if link and not link.startswith('http'):
                link = f"https://paperswithcode.com{link}"
            
            stars = "0"
            stars_node = item.select_one('.badge-secondary')
            if stars_node: stars = stars_node.get_text().strip()
            # Sometimes stars are in a different badge
            if stars == "0":
                 stat_nodes = item.select('.entity-stat')
                 for stat in stat_nodes:
                     if 'stars' in stat.get_text().lower():
                         stars = stat.get_text().strip().split(' ')[0]
                         break

            results.append({
                "title": title,
                "url": link,
                "heat": f"⭐ {stars}",
                "time": datetime.now().strftime('%Y-%m-%d %H:%M'),
                "source": "Papers with Code"
            })
        return results

    def _fetch_hf(self, url, count):
        results = []
        # Hugging Face Papers: https://huggingface.co/papers
        resp = requests.get(url, headers=self.headers, timeout=self.timeout)
        soup = BeautifulSoup(resp.text, 'html.parser')
        
        # Look for article tags
        articles = soup.select('article')
        for art in articles[:count]:
            h3 = art.select_one('h3 a')
            if not h3: continue
            
            title = h3.get_text().strip()
            link = h3.get('href')
            if link and not link.startswith('http'):
                 link = f"https://huggingface.co{link}"
            
            # Upvotes
            # The previous selector div.leading-none caught "Submitted by"
            # Votes are usually in a div with specific border or near the top
            votes = "?"
            # Try finding the element with a heart icon or number
            # Common pattern: div class="... border-gray-100 ..."
            # Or just find the first number that stands alone
            candidates = art.select('div')
            for c in candidates:
                txt = c.get_text().strip()
                if txt.isdigit() and len(txt) < 5:
                    votes = txt
                    break
            
            results.append({
                "title": title,
                "url": link,
                "heat": f"👍 {votes}",
                "time": datetime.now().strftime('%Y-%m-%d %H:%M'),
                "source": "Hugging Face"
            })
        return results
        
    def _fetch_douyin(self, url, count):
        results = []
        try:
            resp = requests.get(url, headers=self.headers, timeout=self.timeout)
            data = resp.json()
            # Structure: data -> word_list -> [ { word: "xxx", hot_value: 123 }, ... ]
            items = data.get('word_list', [])
            
            for item in items[:count]:
                word = item.get('word', '')
                hot = item.get('hot_value', 0)
                
                results.append({
                    "title": word,
                    "url": f"https://www.douyin.com/search/{word}",
                    "heat": f"🔥 {hot}",
                    "time": datetime.now().strftime('%Y-%m-%d %H:%M'),
                    "source": "Douyin Hot"
                })
        except Exception as e:
            logger.error(f"Douyin API Error: {e}")
            return [] # Return empty to show error/skip
            
        return results

    def _fetch_wscn(self, url, count):
        results = []
        # WallstreetCN uses dynamic rendering for live updates, but initial HTML often has data or we can try API.
        # Live API: https://api-one-wscn.wallstcn.com/apiv1/content/lives?channel=global-channel&limit=20
        api_url = "https://api-one-wscn.wallstcn.com/apiv1/content/lives?channel=global-channel&limit=20"
        try:
            resp = requests.get(api_url, headers=self.headers, timeout=self.timeout)
            data = resp.json()
            items = data.get('data', {}).get('items', [])
            for item in items[:count]:
                content = item.get('content_text', '').strip()
                # WSCN lives often don't have titles, just content.
                # We use the first sentence as title.
                title = content.split('】')[1] if '】' in content else content
                if len(title) > 60: title = title[:60] + "..."
                
                link = item.get('uri', '')
                if not link:
                     link = f"https://wallstreetcn.com/live/global" # Generic fallback
                
                score = item.get('score', 0)
                
                results.append({
                    "title": title,
                    "url": link,
                    "heat": f"🔥 {score}",
                    "time": datetime.fromtimestamp(item.get('display_time', 0)).strftime('%Y-%m-%d %H:%M'),
                    "source": "WallstreetCN",
                    "summary": content
                })
        except Exception as e:
            logger.error(f"WSCN API failed: {e}")
            return self._mock_fetch("WallstreetCN", count)
        return results

    def _fetch_cls(self, url, count):
        results = []
        # CailianPress API: https://www.cls.cn/nodeapi/telegraphList?rn=20
        api_url = "https://www.cls.cn/nodeapi/telegraphList?rn=20"
        try:
            resp = requests.get(api_url, headers=self.headers, timeout=self.timeout)
            data = resp.json()
            items = data.get('data', {}).get('roll_data', [])
            for item in items[:count]:
                title = item.get('title', '')
                if not title:
                     content = item.get('content', '')
                     title = content[:50] + "..." if content else "No Title"
                
                link = f"https://www.cls.cn/detail/{item.get('id')}"
                
                results.append({
                    "title": title,
                    "url": link,
                    "heat": "🔥 News",
                    "time": datetime.fromtimestamp(item.get('ctime', 0)).strftime('%Y-%m-%d %H:%M'),
                    "source": "CailianPress",
                    "summary": item.get('content', '')
                })
        except Exception as e:
            logger.error(f"CLS API failed: {e}")
            return self._mock_fetch("CailianPress", count)
        return results

    def _mock_fetch(self, source_name, count):
        """Fallback mock generator for demonstration stability"""
        templates = [
            f"{source_name}: New AI Model Released",
            f"{source_name}: Top 10 Trends in 2025",
            f"{source_name}: Why Python is still King",
            f"{source_name}: Global Market Update",
            f"{source_name}: The Future of Generative Video",
            f"{source_name}: How to build a Startup",
            f"{source_name}: Breaking News on Tech",
            f"{source_name}: Review of Latest Gadgets",
            f"{source_name}: Coding Best Practices",
            f"{source_name}: Interview with CEO",
        ]
        
        results = []
        if count <= len(templates):
            selected = random.sample(templates, count)
        else:
            selected = []
            for i in range(count):
                base = templates[i % len(templates)]
                selected.append(f"{base} (Part {i+1})")

        for i, title in enumerate(selected):
            heat = random.randint(1000, 100000)
            results.append({
                "title": title,
                "url": "https://example.com",
                "heat": f"🔥 {heat}",
                "time": datetime.now().strftime('%Y-%m-%d %H:%M'),
                "source": source_name,
                "summary": "This is a mock summary for demonstration purposes."
            })
        return results
