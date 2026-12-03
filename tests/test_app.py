from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_predictor_page_loads_and_shows_prediction():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    assert not at.exception
    assert len(at.metric) >= 2
    assert at.metric[0].value.startswith("$")
    assert any(link.value == "Open analysis notebook" for link in at.page_link)
    assert any(
        btn.url == "https://github.com/mssio/arti404-streamlit-real-estate"
        for btn in at.link_button
    )


def test_preset_button_updates_prediction():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    initial_price = at.metric[0].value
    at.button(key="preset_2").click().run()
    assert not at.exception
    assert at.metric[0].value != initial_price


def test_unknown_lot_size_toggle_runs_without_error():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    at.checkbox(key="lot_size_unknown").check().run()
    assert not at.exception
    assert at.metric[0].value.startswith("$")


def test_notebook_page_switches_and_renders():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    at.switch_page("app_pages/notebook.py").run()
    assert not at.exception
    assert any(link.value == "Back to predictor" for link in at.page_link)
    download_labels = [btn.label for btn in at.get("download_button")]
    assert "Download HTML" not in download_labels
    assert "Download .ipynb" in download_labels


def test_missing_hero_image_shows_placeholder():
    with patch("src.model.find_hero_image", return_value=None):
        at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    assert not at.exception
    assert at.info


def test_unit_toggle_switches_to_square_meters():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    assert at.metric[1].label == "Price per sq ft"
    price_sqft = float(at.metric[0].value.replace("$", "").replace(",", ""))

    at.toggle(key="use_sqm").set_value(True).run()
    assert not at.exception
    assert at.metric[1].label == "Price per m²"
    price_sqm = float(at.metric[0].value.replace("$", "").replace(",", ""))
    assert abs(price_sqm - price_sqft) / price_sqft < 0.05


def test_notebook_page_renders_dark_mode_html_when_theme_is_dark():
    at = AppTest.from_file(APP_PATH, default_timeout=10)
    at.context = {"theme": "dark"}
    at.run()
    at.switch_page("app_pages/notebook.py").run()
    assert not at.exception
    iframes = at.get("iframe")
    assert len(iframes) == 1
    assert '<style id="streamlit-dark-theme" media="all">' in iframes[0].proto.srcdoc
