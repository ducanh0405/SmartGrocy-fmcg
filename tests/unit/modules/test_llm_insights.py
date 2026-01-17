"""
Unit Tests for LLM Insights Module

Tests GeminiClient with mocking (no real API calls).
Updated for google-genai SDK 1.0+
"""

from unittest.mock import MagicMock, patch

import pytest

from src.modules.llm_insights.gemini_client import GeminiClient


@pytest.mark.unit
@pytest.mark.llm
class TestGeminiClient:
    """Test cases for GeminiClient class."""

    def test_client_initializes_mock_mode_without_api_key(self):
        """Client should initialize in mock mode without API key."""
        # Ensure no API key in environment for this test
        with patch.dict("os.environ", {}, clear=True):
            client = GeminiClient(api_key=None)

            assert client.mock_mode is True

    def test_client_initializes_with_api_key(self):
        """Client should attempt real mode with API key."""
        with patch("src.modules.llm_insights.gemini_client.genai", create=True) as mock_genai:
            with patch("src.modules.llm_insights.gemini_client.GENAI_AVAILABLE", True):
                mock_genai.Client = MagicMock()
                
                _ = GeminiClient(api_key="test_fake_key")

                # Should have initialized Client
                mock_genai.Client.assert_called_once_with(api_key="test_fake_key")

    def test_generate_mock_response(self):
        """Test mock response generation."""
        with patch.dict("os.environ", {}, clear=True):
            client = GeminiClient(api_key=None)

            response = client.generate("Test prompt about inventory")

            assert response is not None
            assert len(response) > 0
            assert (
                "Mock" in response
                or "mock" in response.lower()
                or "placeholder" in response.lower()
            )

    @patch("src.modules.llm_insights.gemini_client.genai", create=True)
    @patch("src.modules.llm_insights.gemini_client.GENAI_AVAILABLE", True)
    def test_generate_with_mocked_api(self, mock_genai, mock_gemini_response):
        """Test generate calls Gemini API when available."""
        # Setup mock
        mock_client_instance = MagicMock()
        mock_models = MagicMock()
        mock_models.generate_content.return_value = mock_gemini_response
        
        mock_client_instance.models = mock_models
        mock_genai.Client.return_value = mock_client_instance
        
        # Initialize client
        client = GeminiClient(api_key="fake_api_key")
        client.mock_mode = False
        
        # Force the mocked client into the instance (in case __init__ logic is complex)
        client.client = mock_client_instance

        result = client.generate("Analyze inventory data for SKU001")

        # Verify API was called: client.models.generate_content(...)
        mock_models.generate_content.assert_called_once()
        assert "Executive Summary" in result or result is not None

    def test_generate_handles_api_error_gracefully(self):
        """Test that API errors fall back to mock response."""
        with patch.dict("os.environ", {}, clear=True):
            client = GeminiClient(api_key=None)
            client.mock_mode = False  # Force non-mock mode
            
            # Mock the client structure
            client.client = MagicMock()
            client.client.models.generate_content.side_effect = Exception("API Error")

            # Should not raise, should return mock response
            result = client.generate("Test prompt")

            assert result is not None
            assert len(result) > 0
            # Should be mock content
            assert "Mock" in result or "mock" in result.lower()

    def test_client_model_name_configuration(self):
        """Test custom model name configuration."""
        with patch.dict("os.environ", {}, clear=True):
            client = GeminiClient(
                api_key=None,
                model_name="gemini-2.0-flash",
                temperature=0.5,
                max_tokens=1000,
            )

            assert client.model_name == "gemini-2.0-flash"
            assert client.temperature == 0.5
            assert client.max_tokens == 1000

    def test_generate_returns_string(self):
        """Generate should always return a string."""
        with patch.dict("os.environ", {}, clear=True):
            client = GeminiClient(api_key=None)

            result = client.generate("Any prompt")

            assert isinstance(result, str)
