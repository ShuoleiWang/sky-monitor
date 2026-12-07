import urllib.request

import pytest


@pytest.fixture(autouse=True)
def no_system_proxy(monkeypatch):
    """Tests never depend on the proxy settings of the computer they run on."""

    monkeypatch.setattr(urllib.request, "getproxies", lambda: {})


@pytest.fixture(autouse=True)
def no_image_folder(monkeypatch):
    """The seeing log never finds the image folder of the computer the tests run on."""

    monkeypatch.setattr("skymonitor.config._default_images", lambda: None)
