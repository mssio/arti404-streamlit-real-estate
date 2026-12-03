from typing import Any

import streamlit as st

from src.model import (
    OTHER_ZIP_LABEL,
    PresetHome,
    find_hero_image,
    get_demo_presets,
    get_model_summary,
    load_raw_artifact,
    predict_price,
)


@st.cache_resource(max_entries=1)
def get_model_artifact() -> dict[str, Any]:
    return load_raw_artifact()


def apply_preset(preset: PresetHome) -> None:
    st.session_state["zip_code"] = preset.zip_code
    st.session_state["beds"] = preset.beds
    st.session_state["baths"] = preset.baths
    st.session_state["size"] = preset.size
    st.session_state["lot_size_unknown"] = preset.lot_size is None
    if preset.lot_size is not None:
        st.session_state["lot_size"] = preset.lot_size


artifact = get_model_artifact()
common_zips: list[str] = sorted(str(z) for z in artifact["common_zips"])
zip_options = [*common_zips, OTHER_ZIP_LABEL]
presets = get_demo_presets(common_zips)
default_preset = presets[1]
median_lot = int(round(float(artifact["median_lot"])))

if "zip_code" not in st.session_state:
    st.session_state["zip_code"] = default_preset.zip_code
if "beds" not in st.session_state:
    st.session_state["beds"] = default_preset.beds
if "baths" not in st.session_state:
    st.session_state["baths"] = default_preset.baths
if "size" not in st.session_state:
    st.session_state["size"] = default_preset.size
if "lot_size_unknown" not in st.session_state:
    st.session_state["lot_size_unknown"] = False
if "lot_size" not in st.session_state:
    st.session_state["lot_size"] = default_preset.lot_size or median_lot

hero_path = find_hero_image()
if hero_path is not None:
    st.image(
        hero_path,
        width="stretch",
        alt=(
            "Modern Pacific Northwest cedar and glass home surrounded by evergreens "
            "overlooking Puget Sound and Mount Rainier at golden hour"
        ),
    )
else:
    st.info(
        "Place your banner image at `assets/hero_seattle_home.png` to display it here.",
        title="Hero image placeholder",
        icon=":material/image:",
    )

st.title("Seattle home price predictor")
st.caption(
    "Estimate residential sale prices using the XGBoost regression model trained on Seattle listings."
)

st.markdown("**Quick demo presets**")
with st.container(horizontal=True):
    for idx, preset in enumerate(presets):
        st.button(
            preset.label,
            key=f"preset_{idx}",
            icon=":material/home:",
            help=preset.description,
            on_click=apply_preset,
            args=(preset,),
        )

left_col, right_col = st.columns([1.15, 1], gap="large")

with left_col:
    with st.container(border=True):
        st.subheader("Property details")

        zip_code = st.selectbox(
            "Seattle zip code",
            options=zip_options,
            key="zip_code",
            help=(
                "Zip codes with at least 10 training listings are modeled individually; "
                "all others map to the notebook's Rare category."
            ),
        )

        beds_col, baths_col = st.columns(2)
        with beds_col:
            beds = st.number_input(
                "Bedrooms",
                min_value=1,
                max_value=10,
                step=1,
                key="beds",
            )
        with baths_col:
            baths = st.number_input(
                "Bathrooms",
                min_value=0.5,
                max_value=10.0,
                step=0.5,
                format="%.1f",
                key="baths",
            )

        size = st.number_input(
            "Living area (sq ft)",
            min_value=300,
            max_value=15000,
            step=50,
            key="size",
        )

        lot_size_unknown = st.checkbox(
            f"Lot size unknown (impute training median: {median_lot:,} sq ft)",
            key="lot_size_unknown",
        )

        lot_size_input = st.number_input(
            "Lot size (sq ft)",
            min_value=500,
            max_value=200000,
            step=100,
            key="lot_size",
            disabled=lot_size_unknown,
        )

effective_lot: int | None = None if lot_size_unknown else int(lot_size_input)
predicted_price = predict_price(
    artifact,
    beds=int(beds),
    baths=float(baths),
    size=int(size),
    lot_size=effective_lot,
    zip_code=str(zip_code),
)
price_per_sqft = predicted_price / float(size)
summary = get_model_summary(artifact)

with right_col:
    with st.container(border=True):
        st.subheader("Estimated market value")

        metric_col_1, metric_col_2 = st.columns(2)
        with metric_col_1:
            st.metric("Predicted price", f"${predicted_price:,.0f}")
        with metric_col_2:
            st.metric("Price per sq ft", f"${price_per_sqft:,.0f}")

        lot_label = (
            f"median imputed ({median_lot:,} sq ft)"
            if lot_size_unknown
            else f"{int(lot_size_input):,} sq ft lot"
        )
        zip_label = "Rare / unlisted zip" if zip_code == OTHER_ZIP_LABEL else f"ZIP {zip_code}"
        st.caption(
            f"{zip_label} · {int(beds)} bd · {baths:.1f} ba · {int(size):,} sq ft · {lot_label}"
        )

        st.divider()

        st.markdown("**Model summary**")
        summary_parts = [f"Model: **{summary.model_name}**"]
        if summary.r2 is not None:
            summary_parts.append(f"Test R²: **{summary.r2:.3f}**")
        if summary.mae is not None:
            summary_parts.append(f"Test MAE: **${summary.mae:,.0f}**")
        st.markdown(" · ".join(summary_parts))

        st.divider()

        st.markdown("**Reference notebook**")
        st.caption(
            "Explore the full dataset analysis, feature engineering, and model comparison "
            "behind this predictor."
        )
        st.page_link(
            "app_pages/notebook.py",
            label="Open analysis notebook",
            icon=":material/menu_book:",
            width="stretch",
        )
