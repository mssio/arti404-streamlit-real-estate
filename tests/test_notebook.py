from src.notebook import theme_notebook_html

SAMPLE_HTML = (
    '<html><head><title>RealEstate</title></head>'
    '<body class="jp-Notebook" data-jp-theme-light="true" data-jp-theme-name="JupyterLab Light">'
    "<main><p>Hello</p></main></body></html>"
)


def test_light_mode_includes_disabled_dark_style_and_keeps_light_attributes():
    result = theme_notebook_html(SAMPLE_HTML, dark_mode=False)
    assert '<style id="streamlit-dark-theme" media="not all">' in result
    assert 'data-jp-theme-light="true"' in result
    assert 'data-jp-theme-name="JupyterLab Light"' in result


def test_dark_mode_enables_dark_style_and_updates_body_attributes():
    result = theme_notebook_html(SAMPLE_HTML, dark_mode=True)
    assert '<style id="streamlit-dark-theme" media="all">' in result
    assert "--jp-layout-color0: #09090B" in result
    assert 'data-jp-theme-light="false"' in result
    assert 'data-jp-theme-name="JupyterLab Dark"' in result
    assert result.index('id="streamlit-dark-theme"') < result.index("</head>")


def test_theme_sync_script_is_added_before_body_close():
    for dark_mode in (False, True):
        result = theme_notebook_html(SAMPLE_HTML, dark_mode=dark_mode)
        assert result.index('id="streamlit-theme-sync"') < result.index("</body>")
