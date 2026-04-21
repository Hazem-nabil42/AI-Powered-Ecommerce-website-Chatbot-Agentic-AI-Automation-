"""Translation service for converting product titles from English to Arabic"""
from __future__ import annotations

import logging
import os
from typing import Optional

import google.generativeai as genai

logger = logging.getLogger(__name__)


class TranslationService:
    """Service for translating product titles to Arabic using Gemini API"""

    MODEL_NAME = "gemini-2.5-flash"

    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            logger.warning("GEMINI_API_KEY not set, translation will be disabled")
            self.client = None
        else:
            genai.configure(api_key=api_key)
            self.client = genai.GenerativeModel(self.MODEL_NAME)

    def translate_to_arabic(self, text: str) -> Optional[str]:
        """
        Translate English product title to Arabic

        Args:
            text: English product title

        Returns:
            Arabic translation or None if translation fails
        """
        if not self.client or not text or not text.strip():
            return None

        try:
            prompt = f"""Translate this product title from English to Arabic.
Return ONLY the Arabic translation, nothing else.

Product title: {text}"""

            response = self.client.generate_content(
                prompt,
                generation_config=genai.types.GenerationConfig(
                    temperature=0.3,
                    max_output_tokens=100,
                )
            )

            if response and response.text:
                translated = response.text.strip()
                logger.info(f"Translated '{text}' to '{translated}'")
                return translated
            return None

        except Exception as e:
            logger.error(f"Translation failed for '{text}': {str(e)}")
            return None

    def translate_batch(self, texts: list[str]) -> dict[str, Optional[str]]:
        """
        Translate multiple titles (useful for batch operations)

        Args:
            texts: List of English product titles

        Returns:
            Dictionary mapping original text to translation
        """
        results = {}
        for text in texts:
            results[text] = self.translate_to_arabic(text)
        return results


# Singleton instance
_translation_service: Optional[TranslationService] = None


def get_translation_service() -> TranslationService:
    """Get or create the translation service instance"""
    global _translation_service
    if _translation_service is None:
        _translation_service = TranslationService()
    return _translation_service
