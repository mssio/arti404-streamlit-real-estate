from typing import Any

import streamlit as st

from src.model import (
    OTHER_ZIP_LABEL,
    PresetHome,
    find_hero_image,
    format_price_short,
    get_demo_presets,
    get_model_summary,
    load_price_intervals,
    load_raw_artifact,
    matching_preset_index,
    predict_price,
    price_range,
    round_to_nearest,
    sqft_to_sqm,
    zip_label,
)
from src.units import (
    LOT_FIELD,
    SIZE_FIELD,
    AreaField,
    commit_display,
    sync_display,
    widget_key,
)


@st.cache_resource(max_entries=1)
def get_model_artifact() -> dict[str, Any]:
    return load_raw_artifact()


@st.cache_resource(max_entries=1)
def get_price_intervals() -> dict[str, Any] | None:
    return load_price_intervals()


@st.cache_data(show_spinner=False, max_entries=1000)
def cached_predict(
    beds: int, baths: float, size_sqft: int, lot_sqft: int | None, zip_code: str
) -> float:
    return predict_price(
        get_model_artifact(),
        beds=beds,
        baths=baths,
        size=float(size_sqft),
        lot_size=None if lot_sqft is None else float(lot_sqft),
        zip_code=zip_code,
    )


def apply_preset(preset: PresetHome) -> None:
    st.session_state["zip_code"] = preset.zip_code
    st.session_state["beds"] = preset.beds
    st.session_state["baths"] = preset.baths
    st.session_state["size_sqft"] = preset.size
    st.session_state["lot_size_unknown"] = preset.lot_size is None
    if preset.lot_size is not None:
        st.session_state["lot_sqft"] = preset.lot_size


artifact = get_model_artifact()
intervals = get_price_intervals()
summary = get_model_summary(artifact)
common_zips: list[str] = sorted(str(z) for z in artifact["common_zips"])
zip_options = [*common_zips, OTHER_ZIP_LABEL]
presets = get_demo_presets(common_zips)
default_preset = presets[1]
median_lot_sqft = int(round(float(artifact["median_lot"])))

# One place for state. Living area and lot size are stored in sq ft only;
# the number inputs just display them in the selected unit. The other inputs
# use persist_state="session" so a trip to the notebook page keeps them in
# step with the stored sizes.
st.session_state.setdefault("use_sqm", False)
st.session_state.setdefault("zip_code", default_preset.zip_code)
st.session_state.setdefault("beds", default_preset.beds)
st.session_state.setdefault("baths", default_preset.baths)
st.session_state.setdefault("size_sqft", default_preset.size)
st.session_state.setdefault("lot_size_unknown", False)
st.session_state.setdefault("lot_sqft", default_preset.lot_size or median_lot_sqft)

# Keep the result above the fold: a short, cropped hero, and on narrow
# screens a price bar that stays under the top nav while the form scrolls.
st.html(
    """
    <style>
    /* Show rows 350-799 of the 2000x853 hero (Mount Rainier down to the
       garden). cqw = 1% of the hero's width. The strip is 22.45cqw tall
       (449/2000) and centred at 28.725cqw (574.5/2000). Below 300px the box
       shows the whole strip; wider screens cap at 300px and trim the strip
       evenly from top and bottom (about 50px each at 1920 wide). */
    .st-key-hero { container-type: inline-size; }
    .st-key-hero img {
      width: 100%;
      height: min(22.45cqw, 300px);
      object-fit: cover;
      object-position: center calc(min(22.45cqw, 300px) / 2 - 28.725cqw);
    }
    /* The keyed container's own wrapper is only as tall as the bar, so the
       wrapper (a child of the tall fragment block) is what sticks. */
    :has(> .st-key-mobile_price_bar) { display: none; }
    @media (max-width: 640px) {
      :has(> .st-key-mobile_price_bar) {
        display: flex;
        position: sticky;
        top: 3.75rem;
        z-index: 10;
      }
      .st-key-mobile_price_bar {
        padding: 0.5rem 0.75rem;
        /* Theme colours from .streamlit/config.toml; light-dark() follows
           the app's color-scheme, including the in-app theme switch. */
        background-color: light-dark(#FFFFFF, #09090B);
        border: 1px solid light-dark(#E4E4E7, #27272A);
        border-radius: 6px;
      }
    }
    </style>
    """
)

hero_path = find_hero_image()
if hero_path is not None:
    with st.container(key="hero"):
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


def area_input(
    label: str, state_key: str, field: AreaField, metric: bool, **kwargs: Any
) -> None:
    lo, hi, step = field.bounds(metric)
    st.number_input(
        label,
        min_value=lo,
        max_value=hi,
        step=step,
        key=widget_key(state_key, metric),
        on_change=commit_display,
        args=(st.session_state, state_key, field, metric),
        **kwargs,
    )


@st.fragment
def predictor_section() -> None:
    # Filled after the prediction; CSS shows it only on narrow screens.
    mobile_bar = st.container(key="mobile_price_bar")

    state = st.session_state
    selected = matching_preset_index(
        presets,
        zip_code=state["zip_code"],
        beds=state["beds"],
        baths=state["baths"],
        size_sqft=state["size_sqft"],
        lot_sqft=state["lot_sqft"],
        lot_unknown=state["lot_size_unknown"],
    )

    st.markdown("**Quick demo presets**")
    for idx, (col, preset) in enumerate(zip(st.columns(len(presets)), presets)):
        with col:
            st.button(
                preset.label,
                key=f"preset_{idx}",
                icon=":material/home:",
                type="primary" if idx == selected else "secondary",
                width="stretch",
                on_click=apply_preset,
                args=(preset,),
            )
            st.caption(preset.description)

    left_col, right_col = st.columns([1.15, 1], gap="large")

    with left_col:
        with st.container(border=True):
            header_col, unit_col = st.columns([1.4, 1], vertical_alignment="bottom")
            with header_col:
                st.subheader("Property details")
            with unit_col:
                metric = st.toggle("Metric (m²)", key="use_sqm", persist_state="session")

            unit_label = "m²" if metric else "sq ft"

            zip_code = st.selectbox(
                "Seattle zip code",
                options=zip_options,
                format_func=zip_label,
                key="zip_code",
                persist_state="session",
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
                    persist_state="session",
                )
            with baths_col:
                baths = st.number_input(
                    "Bathrooms",
                    min_value=0.5,
                    max_value=10.0,
                    step=0.5,
                    format="%.1f",
                    key="baths",
                    persist_state="session",
                )

            # Session state already holds this run's checkbox value, so the lot
            # input can sit beside living area with the checkbox underneath.
            lot_unknown = bool(state["lot_size_unknown"])
            size_col, lot_col = st.columns(2)
            with size_col:
                sync_display(state, "size_sqft", SIZE_FIELD, metric)
                area_input(f"Living area ({unit_label})", "size_sqft", SIZE_FIELD, metric)
            with lot_col:
                sync_display(
                    state,
                    "lot_sqft",
                    LOT_FIELD,
                    metric,
                    override_sqft=median_lot_sqft if lot_unknown else None,
                )
                area_input(
                    f"Lot size ({unit_label})",
                    "lot_sqft",
                    LOT_FIELD,
                    metric,
                    disabled=lot_unknown,
                    help="Showing the training median lot size." if lot_unknown else None,
                )
            st.checkbox(
                "Lot size unknown (use training median)",
                key="lot_size_unknown",
                persist_state="session",
            )

    size_sqft = int(state["size_sqft"])
    lot_sqft = None if lot_unknown else int(state["lot_sqft"])
    pred = cached_predict(int(beds), float(baths), size_sqft, lot_sqft, str(zip_code))
    rng = price_range(pred, intervals, summary.mae)
    range_text = f"{format_price_short(rng.low)} to {format_price_short(rng.high)}"
    size_display = sqft_to_sqm(size_sqft) if metric else size_sqft
    lot_display = LOT_FIELD.to_display(
        median_lot_sqft if lot_sqft is None else lot_sqft, metric
    )

    with mobile_bar:
        st.markdown(f"**{range_text}** · {zip_label(zip_code)}")

    with right_col:
        with st.container(border=True):
            st.subheader("Estimated market value")
            st.metric("Estimated price range", range_text)
            st.caption(f"Point estimate: about ${round_to_nearest(pred):,}")
            if rng.approximate and summary.mae is not None:
                st.caption(
                    f"Approximate range: ± the model's average error of "
                    f"${summary.mae / 1000:,.0f}k."
                )
            elif not rng.approximate:
                st.caption("8 in 10 similar homes in our test set sold within this range.")

            st.metric(f"Price per {unit_label}", f"${pred / size_display:,.0f}")

            lot_label = (
                f"median lot ({lot_display:,} {unit_label})"
                if lot_sqft is None
                else f"{lot_display:,} {unit_label} lot"
            )
            st.caption(
                f"{zip_label(zip_code)} · {int(beds)} bd · {baths:.1f} ba · "
                f"{SIZE_FIELD.to_display(size_sqft, metric):,} {unit_label} · {lot_label}"
            )

            st.divider()

            if summary.mae is not None:
                st.markdown(
                    f"Typically within about ${summary.mae / 1000:,.0f}k "
                    "of the actual sale price."
                )
            with st.expander("Model details"):
                lines = [f"- Model: **{summary.model_name}**"]
                if summary.r2 is not None:
                    lines.append(f"- Test R²: **{summary.r2:.3f}**")
                if summary.mae is not None:
                    lines.append(f"- Test MAE: **${summary.mae:,.0f}**")
                if summary.rmse is not None:
                    lines.append(f"- Test RMSE: **${summary.rmse:,.0f}**")
                if intervals is not None:
                    lines.append(
                        f"- Price range: 10th to 90th percentile of actual ÷ predicted "
                        f"price for {intervals['test_size']} test homes, in "
                        f"{len(intervals['bands'])} predicted-price bands"
                    )
                else:
                    lines.append("- Price range: ± test MAE (interval file not found)")
                st.markdown("\n".join(lines))


predictor_section()
