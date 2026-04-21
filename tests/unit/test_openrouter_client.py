"""
T225 — OpenRouter client tests (all HTTP calls mocked).

Tests for apps.ai_assistant.services.openrouter_client.generate_response():
- raises OpenRouterError when OPENROUTER_API_KEY missing
- returns GeminiResult on 200 response
- raises OpenRouterError on non-200 status
- raises OpenRouterError when choices list is empty
- raises OpenRouterTimeoutError on httpx.TimeoutException
- raises OpenRouterError on other httpx exceptions
- content_filtered set when finish_reason is 'content_filter'
- token counts extracted from usage dict
- history messages converted to OpenAI format
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import httpx
import pytest
from django.test import override_settings

from apps.ai_assistant.services.gemini_client import GeminiResult
from apps.ai_assistant.services.openrouter_client import (
    OpenRouterError,
    OpenRouterTimeoutError,
    generate_response,
)


class TestOpenRouterMissingKey:
    def test_raises_error_when_no_api_key(self):
        with override_settings(OPENROUTER_API_KEY=""):
            with pytest.raises(OpenRouterError, match="OPENROUTER_API_KEY"):
                generate_response("system", "hello")

    def test_raises_error_when_key_attribute_missing(self):
        # Simulate settings without the attribute at all
        with override_settings(OPENROUTER_API_KEY=None):
            with pytest.raises(OpenRouterError):
                generate_response("system", "hello")


def _make_httpx_response(status_code: int, data: dict) -> MagicMock:
    mock_resp = MagicMock(spec=httpx.Response)
    mock_resp.status_code = status_code
    mock_resp.json.return_value = data
    mock_resp.text = str(data)
    return mock_resp


class TestOpenRouterSuccess:
    def _default_data(
        self, text="الجواب", tokens_in=10, tokens_out=20, finish_reason="stop"
    ):
        return {
            "choices": [{"message": {"content": text}, "finish_reason": finish_reason}],
            "usage": {"prompt_tokens": tokens_in, "completion_tokens": tokens_out},
        }

    @patch("apps.ai_assistant.services.openrouter_client.httpx.Client")
    def test_returns_gemini_result(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_client.post.return_value = _make_httpx_response(200, self._default_data())

        with override_settings(OPENROUTER_API_KEY="or-key", OPENROUTER_MODEL="model/x"):
            result = generate_response("system", "hello")

        assert isinstance(result, GeminiResult)

    @patch("apps.ai_assistant.services.openrouter_client.httpx.Client")
    def test_text_stripped(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_client.post.return_value = _make_httpx_response(
            200, self._default_data(text="  نص  ")
        )

        with override_settings(OPENROUTER_API_KEY="or-key", OPENROUTER_MODEL="model/x"):
            result = generate_response("system", "hello")

        assert result.text == "نص"

    @patch("apps.ai_assistant.services.openrouter_client.httpx.Client")
    def test_token_counts(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_client.post.return_value = _make_httpx_response(
            200, self._default_data(tokens_in=15, tokens_out=25)
        )

        with override_settings(OPENROUTER_API_KEY="or-key", OPENROUTER_MODEL="model/x"):
            result = generate_response("system", "hello")

        assert result.tokens_in == 15
        assert result.tokens_out == 25

    @patch("apps.ai_assistant.services.openrouter_client.httpx.Client")
    def test_content_filtered_for_content_filter(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_client.post.return_value = _make_httpx_response(
            200, self._default_data(finish_reason="content_filter")
        )

        with override_settings(OPENROUTER_API_KEY="or-key", OPENROUTER_MODEL="model/x"):
            result = generate_response("system", "hello")

        assert result.content_filtered is True

    @patch("apps.ai_assistant.services.openrouter_client.httpx.Client")
    def test_content_not_filtered_for_stop(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_client.post.return_value = _make_httpx_response(
            200, self._default_data(finish_reason="stop")
        )

        with override_settings(OPENROUTER_API_KEY="or-key", OPENROUTER_MODEL="model/x"):
            result = generate_response("system", "hello")

        assert result.content_filtered is False

    @patch("apps.ai_assistant.services.openrouter_client.httpx.Client")
    def test_model_used_from_settings(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_client.post.return_value = _make_httpx_response(200, self._default_data())

        with override_settings(
            OPENROUTER_API_KEY="or-key", OPENROUTER_MODEL="my-custom-model"
        ):
            result = generate_response("system", "hello")

        assert result.model_used == "my-custom-model"


class TestOpenRouterErrors:
    def _default_data(self):
        return {
            "choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 5, "completion_tokens": 10},
        }

    @patch("apps.ai_assistant.services.openrouter_client.httpx.Client")
    def test_raises_error_on_non_200(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_resp = MagicMock(spec=httpx.Response)
        mock_resp.status_code = 401
        mock_resp.text = "Unauthorized"
        mock_client.post.return_value = mock_resp

        with override_settings(OPENROUTER_API_KEY="or-key", OPENROUTER_MODEL="model/x"):
            with pytest.raises(OpenRouterError, match="401"):
                generate_response("system", "hello")

    @patch("apps.ai_assistant.services.openrouter_client.httpx.Client")
    def test_raises_error_when_choices_empty(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_resp = MagicMock(spec=httpx.Response)
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"choices": [], "usage": {}}
        mock_client.post.return_value = mock_resp

        with override_settings(OPENROUTER_API_KEY="or-key", OPENROUTER_MODEL="model/x"):
            with pytest.raises(OpenRouterError, match="no choices"):
                generate_response("system", "hello")

    @patch("apps.ai_assistant.services.openrouter_client.httpx.Client")
    def test_raises_timeout_error(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_client.post.side_effect = httpx.TimeoutException("timed out")

        with override_settings(OPENROUTER_API_KEY="or-key", OPENROUTER_MODEL="model/x"):
            with pytest.raises(OpenRouterTimeoutError):
                generate_response("system", "hello")

    @patch("apps.ai_assistant.services.openrouter_client.httpx.Client")
    def test_raises_error_on_generic_exception(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_client.post.side_effect = RuntimeError("network failure")

        with override_settings(OPENROUTER_API_KEY="or-key", OPENROUTER_MODEL="model/x"):
            with pytest.raises(OpenRouterError):
                generate_response("system", "hello")

    @patch("apps.ai_assistant.services.openrouter_client.httpx.Client")
    def test_history_messages_included_in_payload(self, mock_client_cls):
        mock_client = MagicMock()
        mock_client_cls.return_value.__enter__.return_value = mock_client
        mock_client.post.return_value = _make_httpx_response(
            200,
            {
                "choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 5, "completion_tokens": 10},
            },
        )

        history = [
            {"role": "user", "content": "first question"},
            {"role": "assistant", "content": "first answer"},
        ]

        with override_settings(OPENROUTER_API_KEY="or-key", OPENROUTER_MODEL="model/x"):
            generate_response("system", "follow-up", history=history)

        call_kwargs = mock_client.post.call_args[1]
        payload = call_kwargs["json"]
        messages = payload["messages"]
        # system (1) + history (2) + user (1) = 4
        assert len(messages) == 4
        assert messages[0]["role"] == "system"
        assert messages[-1]["role"] == "user"


def _make_httpx_response(status_code: int, data: dict) -> MagicMock:
    mock_resp = MagicMock(spec=httpx.Response)
    mock_resp.status_code = status_code
    mock_resp.json.return_value = data
    mock_resp.text = str(data)
    return mock_resp
