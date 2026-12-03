from pathlib import Path

from PIL import Image

APP_SOURCE = Path(__file__).resolve().parent.parent / "app.py"
STATIC = Path(__file__).resolve().parent.parent / "static"


def test_favicons_exist_for_both_browser_themes_and_are_square():
    for scheme in ("light", "dark"):
        icon = Image.open(STATIC / f"favicon_{scheme}.png")
        assert icon.size == (256, 256)
        assert icon.mode == "RGBA"
        # transparent padding, so the mark sits on the browser's tab colour
        assert icon.getpixel((0, 0))[3] == 0


def test_app_uses_logo_favicon_and_follows_browser_theme():
    source = APP_SOURCE.read_text()
    assert 'page_icon="static/favicon_light.png"' in source
    assert "prefers-color-scheme: dark" in source
    assert "app/static/favicon_dark.png" in source
