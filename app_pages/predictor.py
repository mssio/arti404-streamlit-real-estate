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
    sqft_to_sqm,
    sqm_to_sqft,
)

SIZE_BOUNDS_SQFT = (300, 15000, 50)
SIZE_BOUNDS_SQM = (25, 1400, 5)
LOT_BOUNDS_SQFT = (500, 200000, 100)
LOT_BOUNDS_SQM = (45, 18600, 10)


@st.cache_resource(max_entries=1)
def get_model_artifact() -> dict[str, Any]:
    return load_raw_artifact()


def _clamp(value: float, bounds: tuple[int, int, int]) -> int:
    lo, hi, _ = bounds
    return max(lo, min(hi, int(round(value))))


def apply_preset(preset: PresetHome) -> None:
    use_sqm = bool(st.session_state.get("use_sqm", False))
    st.session_state["zip_code"] = preset.zip_code
    st.session_state["beds"] = preset.beds
    st.session_state["baths"] = preset.baths
    if use_sqm:
        st.session_state["size"] = _clamp(sqft_to_sqm(preset.size), SIZE_BOUNDS_SQM)
    else:
        st.session_state["size"] = preset.size
    st.session_state["lot_size_unknown"] = preset.lot_size is None
    if preset.lot_size is not None:
        if use_sqm:
            st.session_state["lot_size"] = _clamp(
                sqft_to_sqm(preset.lot_size), LOT_BOUNDS_SQM
            )
        else:
            st.session_state["lot_size"] = preset.lot_size


def convert_area_units() -> None:
    use_sqm = bool(st.session_state.get("use_sqm", False))
    current_size = float(st.session_state.get("size", 2150))
    current_lot = float(st.session_state.get("lot_size", 5400))
    if use_sqm:
        st.session_state["size"] = _clamp(sqft_to_sqm(current_size), SIZE_BOUNDS_SQM)
        st.session_state["lot_size"] = _clamp(sqft_to_sqm(current_lot), LOT_BOUNDS_SQM)
    else:
        st.session_state["size"] = _clamp(sqm_to_sqft(current_size), SIZE_BOUNDS_SQFT)
        st.session_state["lot_size"] = _clamp(sqm_to_sqft(current_lot), LOT_BOUNDS_SQFT)


artifact = get_model_artifact()
common_zips: list[str] = sorted(str(z) for z in artifact["common_zips"])
zip_options = [*common_zips, OTHER_ZIP_LABEL]
presets = get_demo_presets(common_zips)
default_preset = presets[1]
median_lot_sqft = int(round(float(artifact["median_lot"])))

if "use_sqm" not in st.session_state:
    st.session_state["use_sqm"] = False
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
    st.session_state["lot_size"] = default_preset.lot_size or median_lot_sqft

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
        header_col, unit_col = st.columns([1.4, 1], vertical_alignment="bottom")
        with header_col:
            st.subheader("Property details")
        with unit_col:
            use_sqm = st.toggle(
                "Use square meters (m²)",
                key="use_sqm",
                on_change=convert_area_units,
            )

        unit_label = "m²" if use_sqm else "sq ft"
        size_min, size_max, size_step = SIZE_BOUNDS_SQM if use_sqm else SIZE_BOUNDS_SQFT
        lot_min, lot_max, lot_step = LOT_BOUNDS_SQM if use_sqm else LOT_BOUNDS_SQFT
        median_lot_display = (
            int(round(sqft_to_sqm(median_lot_sqft))) if use_sqm else median_lot_sqft
        )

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

        size_display = st.number_input(
            f"Living area ({unit_label})",
            min_value=size_min,
            max_value=size_max,
            step=size_step,
            key="size",
        )

        lot_size_unknown = st.checkbox(
            f"Lot size unknown (impute training median: {median_lot_display:,} {unit_label})",
            key="lot_size_unknown",
        )

        lot_size_display = st.number_input(
            f"Lot size ({unit_label})",
            min_value=lot_min,
            max_value=lot_max,
            step=lot_step,
            key="lot_size",
            disabled=lot_size_unknown,
        )

size_sqft = sqm_to_sqft(float(size_display)) if use_sqm else float(size_display)
effective_lot_sqft: float | None = (
    None
    if lot_size_unknown
    else (sqm_to_sqft(float(lot_size_display)) if use_sqm else float(lot_size_display))
)
predicted_price = predict_price(
    artifact,
    beds=int(beds),
    baths=float(baths),
    size=size_sqft,
    lot_size=effective_lot_sqft,
    zip_code=str(zip_code),
)
price_per_unit = predicted_price / float(size_display)
summary = get_model_summary(artifact)

with right_col:
    with st.container(border=True):
        st.subheader("Estimated market value")

        metric_col_1, metric_col_2 = st.columns(2)
        with metric_col_1:
            st.metric("Predicted price", f"${predicted_price:,.0f}")
        with metric_col_2:
            st.metric(f"Price per {unit_label}", f"${price_per_unit:,.0f}")

        lot_label = (
            f"median imputed ({median_lot_display:,} {unit_label})"
            if lot_size_unknown
            else f"{int(lot_size_display):,} {unit_label} lot"
        )
        zip_label = (
            "Rare / unlisted zip" if zip_code == OTHER_ZIP_LABEL else f"ZIP {zip_code}"
        )
        st.caption(
            f"{zip_label} · {int(beds)} bd · {baths:.1f} ba · "
            f"{int(size_display):,} {unit_label} · {lot_label}"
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

        st.markdown("**Reference**")
        st.caption(
            "Explore the full dataset analysis, feature engineering, model comparison, "
            "and source code behind this predictor."
        )
        ref_col_1, ref_col_2 = st.columns(2)
        with ref_col_1:
            st.page_link(
                "app_pages/notebook.py",
                label="Open analysis notebook",
                icon=":material/menu_book:",
                width="stretch",
            )
        with ref_col_2:
            st.link_button(
                "View on GitHub",
                "https://github.com/mssio/arti404-streamlit-real-estate",
                icon=":material/code:",
                width="stretch",
            )
