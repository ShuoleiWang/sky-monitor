"""The Settings page and the status page's way to it: both languages, nothing from the network."""

from __future__ import annotations

import re

import pytest

from skymonitor import settings_page, web

CONTROLS = ("siteName", "lat", "lon", "cameraList", "toleranceLine", "onClear", "repeat", "pushOpen", "mailOn")
CONTROLS += ("shareLan", "codeOpen", "testBtn", "saveBar", "saveBtn", "welcome", "editor", "edLook", "stage", "edDone")


@pytest.mark.parametrize("language", ["en", "zh"])
def test_the_settings_page_renders_in_both_languages(language) -> None:
    page = settings_page.settings_page(language, "9.8.7").decode("utf-8")

    assert f'<html lang="{language}">' in page
    assert f"<title>{settings_page._TEXTS[language]['docTitle']}</title>" in page
    assert [name for name in CONTROLS if f'id="{name}"' not in page] == []
    assert 'const VERSION = "9.8.7";' in page and not re.search(r"__[A-Z]+__", page)


def test_both_languages_have_the_same_texts() -> None:
    for texts in (settings_page._TEXTS, web._TEXTS):
        assert texts["en"].keys() == texts["zh"].keys()
        for key, value in texts["en"].items():
            if isinstance(value, dict):
                assert value.keys() == texts["zh"][key].keys()


def test_the_pages_load_nothing_from_the_network() -> None:
    pages = [settings_page.settings_page(language, "1").decode("utf-8") for language in ("en", "zh")] + [web._PAGE]
    for page in pages:
        assert not re.search(r"<script[^>]*\ssrc|<link\b|@import|@font-face", page, re.IGNORECASE)
        assert not re.search(r"""\b(src|href)\s*=\s*["']?(https?:)?//|url\(\s*["']?(https?:)?//""", page, re.IGNORECASE)


def test_the_status_page_leads_to_the_settings() -> None:
    assert 'id="settingsLink" href="/settings"' in web._PAGE and 'id="setupButton" href="/settings"' in web._PAGE
    assert 'status.reason === "NOT_SET_UP"' in web._PAGE and 'id="pendingBanner"' in web._PAGE
