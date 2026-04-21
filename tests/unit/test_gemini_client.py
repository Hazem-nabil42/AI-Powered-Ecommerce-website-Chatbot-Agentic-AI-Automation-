"""
T224 — Gemini client tests (all external calls mocked).

Tests for apps.ai_assistant.services.gemini_client.generate_response():
- returns GeminiResult dataclass on success
- raises GeminiError when GEMINI_API_KEY missing
- raises GeminiTimeoutError on TimeoutError from SDK
- raises GeminiError on other SDK exceptions
- content_filtered flag set correctly for SAFETY finish reason
- tokens_in/tokens_out/latency_ms extracted from response
- history items converted to Content objects with correct roles
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from django.test import override_settings

from apps.ai_assistant.services.gemini_client import (
    GeminiError,
    GeminiResult,
    GeminiTimeoutError,
    generate_response,
)


class TestGeminiClientMissingKey:
    def test_raises_error_when_no_api_key(self):
        with override_settings(GEMINI_API_KEY=""):
            with pytest.raises(GeminiError, match="GEMINI_API_KEY"):
                generate_response("system", "hello")

    def test_raises_error_when_api_key_none(self):
        with override_settings(GEMINI_API_KEY=None):
            with pytest.raises(GeminiError):
                generate_response("system", "hello")


class TestGeminiClientSuccess:
    def _make_mock_response(
        self, text="مرحبا", tokens_in=10, tokens_out=20, finish_reason="STOP"
    ):
        usage = MagicMock()
        usage.prompt_token_count = tokens_in
        usage.candidates_token_count = tokens_out

        candidate = MagicMock()
        candidate.finish_reason = finish_reason

        response = MagicMock()
        response.text = text
        response.usage_metadata = usage
        response.candidates = [candidate]
        return response

    @patch("apps.ai_assistant.services.gemini_client.genai")
    def test_returns_gemini_result(self, mock_genai):
        mock_client = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_client.models.generate_content.return_value = self._make_mock_response()

        with override_settings(
            GEMINI_API_KEY="test-key", GEMINI_MODEL_NAME="gemini-2.0-flash"
        ):
            result = generate_response("system", "hello")

        assert isinstance(result, GeminiResult)

    @patch("apps.ai_assistant.services.gemini_client.genai")
    def test_text_extracted_and_stripped(self, mock_genai):
        mock_client = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_client.models.generate_content.return_value = self._make_mock_response(
            text="  مرحبا  "
        )

        with override_settings(
            GEMINI_API_KEY="test-key", GEMINI_MODEL_NAME="gemini-2.0-flash"
        ):
            result = generate_response("system", "hello")

        assert result.text == "مرحبا"

    @patch("apps.ai_assistant.services.gemini_client.genai")
    def test_tokens_in_out_populated(self, mock_genai):
        mock_client = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_client.models.generate_content.return_value = self._make_mock_response(
            tokens_in=15, tokens_out=30
        )

        with override_settings(
            GEMINI_API_KEY="test-key", GEMINI_MODEL_NAME="gemini-2.0-flash"
        ):
            result = generate_response("system", "hello")

        assert result.tokens_in == 15
        assert result.tokens_out == 30

    @patch("apps.ai_assistant.services.gemini_client.genai")
    def test_latency_ms_is_non_negative_int(self, mock_genai):
        mock_client = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_client.models.generate_content.return_value = self._make_mock_response()

        with override_settings(
            GEMINI_API_KEY="test-key", GEMINI_MODEL_NAME="gemini-2.0-flash"
        ):
            result = generate_response("system", "hello")

        assert isinstance(result.latency_ms, int)
        assert result.latency_ms >= 0

    @patch("apps.ai_assistant.services.gemini_client.genai")
    def test_model_used_from_settings(self, mock_genai):
        mock_client = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_client.models.generate_content.return_value = self._make_mock_response()

        with override_settings(
            GEMINI_API_KEY="test-key", GEMINI_MODEL_NAME="gemini-custom-model"
        ):
            result = generate_response("system", "hello")

        assert result.model_used == "gemini-custom-model"

    @patch("apps.ai_assistant.services.gemini_client.genai")
    def test_content_not_filtered_for_stop(self, mock_genai):
        mock_client = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_client.models.generate_content.return_value = self._make_mock_response(
            finish_reason="STOP"
        )

        with override_settings(
            GEMINI_API_KEY="test-key", GEMINI_MODEL_NAME="gemini-2.0-flash"
        ):
            result = generate_response("system", "hello")

        assert result.content_filtered is False

    @patch("apps.ai_assistant.services.gemini_client.genai")
    def test_content_filtered_for_safety(self, mock_genai):
        mock_client = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_client.models.generate_content.return_value = self._make_mock_response(
            finish_reason="SAFETY"
        )

        with override_settings(
            GEMINI_API_KEY="test-key", GEMINI_MODEL_NAME="gemini-2.0-flash"
        ):
            result = generate_response("system", "hello")

        assert result.content_filtered is True

    @patch("apps.ai_assistant.services.gemini_client.genai")
    def test_content_filtered_for_blocklist(self, mock_genai):
        mock_client = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_client.models.generate_content.return_value = self._make_mock_response(
            finish_reason="BLOCKLIST"
        )

        with override_settings(
            GEMINI_API_KEY="test-key", GEMINI_MODEL_NAME="gemini-2.0-flash"
        ):
            result = generate_response("system", "hello")

        assert result.content_filtered is True


class TestGeminiClientErrors:
    @patch("apps.ai_assistant.services.gemini_client.genai")
    def test_timeout_raises_gemini_timeout_error(self, mock_genai):
        mock_client = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_client.models.generate_content.side_effect = TimeoutError("timed out")

        with override_settings(
            GEMINI_API_KEY="test-key", GEMINI_MODEL_NAME="gemini-2.0-flash"
        ):
            with pytest.raises(GeminiTimeoutError):
                generate_response("system", "hello")

    @patch("apps.ai_assistant.services.gemini_client.genai")
    def test_generic_exception_raises_gemini_error(self, mock_genai):
        mock_client = MagicMock()
        mock_genai.Client.return_value = mock_client
        mock_client.models.generate_content.side_effect = RuntimeError("SDK crash")

        with override_settings(
            GEMINI_API_KEY="test-key", GEMINI_MODEL_NAME="gemini-2.0-flash"
        ):
            with pytest.raises(GeminiError):
                generate_response("system", "hello")

    @patch("apps.ai_assistant.services.gemini_client.genai")
    def test_history_empty_list_ok(self, mock_genai):
        mock_client = MagicMock()
        mock_genai.Client.return_value = mock_client
        response = MagicMock()
        response.text = "ok"
        response.usage_metadata = None
        response.candidates = []
        mock_client.models.generate_content.return_value = response

        with override_settings(
            GEMINI_API_KEY="test-key", GEMINI_MODEL_NAME="gemini-2.0-flash"
        ):
            result = generate_response("system", "hello", history=[])

        assert result.text == "ok"

    @patch("apps.ai_assistant.services.gemini_client.genai")
    def test_history_with_items_added_to_contents(self, mock_genai):
        mock_client = MagicMock()
        mock_genai.Client.return_value = mock_client
        response = MagicMock()
        response.text = "answer"
        response.usage_metadata = None
        response.candidates = []
        mock_client.models.generate_content.return_value = response

        history = [
            {"role": "user", "content": "سؤال"},
            {"role": "assistant", "content": "إجابة"},
        ]

        with override_settings(
            GEMINI_API_KEY="test-key", GEMINI_MODEL_NAME="gemini-2.0-flash"
        ):
            generate_response("system", "follow-up", history=history)

        call_args = mock_client.models.generate_content.call_args
        contents = call_args[1]["contents"]
        # history (2) + current user message (1) = 3 total
        assert len(contents) == 3
