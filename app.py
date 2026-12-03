import streamlit as st

REPO_URL = "https://github.com/mssio/arti404-streamlit-real-estate"

ABOUT_MD = f"""
![Seattle home]({REPO_URL.replace("github.com", "raw.githubusercontent.com")}/main/assets/hero_seattle_home.png)

### Seattle Home Price Predictor

Estimates residential home sale prices in Seattle with a trained **XGBoost**
regression model, alongside the full exploratory analysis notebook.

Powered by mss.io · [Source code]({REPO_URL})
"""

st.set_page_config(
    layout="wide",
    menu_items={
        "Get help": REPO_URL,
        "Report a bug": f"{REPO_URL}/issues",
        "About": ABOUT_MD,
    },
)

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
        REPO_URL,
        title="GitHub",
        icon=":material/code:",
        help="Open the source code repository on GitHub in a new tab.",
    ),
]

is_dark_mode = st.context.theme.type == "dark"
st.logo(
    "assets/logo_dark.png" if is_dark_mode else "assets/logo_light.png",
    size="large",
)

page = st.navigation(pages, position="top")
page.run()
