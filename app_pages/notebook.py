from pathlib import Path

import streamlit as st

from src.notebook import theme_notebook_html

NOTEBOOK_HTML_PATH = Path("notebooks/RealEstate.html")
NOTEBOOK_IPYNB_PATH = Path("notebooks/RealEstate.ipynb")


@st.cache_data(max_entries=1)
def load_notebook_bytes(path: Path) -> bytes:
    return path.read_bytes()


@st.cache_data(max_entries=1)
def load_notebook_html(path: Path) -> str:
    return path.read_text(encoding="utf-8")


with st.container(horizontal=True, vertical_alignment="bottom"):
    st.title("Analysis notebook")
    # Nested row so the link and the button share a vertical center; aligned
    # to the title's bottom edge on their own they sit at different heights.
    with st.container(horizontal=True, vertical_alignment="center", width="content"):
        st.page_link(
            "app_pages/predictor.py",
            label="Back to predictor",
            icon=":material/arrow_back:",
        )
        if NOTEBOOK_IPYNB_PATH.is_file():
            st.download_button(
                "Download .ipynb",
                data=load_notebook_bytes(NOTEBOOK_IPYNB_PATH),
                file_name=NOTEBOOK_IPYNB_PATH.name,
                mime="application/x-ipynb+json",
                icon=":material/code:",
                key="download_notebook_ipynb",
            )

st.caption(
    "Full exploratory data analysis, preprocessing pipeline, and model evaluation "
    "used to train the Seattle real estate price predictor."
)

if NOTEBOOK_HTML_PATH.is_file():
    is_dark_mode = st.context.theme.type == "dark"
    notebook_html = theme_notebook_html(
        load_notebook_html(NOTEBOOK_HTML_PATH),
        dark_mode=is_dark_mode,
    )
    st.iframe(
        notebook_html,
        height=850,
        alt=(
            "Exported Jupyter notebook covering Seattle real estate exploratory data "
            "analysis, feature engineering, and price prediction models"
        ),
    )
else:
    st.error(
        f"Expected exported notebook at `{NOTEBOOK_HTML_PATH}`, but the file was not found.",
        title="Notebook file not found",
        icon=":material/error:",
    )
