from src.notebook import theme_notebook_html

SAMPLE_HTML = (
    '<html><head><title>RealEstate</title></head>'
    '<body class="jp-Notebook" data-jp-theme-light="true" data-jp-theme-name="JupyterLab Light">'
    "<main><p>Hello</p></main></body></html>"
)


def test_light_mode_returns_original_html_without_dark_style():
    result = theme_notebook_html(SAMPLE_HTML, dark_mode=False)
    assert result == SAMPLE_HTML
    assert "streamlit-dark-theme" not in result


def test_dark_mode_injects_dark_theme_css_and_updates_body_attributes():
    result = theme_notebook_html(SAMPLE_HTML, dark_mode=True)
    assert 'id="streamlit-dark-theme"' in result
    assert "--jp-layout-color0: #09090B" in result
    assert 'data-jp-theme-light="false"' in result
    assert 'data-jp-theme-name="JupyterLab Dark"' in result
    assert result.index('id="streamlit-dark-theme"') < result.index("</head>")
