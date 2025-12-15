import requests
import json
import os

class LLMClient:
    def __init__(self, api_key, base_url, model_name="default"):
        self.api_key = api_key
        self.base_url = base_url
        self.model_name = model_name

    def generate(self, prompt, system_prompt="You are a helpful assistant."):
        """
        Generic generation using OpenAI-compatible API or Gemini API.
        Returns the content string.
        """
        if not self.api_key or not self.base_url:
            raise ValueError("API Key and Base URL are required.")

        # Normalize URL
        url = self.base_url.rstrip('/')
        
        # 1. Gemini Handling
        if 'googleapis.com' in url:
            # Gemini JSON mode is tricky via REST, often easier to use simple text generation
            # URL: https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key=API_KEY
            # We assume the user put the base like "https://generativelanguage.googleapis.com"
            # We need to pick a model. If model_name is "default", try to discover models or use a list
            models_to_try = [self.model_name]
            
            if self.model_name == "default":
                # Attempt to fetch available models from API
                try:
                    list_url = f"{url}/v1beta/models?key={self.api_key}"
                    list_resp = requests.get(list_url, timeout=5)
                    if list_resp.status_code == 200:
                        data = list_resp.json()
                        # Extract clean names like 'gemini-1.5-flash' from 'models/gemini-1.5-flash'
                        candidates = [
                            m['name'].replace('models/', '') 
                            for m in data.get('models', []) 
                            if 'gemini' in m['name'] and 'vision' not in m['name'] and 'generateContent' in str(m)
                        ]
                        # Prioritize: Flash -> Pro -> others
                        flash_models = sorted([m for m in candidates if 'flash' in m], reverse=True)
                        pro_models = sorted([m for m in candidates if 'pro' in m], reverse=True)
                        other_models = [m for m in candidates if m not in flash_models and m not in pro_models]
                        
                        models_to_try = flash_models + pro_models + other_models
                except:
                    pass
                
                # Fallback list if discovery failed or returned empty
                if not models_to_try or models_to_try == ["default"]:
                     models_to_try = ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-1.0-pro", "gemini-pro"]
            else:
                models_to_try = [self.model_name]
                # Comprehensive Fallback List for Gemini
                # If specific version fails, try variants
                if "gemini" in self.model_name:
                    base_variants = [
                        "gemini-1.5-flash", "gemini-1.5-flash-001", "gemini-1.5-flash-002", "gemini-1.5-flash-8b",
                        "gemini-1.5-pro", "gemini-1.5-pro-001", "gemini-1.5-pro-002",
                        "gemini-1.0-pro", "gemini-pro"
                    ]
                    # Add unique variants that aren't the primary one
                    for v in base_variants:
                        if v != self.model_name and v not in models_to_try:
                            models_to_try.append(v)

            def attempt_generate(m):
                # Try v1beta first, then v1
                versions = ['v1beta', 'v1']
                last_err = None
                
                for v in versions:
                    target_url = f"{url}/{v}/models/{m}:generateContent?key={self.api_key}"
                    payload = {
                        "contents": [{
                            "parts": [{"text": f"{system_prompt}\n\n{prompt}"}]
                        }]
                    }
                    try:
                        resp = requests.post(target_url, json=payload, timeout=60)
                        if resp.status_code == 404:
                            last_err = resp
                            continue # Try next version
                        return resp # Return success or other error
                    except Exception as e:
                        last_err = e
                
                # Return the last response or error
                if isinstance(last_err, requests.Response):
                    return last_err
                raise last_err if last_err else Exception("Unknown error")

            last_exception = None
            for m in models_to_try:
                try:
                    resp = attempt_generate(m)
                    if resp.status_code == 404:
                        # Model not found, try next
                        last_exception = Exception(f"Model {m} not found (404)")
                        continue
                    
                    resp.raise_for_status()
                    data = resp.json()
                    return data['candidates'][0]['content']['parts'][0]['text']
                except Exception as e:
                    last_exception = e
                    # If it's not a 404 (e.g. 403, 500), we might want to stop or continue? 
                    # Usually 403 means quota or auth, so switching model might not help unless it's a model-specific permission.
                    # But for safety, let's log and continue if possible, or just fail if it's auth.
                    if "403" in str(e) or "401" in str(e):
                        raise e # Stop immediately for auth errors
            
            # If we exhausted all models
            raise Exception(f"Gemini API Error: All models failed. Last error: {str(last_exception)}")

        # 2. OpenAI Compatible Handling (DeepSeek, Qwen, Grok, etc.)
        else:
            # Standard: /v1/chat/completions
            if not url.endswith('/v1'):
                 if url.endswith('/chat/completions'):
                     pass # User provided full path
                 else:
                     url = f"{url}/v1"
            
            if not url.endswith('/chat/completions'):
                target_url = f"{url}/chat/completions"
            else:
                target_url = url

            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }

            # Model name guessing if default
            model = self.model_name
            if model == "default":
                # Try to guess based on URL
                if "deepseek" in url: model = "deepseek-chat"
                elif "aliyun" in url: model = "qwen-turbo" # or qwen-plus
                elif "bigmodel" in url: model = "glm-4"
                elif "x.ai" in url: model = "grok-beta"
                else: model = "gpt-3.5-turbo" # Fallback

            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7
            }

            try:
                resp = requests.post(target_url, headers=headers, json=payload, timeout=60)
                resp.raise_for_status()
                data = resp.json()
                return data['choices'][0]['message']['content']
            except Exception as e:
                # Try to read response text for better error
                err_msg = str(e)
                try:
                    if 'resp' in locals():
                        err_msg += f" - {resp.text}"
                except:
                    pass
                raise Exception(f"API Request Error: {err_msg}")

    def analyze_topic(self, topic, url=""):
        """
        Specialized method for topic analysis returning JSON.
        """
        system_prompt = """
        You are an expert content strategist and viral marketing analyst. 
        Your task is to analyze a given topic and return a structured JSON response.
        
        The JSON must have this exact structure:
        {
            "viral_score": <int 0-100>,
            "target_audience": [<string>, <string>, ...],
            "emotions": [<string>, <string>, ...],
            "angles": [
                {
                    "id": 1,
                    "title": "<Catchy Title 1>",
                    "type": "<Type e.g. Education/Controversy/Story>",
                    "score": "<Star Rating e.g. ⭐⭐⭐⭐>",
                    "reasoning": "<Short reason why this works>"
                },
                ... (3 angles total)
            ]
        }
        Only return the JSON object, no markdown formatting.
        """
        
        user_prompt = f"Analyze this topic: '{topic}'"
        if url:
            user_prompt += f"\nSource URL: {url}"
            
        response_text = self.generate(user_prompt, system_prompt)
        
        # Clean up markdown if present (```json ... ```)
        cleaned_text = response_text.strip()
        if cleaned_text.startswith("```"):
            cleaned_text = cleaned_text.split("```")[1]
            if cleaned_text.startswith("json"):
                cleaned_text = cleaned_text[4:]
        
        try:
            return json.loads(cleaned_text)
        except json.JSONDecodeError:
            # Fallback or retry? For now, raise
            raise Exception(f"Failed to parse JSON response: {response_text[:100]}...")
