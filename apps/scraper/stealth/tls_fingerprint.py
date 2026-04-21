from __future__ import annotations


class TLSProfileManager:
    def __init__(self, profile_name: str = "chromium-headless") -> None:
        self._profile_name = profile_name

    def get_current_profile(self) -> str:
        return self._profile_name
