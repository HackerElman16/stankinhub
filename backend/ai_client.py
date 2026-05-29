import time
import requests
import logging
from typing import Optional
from backend.config import Config
from backend.ollama_client import ollama_client

logger = logging.getLogger("stankinhub.ai_client")

class AIClient:
    def __init__(self):
        self.gemini_key = Config.GEMINI_API_KEY
        self.openai_key = Config.OPENAI_API_KEY
        self.openai_base = Config.OPENAI_BASE_URL
        self.openai_model = Config.OPENAI_MODEL

    def generate(self, prompt: str, system_prompt: Optional[str] = None, format_json: bool = False) -> Optional[str]:
        """
        Generates text using the best available AI backend.
        Preference order:
        1. Google Gemini API (if GEMINI_API_KEY is configured)
        2. OpenAI-compatible API (if OPENAI_API_KEY is configured)
        3. Local Ollama client (default/fallback)
        """
        # 1. Check Google Gemini API
        if self.gemini_key:
            logger.info("Using cloud Google Gemini API for generation...")
            return self._generate_gemini(prompt, system_prompt, format_json)

        # 2. Check OpenAI-compatible API
        if self.openai_key:
            logger.info(f"Using cloud OpenAI-compatible API ({self.openai_model}) for generation...")
            return self._generate_openai(prompt, system_prompt, format_json)

        # 3. Fallback to Local Ollama
        logger.info("No cloud API keys found. Falling back to local Ollama client...")
        if not ollama_client.is_healthy:
            # Try to warm up again
            ollama_client.warmup_model()
            
        return ollama_client.generate(prompt, system_prompt, format_json)

    def _generate_gemini(self, prompt: str, system_prompt: Optional[str] = None, format_json: bool = False) -> Optional[str]:
        """Call Gemini API via direct HTTP request."""
        # Use gemini-1.5-flash as the highly performant and free tier model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={self.gemini_key}"
        
        headers = {
            "Content-Type": "application/json"
        }
        
        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": prompt
                        }
                    ]
                }
            ],
            "generationConfig": {
                "temperature": 0.3
            }
        }
        
        if system_prompt:
            payload["systemInstruction"] = {
                "parts": [
                    {
                        "text": system_prompt
                    }
                ]
            }
            
        if format_json:
            payload["generationConfig"]["responseMimeType"] = "application/json"

        try:
            start_time = time.time()
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            
            if response.status_code == 200:
                duration = time.time() - start_time
                logger.info(f"Gemini API generation completed in {duration:.2f}s.")
                
                resp_data = response.json()
                candidates = resp_data.get("candidates", [])
                if candidates:
                    content = candidates[0].get("content", {})
                    parts = content.get("parts", [])
                    if parts:
                        return parts[0].get("text")
                logger.warning("Gemini API response structure did not contain text.")
                return None
            else:
                logger.error(f"Gemini API returned status code {response.status_code}: {response.text}")
                return None
        except Exception as e:
            logger.error(f"Error calling Gemini API: {str(e)}")
            return None

    def _generate_openai(self, prompt: str, system_prompt: Optional[str] = None, format_json: bool = False) -> Optional[str]:
        """Call OpenAI-compatible API via direct HTTP request."""
        url = f"{self.openai_base}/chat/completions"
        
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.openai_key}"
        }
        
        messages = []
        if system_prompt:
            messages.append({
                "role": "system",
                "content": system_prompt
            })
            
        messages.append({
            "role": "user",
            "content": prompt
        })
        
        payload = {
            "model": self.openai_model,
            "messages": messages,
            "temperature": 0.3
        }
        
        if format_json:
            payload["response_format"] = { "type": "json_object" }

        try:
            start_time = time.time()
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            
            if response.status_code == 200:
                duration = time.time() - start_time
                logger.info(f"OpenAI API generation completed in {duration:.2f}s.")
                
                choices = response.json().get("choices", [])
                if choices:
                    message = choices[0].get("message", {})
                    return message.get("content")
                logger.warning("OpenAI API response choices were empty.")
                return None
            else:
                logger.error(f"OpenAI API returned status code {response.status_code}: {response.text}")
                return None
        except Exception as e:
            logger.error(f"Error calling OpenAI API: {str(e)}")
            return None

# Singleton instance
ai_client = AIClient()
