"""Inference Service - Ollama Integration for DeepSeek-R1"""
import requests
import json
import time

class InferenceService:
    def __init__(self, model_name="deepseek-r1:1.5b", ollama_url="http://localhost:11434"):
        """
        Initialize Ollama inference service
        
        Args:
            model_name: Name of the Ollama model (default: deepseek-r1:1.5b)
            ollama_url: URL of the Ollama API (default: http://localhost:11434)
        """
        self.model_name = model_name
        self.ollama_url = ollama_url
        self.generate_endpoint = f"{ollama_url}/api/generate"
        self.chat_endpoint = f"{ollama_url}/api/chat"
    
    def check_ollama_connection(self):
        """Check if Ollama is running and accessible"""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=5)
            return response.status_code == 200
        except Exception as e:
            print(f"Failed to connect to Ollama: {e}")
            return False
    
    def generate(self, messages, parameters=None):
        """
        Generate response using Ollama chat API
        
        Args:
            messages: List of messages in OpenAI format [{"role": "...", "content": "..."}]
            parameters: Dict with temperature, max_tokens, etc.
        
        Returns:
            Generated response text
        """
        if parameters is None:
            parameters = {}
        
        try:
            # Prepare request payload for Ollama chat API
            payload = {
                "model": self.model_name,
                "messages": messages,
                "stream": False,  # Get complete response at once
                "options": {}
            }
            
            # Map parameters to Ollama options
            if "temperature" in parameters:
                payload["options"]["temperature"] = parameters["temperature"]
            
            if "maxTokens" in parameters or "max_tokens" in parameters:
                max_tokens = parameters.get("maxTokens") or parameters.get("max_tokens")
                payload["options"]["num_predict"] = max_tokens
            
            if "top_p" in parameters:
                payload["options"]["top_p"] = parameters["top_p"]
            
            # Make request to Ollama
            start_time = time.time()
            response = requests.post(
                self.chat_endpoint,
                json=payload,
                timeout=120  # 2 minute timeout for longer responses
            )
            
            response.raise_for_status()
            result = response.json()
            
            # Extract response text
            if "message" in result and "content" in result["message"]:
                return result["message"]["content"]
            else:
                raise Exception("Unexpected response format from Ollama")
        
        except requests.exceptions.Timeout:
            print("Ollama request timed out")
            return self._fallback_response(messages)
        
        except requests.exceptions.ConnectionError:
            print("Failed to connect to Ollama - using fallback")
            return self._fallback_response(messages)
        
        except Exception as e:
            print(f"Ollama inference error: {e}")
            return self._fallback_response(messages)
    
    def generate_streaming(self, messages, parameters=None):
        """
        Generate response using Ollama with streaming (for future use)
        
        Args:
            messages: List of messages in OpenAI format
            parameters: Dict with temperature, max_tokens, etc.
        
        Yields:
            Response chunks as they arrive
        """
        if parameters is None:
            parameters = {}
        
        try:
            payload = {
                "model": self.model_name,
                "messages": messages,
                "stream": True,
                "options": {}
            }
            
            # Map parameters
            if "temperature" in parameters:
                payload["options"]["temperature"] = parameters["temperature"]
            
            if "maxTokens" in parameters or "max_tokens" in parameters:
                max_tokens = parameters.get("maxTokens") or parameters.get("max_tokens")
                payload["options"]["num_predict"] = max_tokens
            
            # Stream response
            response = requests.post(
                self.chat_endpoint,
                json=payload,
                stream=True,
                timeout=120
            )
            
            response.raise_for_status()
            
            for line in response.iter_lines():
                if line:
                    chunk = json.loads(line)
                    if "message" in chunk and "content" in chunk["message"]:
                        yield chunk["message"]["content"]
                    
                    # Check if done
                    if chunk.get("done", False):
                        break
        
        except Exception as e:
            print(f"Ollama streaming error: {e}")
            yield self._fallback_response(messages)
    
    def _fallback_response(self, messages):
        """
        Fallback response when Ollama is unavailable
        
        Args:
            messages: List of messages
        
        Returns:
            Fallback response text
        """
        # Extract last user message
        last_user_message = ""
        for msg in reversed(messages):
            if msg.get('role') == 'user':
                last_user_message = msg.get('content', '')
                break
        
        return (
            f"⚠️ Unable to connect to Ollama at {self.ollama_url}.\n\n"
            f"Your message: \"{last_user_message[:100]}{'...' if len(last_user_message) > 100 else ''}\"\n\n"
            f"Please ensure:\n"
            f"1. Ollama is running (ollama serve)\n"
            f"2. Model '{self.model_name}' is installed (ollama pull {self.model_name})\n"
            f"3. Ollama is accessible at {self.ollama_url}\n\n"
            f"To start Ollama: Run 'ollama serve' in a terminal"
        )
    
    @staticmethod
    def generate_response(messages, parameters=None):
        """
        Compatibility method for existing code
        Uses the instance method internally
        """
        service = InferenceService()
        return service.generate(messages, parameters)
