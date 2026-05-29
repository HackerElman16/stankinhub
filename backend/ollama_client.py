import time
import requests
import logging
from typing import Dict, Any, Optional
from backend.config import Config

logger = logging.getLogger("stankinhub.ollama")

class OllamaClient:
    def __init__(self):
        self.base_url = Config.OLLAMA_BASE_URL
        self.model = Config.OLLAMA_MODEL
        self.timeout = Config.OLLAMA_TIMEOUT
        self.retry_count = Config.OLLAMA_RETRY_COUNT
        self.retry_delay = Config.OLLAMA_RETRY_DELAY
        self.is_healthy = False
        
        # Proactively warm up model
        self.warmup_model()

    def warmup_model(self) -> bool:
        """
        Warms up the Ollama model at startup with a simple prompt.
        Ensures the model is loaded into memory, avoiding delay on the first user query.
        """
        logger.info(f"Initiating Ollama model warm-up for model '{self.model}'...")
        try:
            # First check if the ollama service is running
            response = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if response.status_code != 200:
                logger.warning(f"Ollama server returned unexpected status code: {response.status_code}")
                self.is_healthy = False
                return False

            # Check if model is downloaded
            models = response.json().get("models", [])
            model_names = [m["name"] for m in models]
            
            # Match model name (some might have :latest or no tag)
            model_available = False
            for m_name in model_names:
                if self.model in m_name or m_name in self.model:
                    model_available = True
                    break

            if not model_available:
                logger.warning(f"Model '{self.model}' was not found in downloaded tags. Available tags: {model_names}. Will try to generate anyway.")

            # Warm-up request
            warmup_payload = {
                "model": self.model,
                "prompt": "Привет! Ответь одним словом.",
                "stream": False
            }
            # Give warm-up a shorter timeout than regular requests
            start_time = time.time()
            warmup_resp = requests.post(f"{self.base_url}/api/generate", json=warmup_payload, timeout=20)
            
            if warmup_resp.status_code == 200:
                self.is_healthy = True
                duration = time.time() - start_time
                logger.info(f"Ollama client model warm-up successful. Duration: {duration:.2f}s.")
                return True
            else:
                logger.warning(f"Ollama warm-up responded with status code: {warmup_resp.status_code}")
                self.is_healthy = False
                return False
                
        except requests.exceptions.RequestException as e:
            logger.warning(f"Failed to connect to Ollama server during warm-up. Fallback matching algorithm will be used until Ollama becomes online. Error: {str(e)}")
            self.is_healthy = False
            return False

    def generate(self, prompt: str, system_prompt: Optional[str] = None, format_json: bool = False) -> Optional[str]:
        """
        Sends a generation request to the Ollama endpoint with exponential retries and error handling.
        Returns the generated text response, or None if the request failed after all retries.
        """
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.3
            }
        }
        
        if system_prompt:
            payload["system"] = system_prompt
            
        if format_json:
            payload["format"] = "json"

        url = f"{self.base_url}/api/generate"
        delay = self.retry_delay

        for attempt in range(1, self.retry_count + 1):
            try:
                logger.info(f"Sending prompt to Ollama (Attempt {attempt}/{self.retry_count}). Model: {self.model}")
                start_time = time.time()
                
                response = requests.post(url, json=payload, timeout=self.timeout)
                
                if response.status_code == 200:
                    duration = time.time() - start_time
                    logger.info(f"Ollama generation completed in {duration:.2f}s.")
                    self.is_healthy = True
                    return response.json().get("response")
                else:
                    logger.warning(f"Ollama generation returned HTTP status {response.status_code}: {response.text}")
                    
            except requests.exceptions.Timeout:
                logger.error(f"Timeout (>{self.timeout}s) occurred on Ollama generation request.")
            except requests.exceptions.RequestException as e:
                logger.error(f"Network error during Ollama generation request: {str(e)}")

            if attempt < self.retry_count:
                logger.info(f"Retrying in {delay} seconds...")
                time.sleep(delay)
                delay *= 2  # Exponential backoff

        logger.error("All Ollama generation attempts failed. Switching to fallback matching algorithm.")
        self.is_healthy = False
        return None

# Singleton client instance
ollama_client = OllamaClient()
