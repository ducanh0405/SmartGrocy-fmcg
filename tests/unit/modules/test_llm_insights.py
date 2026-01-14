"""
Unit Tests for LLM Insights Module

Tests GeminiClient with mocking (no real API calls).
"""

import pytest
from unittest.mock import patch, MagicMock

from src.modules.llm_insights.gemini_client import GeminiClient


@pytest.mark.unit
@pytest.mark.llm
class TestGeminiClient:
    """Test cases for GeminiClient class."""

    def test_client_initializes_mock_mode_without_api_key(self):
        """Client should initialize in mock mode without API key."""
        # Ensure no API key in environment for this test
        with patch.dict('os.environ', {}, clear=True):
            client = GeminiClient(api_key=None)
            
            assert client.mock_mode is True

    def test_client_initializes_with_api_key(self):
        """Client should attempt real mode with API key."""
        with patch('src.modules.llm_insights.gemini_client.genai') as mock_genai:
            with patch('src.modules.llm_insights.gemini_client.GENAI_AVAILABLE', True):
                mock_genai.configure = MagicMock()
                mock_genai.GenerativeModel = MagicMock()
                
                client = GeminiClient(api_key="test_fake_key")
                
                # Should have attempted to configure
                mock_genai.configure.assert_called_once_with(api_key="test_fake_key")

    def test_generate_mock_response(self):
        """Test mock response generation."""
        with patch.dict('os.environ', {}, clear=True):
            client = GeminiClient(api_key=None)
            
            response = client.generate("Test prompt about inventory")
            
            assert response is not None
            assert len(response) > 0
            assert "Mock" in response or "mock" in response.lower() or "placeholder" in response.lower()

    @patch('src.modules.llm_insights.gemini_client.genai')
    @patch('src.modules.llm_insights.gemini_client.GENAI_AVAILABLE', True)
    def test_generate_with_mocked_api(self, mock_genai, mock_gemini_response):
        """Test generate calls Gemini API when available."""
        # Setup mock
        mock_model_instance = MagicMock()
        mock_model_instance.generate_content.return_value = mock_gemini_response
        mock_genai.GenerativeModel.return_value = mock_model_instance
        mock_genai.configure = MagicMock()
        
        client = GeminiClient(api_key="fake_api_key")
        client.mock_mode = False
        client.model = mock_model_instance
        
        result = client.generate("Analyze inventory data for SKU001")
        
        # Verify API was called
        mock_model_instance.generate_content.assert_called_once()
        assert "Executive Summary" in result or result is not None

    def test_generate_handles_api_error_gracefully(self):
        """Test that API errors fall back to mock response."""
        with patch.dict('os.environ', {}, clear=True):
            client = GeminiClient(api_key=None)
            client.mock_mode = False  # Force non-mock mode
            client.model = MagicMock()
            client.model.generate_content.side_effect = Exception("API Error")
            
            # Should not raise, should return mock response
            result = client.generate("Test prompt")
            
            assert result is not None
            assert len(result) > 0

    def test_client_model_name_configuration(self):
        """Test custom model name configuration."""
        with patch.dict('os.environ', {}, clear=True):
            client = GeminiClient(
                api_key=None,
                model_name="gemini-1.5-flash",
                temperature=0.5,
                max_tokens=1000
            )
            
            assert client.model_name == "gemini-1.5-flash"
            assert client.temperature == 0.5
            assert client.max_tokens == 1000

    def test_generate_returns_string(self):
        """Generate should always return a string."""
        with patch.dict('os.environ', {}, clear=True):
            client = GeminiClient(api_key=None)
            
            result = client.generate("Any prompt")
            
            assert isinstance(result, str)

    def test_mock_response_contains_structure(self):
        """Mock response should contain expected sections."""
        with patch.dict('os.environ', {}, clear=True):
            client = GeminiClient(api_key=None)
            
            response = client._generate_mock_response("Test prompt")
            
            # Mock response should have some structure
            assert "Summary" in response or "Findings" in response or "Recommendations" in response
