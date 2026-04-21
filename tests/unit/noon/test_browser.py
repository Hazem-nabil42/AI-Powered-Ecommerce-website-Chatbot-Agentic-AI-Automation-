from __future__ import annotations

from apps.scraper.plugins.noon.browser import DEFAULT_CLIENT_HINTS, DEFAULT_USER_AGENT, build_context_options, build_launch_options


def test_build_launch_options_keeps_headful_anti_detect_defaults() -> None:
    options = build_launch_options()

    assert options["headless"] is False
    assert "--disable-blink-features=AutomationControlled" in options["args"]


def test_build_context_options_adds_user_agent_and_client_hints() -> None:
    options = build_context_options()

    assert options["user_agent"] == DEFAULT_USER_AGENT
    assert options["locale"] == "ar-SA"
    assert options["timezone_id"] == "Asia/Riyadh"
    assert options["extra_http_headers"] == DEFAULT_CLIENT_HINTS