from __future__ import annotations

import random
from dataclasses import dataclass, field


DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36"
)
DEFAULT_CLIENT_HINTS = {
    "sec-ch-ua": '"Chromium";v="134", "Google Chrome";v="134", "Not.A/Brand";v="24"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"Windows"',
    "accept-language": "ar-SA,ar;q=0.9,en-US;q=0.8,en;q=0.7",
}

# Pool of realistic viewport sizes and corresponding User-Agent strings.
# Each context recycle picks a fresh random combination, making Akamai
# fingerprinting significantly harder across sessions.
_VIEWPORT_POOL: tuple[tuple[int, int], ...] = (
    (1366, 768),
    (1440, 900),
    (1536, 864),
    (1920, 1080),
    (2560, 1440),
)
_UA_POOL: tuple[tuple[str, dict[str, str]], ...] = (
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
        {
            "sec-ch-ua": '"Chromium";v="134", "Google Chrome";v="134", "Not.A/Brand";v="24"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "accept-language": "ar-SA,ar;q=0.9,en-US;q=0.8,en;q=0.7",
        },
    ),
    (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/133.0.0.0 Safari/537.36",
        {
            "sec-ch-ua": '"Chromium";v="133", "Google Chrome";v="133", "Not.A/Brand";v="24"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Windows"',
            "accept-language": "ar-SA,ar;q=0.9,en-US;q=0.8,en;q=0.7",
        },
    ),
    (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
        {
            "sec-ch-ua": '"Chromium";v="134", "Google Chrome";v="134", "Not.A/Brand";v="24"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"macOS"',
            "accept-language": "ar-SA,ar;q=0.9,en-US;q=0.8,en;q=0.7",
        },
    ),
    (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/134.0.0.0 Safari/537.36",
        {
            "sec-ch-ua": '"Chromium";v="134", "Google Chrome";v="134", "Not.A/Brand";v="24"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-platform": '"Linux"',
            "accept-language": "ar-SA,ar;q=0.9,en-US;q=0.8,en;q=0.7",
        },
    ),
)


DEFAULT_LAUNCH_ARGS = (
    "--disable-blink-features=AutomationControlled",
    "--disable-dev-shm-usage",
    "--no-first-run",
    "--no-default-browser-check",
)


@dataclass(frozen=True)
class BrowserConfig:
    headless: bool = False
    locale: str = "ar-SA"
    timezone_id: str = "Asia/Riyadh"
    viewport: tuple[int, int] = (1920, 1080)
    user_agent: str = DEFAULT_USER_AGENT
    client_hints: dict[str, str] = field(default_factory=lambda: dict(DEFAULT_CLIENT_HINTS))
    launch_args: tuple[str, ...] = tuple(DEFAULT_LAUNCH_ARGS)


def build_launch_options(config: BrowserConfig | None = None) -> dict:
    cfg = config or BrowserConfig()
    return {
        "headless": cfg.headless,
        "args": list(cfg.launch_args),
    }


def build_context_options(config: BrowserConfig | None = None) -> dict:
    """Build Playwright context options with randomised viewport and User-Agent.

    When *config* is None (the default used by the Noon collector on every
    context recycle), a random viewport and UA are chosen from the pools above
    so each session presents a different browser fingerprint to Akamai.
    Passing an explicit *config* bypasses the pool and keeps existing behaviour
    for callers that need a deterministic context (e.g. tests).
    """
    if config is None:
        width, height = random.choice(_VIEWPORT_POOL)
        user_agent, client_hints = random.choice(_UA_POOL)
        return {
            "viewport": {"width": width, "height": height},
            "locale": "ar-SA",
            "timezone_id": "Asia/Riyadh",
            "user_agent": user_agent,
            "extra_http_headers": client_hints,
            "color_scheme": "light",
        }
    width, height = config.viewport
    return {
        "viewport": {"width": width, "height": height},
        "locale": config.locale,
        "timezone_id": config.timezone_id,
        "user_agent": config.user_agent,
        "extra_http_headers": dict(config.client_hints),
        "color_scheme": "light",
    }


async def launch_browser(config: BrowserConfig | None = None):
    from patchright.async_api import async_playwright

    playwright = await async_playwright().start()
    browser = await playwright.chromium.launch(**build_launch_options(config))
    return playwright, browser