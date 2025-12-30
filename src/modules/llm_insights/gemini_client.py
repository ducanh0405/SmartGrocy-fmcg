"""
Google Gemini API Client

Handles communication with Google Gemini API for insight generation.
"""

import os
from typing import Optional
import logging

try:
    import google.generativeai as genai
    GENAI_AVAILABLE = True
except ImportError:
    GENAI_AVAILABLE = False
    logging.warning("google-generativeai not installed. LLM insights will be limited.")


class GeminiClient:
    """Client for Google Gemini API."""
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: str = "gemini-1.5-pro",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        logger: Optional[logging.Logger] = None
    ):
        """
        Initialize Gemini client.
        
        Args:
            api_key: Google API key (reads from GOOGLE_API_KEY env var if None)
            model_name: Model name to use
            temperature: Temperature for generation
            max_tokens: Maximum tokens to generate
            logger: Optional logger instance
        """
        self.logger = logger or logging.getLogger(__name__)
        
        # Get API key
        self.api_key = api_key or os.getenv("GOOGLE_API_KEY")
        if not self.api_key:
            self.logger.warning("No Google API key provided. Using mock mode.")
            self.mock_mode = True
        else:
            self.mock_mode = False
        
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens
        
        # Initialize client
        if GENAI_AVAILABLE and not self.mock_mode:
            try:
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel(model_name)
                self.logger.info(f"[OK] Initialized Gemini model: {model_name}")
            except Exception as e:
                self.logger.error(f"Failed to initialize Gemini: {e}")
                self.mock_mode = True
        else:
            self.mock_mode = True
            if not GENAI_AVAILABLE:
                self.logger.warning("google-generativeai not available. Using mock responses.")
    
    def generate(self, prompt: str) -> str:
        """
        Generate text from prompt.
        
        Args:
            prompt: Input prompt
            
        Returns:
            Generated text
        """
        if self.mock_mode:
            return self._generate_mock_response(prompt)
        
        try:
            response = self.model.generate_content(
                prompt,
                generation_config={
                    'temperature': self.temperature,
                    'max_output_tokens': self.max_tokens
                }
            )
            
            return response.text
        
        except Exception as e:
            self.logger.error(f"Gemini API error: {e}")
            return self._generate_mock_response(prompt)
    
    def _generate_mock_response(self, prompt: str) -> str:
        """Generate mock response when API is unavailable."""
        return """
        **Executive Summary**: Mock insights generated (Gemini API not configured).
        
        **Key Findings**:
        - Demand forecasts show seasonal patterns with 10-15% variation
        - Inventory levels are generally optimized with minimal stockout risks
        - Dynamic pricing opportunities identified for overstocked items
        
        **Recommendations**:
        1. Monitor high-risk SKUs closely
        2. Implement promotional pricing for slow-moving inventory
        3. Optimize reorder quantities based on demand forecasts
        
        *Note: This is a placeholder response. Configure GOOGLE_API_KEY for real insights.*
        """
