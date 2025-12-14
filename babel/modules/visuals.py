import os
import random
import requests
from loguru import logger

class Visuals:
    def __init__(self):
        self.api_key = os.getenv("PEXELS_API_KEY")
        self.video_base_url = "https://api.pexels.com/videos/search"
        self.image_base_url = "https://api.pexels.com/v1/search"
        self.inserts_dir = "assets/inserts"
        os.makedirs(self.inserts_dir, exist_ok=True)
    
    def search_video(self, query: str, duration_min=5, count=3) -> list:
        """
        Search for video assets on Pexels
        """
        if not self.api_key:
            logger.warning("PEXELS_API_KEY not configured, using fallback.")
            return []

        headers = {"Authorization": self.api_key}
        params = {
            "query": query,
            "per_page": count,
            "orientation": "portrait", # Portrait mode for mobile
            "size": "medium"
        }
        
        try:
            response = requests.get(self.video_base_url, headers=headers, params=params)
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

    def search_image(self, query: str, count=3) -> list:
        """
        Search for image assets on Pexels (for covers or static clips)
        """
        if not self.api_key:
            return []

        headers = {"Authorization": self.api_key}
        params = {
            "query": query,
            "per_page": count,
            "orientation": "portrait"
        }
        
        try:
            response = requests.get(self.image_base_url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            image_urls = []
            
            for photo in data.get("photos", []):
                # Get large image
                if 'src' in photo and 'large2x' in photo['src']:
                    image_urls.append(photo['src']['large2x'])
                elif 'src' in photo and 'large' in photo['src']:
                     image_urls.append(photo['src']['large'])
            
            return image_urls
        except Exception as e:
            logger.error(f"Pexels image search failed: {e}")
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
