import streamlit as st

st.set_page_config(layout="wide")

pages = [
    st.Page(
        "app_pages/predictor.py",
        title="Price predictor",
        icon=":material/home_work:",
        url_path="predictor",
        default=True,
        help=(
            "Estimate Seattle residential home prices interactively using the "
            "trained XGBoost model and quick sample home presets."
        ),
    ),
    st.Page(
        "app_pages/notebook.py",
        title="Analysis notebook",
        icon=":material/menu_book:",
        url_path="notebook",
        help=(
            "Read the full exported Jupyter notebook covering exploratory data "
            "analysis, feature engineering, and model comparison."
        ),
    ),
    st.Page(
        "https://github.com/mssio/arti404-streamlit-real-estate",
        title="GitHub",
        icon=":material/code:",
        help="Open the source code repository on GitHub in a new tab.",
    ),
]

page = st.navigation(pages, position="top")
page.run()
