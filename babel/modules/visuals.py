import os
import random
import requests
from loguru import logger

class Visuals:
    def __init__(self):
        self.pexels_api_key = os.getenv("PEXELS_API_KEY")
        self.pixabay_api_key = os.getenv("PIXABAY_API_KEY")
        
        self.pexels_video_url = "https://api.pexels.com/videos/search"
        self.pexels_image_url = "https://api.pexels.com/v1/search"
        
        self.pixabay_image_url = "https://pixabay.com/api/"
        self.pixabay_video_url = "https://pixabay.com/api/videos/"
        
        self.inserts_dir = "assets/inserts"
        os.makedirs(self.inserts_dir, exist_ok=True)
    
    def search_video(self, query: str, duration_min=5, count=3) -> list:
        """
        Search for video assets on Pexels and Pixabay
        """
        urls = []
        
        # Pexels Search
        if self.pexels_api_key:
            urls.extend(self._search_pexels_video(query, count))
        else:
            logger.warning("PEXELS_API_KEY not configured.")

        # Pixabay Search
        if self.pixabay_api_key:
            urls.extend(self._search_pixabay_video(query, count))
        else:
            logger.warning("PIXABAY_API_KEY not configured.")
            
        if not urls:
            logger.warning("No video sources available or no results found.")
            return []
            
        random.shuffle(urls)
        return urls[:count]

    def search_image(self, query: str, count=3) -> list:
        """
        Search for image assets on Pexels and Pixabay
        """
        urls = []
        
        # Pexels Search
        if self.pexels_api_key:
            urls.extend(self._search_pexels_image(query, count))
            
        # Pixabay Search
        if self.pixabay_api_key:
            urls.extend(self._search_pixabay_image(query, count))
            
        random.shuffle(urls)
        return urls[:count]

    def _search_pexels_video(self, query: str, count: int) -> list:
        headers = {"Authorization": self.pexels_api_key}
        params = {
            "query": query,
            "per_page": count,
            "orientation": "portrait",
            "size": "medium"
        }
        try:
            response = requests.get(self.pexels_video_url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            video_urls = []
            for video in data.get("videos", []):
                files = video.get("video_files", [])
                # Prioritize HD
                target_file = next((f for f in files if f['width'] >= 720), files[0] if files else None)
                if target_file:
                    video_urls.append(target_file['link'])
            return video_urls
        except Exception as e:
            logger.error(f"Pexels video search failed: {e}")
            return []

    def _search_pixabay_video(self, query: str, count: int) -> list:
        params = {
            "key": self.pixabay_api_key,
            "q": query,
            "per_page": count,
            "orientation": "vertical", # Pixabay uses 'vertical' for portrait
            "video_type": "film"
        }
        try:
            response = requests.get(self.pixabay_video_url, params=params)
            response.raise_for_status()
            data = response.json()
            video_urls = []
            for hit in data.get("hits", []):
                videos = hit.get("videos", {})
                # Prioritize medium or large
                if "medium" in videos:
                    video_urls.append(videos["medium"]["url"])
                elif "large" in videos:
                    video_urls.append(videos["large"]["url"])
                elif "small" in videos:
                    video_urls.append(videos["small"]["url"])
            return video_urls
        except Exception as e:
            logger.error(f"Pixabay video search failed: {e}")
            return []

    def _search_pexels_image(self, query: str, count: int) -> list:
        headers = {"Authorization": self.pexels_api_key}
        params = {
            "query": query,
            "per_page": count,
            "orientation": "portrait"
        }
        try:
            response = requests.get(self.pexels_image_url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            image_urls = []
            for photo in data.get("photos", []):
                if 'src' in photo and 'large2x' in photo['src']:
                    image_urls.append(photo['src']['large2x'])
                elif 'src' in photo and 'large' in photo['src']:
                    image_urls.append(photo['src']['large'])
            return image_urls
        except Exception as e:
            logger.error(f"Pexels image search failed: {e}")
            return []

    def _search_pixabay_image(self, query: str, count: int) -> list:
        params = {
            "key": self.pixabay_api_key,
            "q": query,
            "per_page": count,
            "orientation": "vertical",
            "image_type": "photo"
        }
        try:
            response = requests.get(self.pixabay_image_url, params=params)
            response.raise_for_status()
            data = response.json()
            image_urls = []
            for hit in data.get("hits", []):
                if "largeImageURL" in hit:
                    image_urls.append(hit["largeImageURL"])
            return image_urls
        except Exception as e:
            logger.error(f"Pixabay image search failed: {e}")
            return []

    def get_local_inserts(self, count=1):
        """
        Get random local insert clips (memes, transitions, etc.)
        """
        if not os.path.exists(self.inserts_dir):
            return []
            
        files = [f for f in os.listdir(self.inserts_dir) if f.endswith(('.mp4', '.mov', '.gif'))]
        if not files:
            return []
            
        selected = random.sample(files, min(count, len(files)))
        return [os.path.join(self.inserts_dir, f) for f in selected]

    def download_file(self, url: str, output_path: str):
        try:
            response = requests.get(url, stream=True)
            with open(output_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            return output_path
        except Exception as e:
            logger.error(f"Download failed: {e}")
            return None
