from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parent.parent / "app.py"


def test_predictor_page_loads_and_shows_prediction():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    assert not at.exception
    assert len(at.metric) >= 2
    assert at.metric[0].value.startswith("$")
    assert " to " in at.metric[0].value
    assert not any(link.value == "Open analysis notebook" for link in at.page_link)
    assert at.expander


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


def test_unit_toggle_twice_restores_values():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    at.toggle(key="use_sqm").set_value(True).run()
    assert not at.exception
    assert at.number_input(key="size_sqft__sqm").value == 200
    assert at.metric[1].label == "Price per m²"
    at.toggle(key="use_sqm").set_value(False).run()
    assert at.number_input(key="size_sqft__sqft").value == 2150
    assert at.number_input(key="lot_sqft__sqft").value == 5400


def test_sqm_edit_updates_stored_sqft():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    at.toggle(key="use_sqm").set_value(True).run()
    at.number_input(key="size_sqft__sqm").set_value(300).run()
    assert not at.exception
    assert at.session_state["size_sqft"] == 3229


def test_lot_unknown_shows_median_and_restores_value():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    at.checkbox(key="lot_size_unknown").check().run()
    lot = at.number_input(key="lot_sqft__sqft")
    assert lot.value == 5005 and lot.disabled
    at.toggle(key="use_sqm").set_value(True).run()
    at.toggle(key="use_sqm").set_value(False).run()
    at.checkbox(key="lot_size_unknown").uncheck().run()
    assert at.number_input(key="lot_sqft__sqft").value == 5400


def test_zip_selectbox_shows_names_and_preset_selected_state():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    assert "98112 · Madison Park" in at.selectbox(key="zip_code").options
    at.button(key="preset_2").click().run()
    assert at.selectbox(key="zip_code").value == "98112"
    assert at.button(key="preset_2").proto.type == "primary"
    assert at.button(key="preset_1").proto.type == "secondary"


def test_notebook_page_renders_dark_mode_html_when_theme_is_dark():
    at = AppTest.from_file(APP_PATH, default_timeout=10)
    at.context = {"theme": "dark"}
    at.run()
    at.switch_page("app_pages/notebook.py").run()
    assert not at.exception
    iframes = at.get("iframe")
    assert len(iframes) == 1
    assert '<style id="streamlit-dark-theme" media="all">' in iframes[0].proto.srcdoc


def test_inputs_survive_visiting_the_notebook_page():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    at.button(key="preset_2").click().run()
    at.toggle(key="use_sqm").set_value(True).run()
    at.switch_page("app_pages/notebook.py").run()
    at.switch_page("app_pages/predictor.py").run()
    assert not at.exception
    assert at.selectbox(key="zip_code").value == "98112"
    assert at.number_input(key="beds").value == 4
    assert at.number_input(key="baths").value == 3.5
    assert at.toggle(key="use_sqm").value is True
    assert at.session_state["size_sqft"] == 3650
    assert at.button(key="preset_2").proto.type == "primary"
