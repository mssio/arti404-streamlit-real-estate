# Seattle Real Estate Price Predictor — Streamlit App Design

**Date:** 2026-12-02  
**Status:** Approved  
**Size:** Small standalone app (two pages)

## Intent & Why
Build a clean, polished two-page Streamlit app for a final class activity, designed for a live demonstration to the instructor and classmates. The app lets viewers interactively run the trained Seattle real estate price prediction model (`models/real_estate_model.joblib`) and inspect the full exploratory analysis and modeling notebook (`notebooks/RealEstate.html`) in one place.

## Goals, Non-Goals, & Anti-Goals
- **Goals:**
  - Make a strong visual first impression with a modern Pacific Northwest / Seattle architectural hero banner and a crisp light/dark theme.
  - Let users predict Seattle home prices with exact parity to the notebook's preprocessing (`lot_size_missing` indicator, `median_lot` imputation, `np.log` on `size` and `lot_size`, `"Rare"` zip code bucketing, one-hot alignment to `columns`, and `np.exp` on the model output).
  - Provide 3 one-click sample Seattle homes for effortless live demonstration.
  - Link directly from the predictor page to the embedded notebook route as a reference.
  - Render `notebooks/RealEstate.html` cleanly on its own route with a download option.
- **Non-Goals:**
  - Retraining the model, editing the notebook, or connecting to live real estate APIs.
  - Adding multi-chart dashboards or heavy analytics on the predictor page.
- **Anti-Goals:**
  - Cluttered single-page scrolling during a live demo.
  - Hard-failing when the Midjourney hero image hasn't been dropped into `assets/` yet (must show a clean placeholder callout instead).
  - Deprecated Streamlit APIs (`use_container_width`, `st.components.v1.html`, legacy `pages/` folder).

## Constraints
- **Missing dependency:** `models/real_estate_model.joblib` contains a pickled XGBoost model; `xgboost` must be added to `pyproject.toml` and installed in `.venv`.
- **Streamlit standards:** Follow `developing-with-streamlit` (`st.navigation` + `st.Page` with `app_pages/`, `st.iframe` for HTML embedding, `@st.cache_resource` for model loading, `@st.cache_data` for HTML reading, `.streamlit/config.toml` theme, sentence casing, Material Symbols icons, accessible `alt=` text and real widget labels, and verification via the Streamlit agent API).

## Approaches Considered
1. **Approach A — Focused Two-Page Product Demo *(Selected)*:** `st.navigation` with Price Predictor as default landing page (hero image, two-column input/result layout, 3 one-click presets, model summary caption, and direct link to the Notebook route) and Analysis Notebook as the second route (`st.iframe` + download). Chosen because it fits cleanly on screen for a live demo and keeps the focus sharp.
2. **Approach B — Product Demo + Model Comparison Visuals:** Same as A, plus an extra collapsible model-comparison chart on the predictor page and a second Midjourney banner on the notebook page. Dropped to keep the predictor page uncluttered and avoid requiring multiple generated images.
3. **Approach C — Minimal Utility App:** Bare-bones form + iframe with no theme, presets, or summary metrics. Dropped because it is less polished for a class presentation.

## Decided Design

### App Structure & Routes
- `app.py` — Entrypoint configuring `st.navigation` (top navigation bar) with two `st.Page` routes:
  1. `app_pages/predictor.py` — **Price predictor** (default route, `url_path="predictor"`)
  2. `app_pages/notebook.py` — **Analysis notebook** (`url_path="notebook"`)
- `src/model.py` — Cached model loader (`@st.cache_resource`) and prediction helper replicating the notebook's exact feature pipeline.
- `.streamlit/config.toml` — Clean light/dark theme (`shadcn-dual` style) with wide layout defaults.
- `assets/hero_seattle_home.png` — User-generated Midjourney hero banner (graceful placeholder if not yet present).

### Layout Sketch

**Page 1 — Price predictor (default):**
```text
+-------------------------------------------------------------------+
| [ Wide Midjourney Hero Banner: Modern Seattle Home (16:5 / 21:9) ]|
+-------------------------------------------------------------------+
| Seattle home price predictor                                      |
| Estimate residential prices using the trained XGBoost model.      |
|                                                                   |
| Quick demo presets: [ Starter bungalow ] [ Family home ] [ Luxury]|
|                                                                   |
| +-------------------------------+ +-----------------------------+ |
| | Property details              | | Estimated market value      | |
| | - Zip code (select + Other)   | |   $845,000                  | |
| | - Bedrooms  |  Bathrooms      | |   $402 / sq ft              | |
| | - Living area (sq ft)         | |                             | |
| | - [ ] Lot size unknown        | | Model: XGBoost (from saved  | |
| | - Lot size (sq ft)            | | results: R² / MAE summary)  | |
| |                               | |                             | |
| | [ Predict price ]             | | Reference                   | |
| +-------------------------------+ | [ View analysis notebook ->]| |
|                                   +-----------------------------+ |
+-------------------------------------------------------------------+
```

**Page 2 — Analysis notebook:**
```text
+-------------------------------------------------------------------+
| Analysis notebook               [ <- Back to predictor ] [Download]|
| Full EDA, feature engineering, and model comparison.              |
+-------------------------------------------------------------------+
| [ st.iframe embedding notebooks/RealEstate.html (full width)    ] |
+-------------------------------------------------------------------+
```

## What's Left to the Builder
- Exact widget min/max/step bounds informed by the training data / saved artifact.
- Selecting the 3 representative Seattle preset homes from `common_zips` once `xgboost` is installed and the joblib contents are inspected.
- Exact `st.iframe` height and responsive spacing polish.
- Verification with `ty`/`mypy` (if available) and the Streamlit agent API + accessibility checklist.

## Midjourney Image Prompt (for `assets/hero_seattle_home.png`)
Save the generated wide banner image to `assets/hero_seattle_home.png`:

> **Prompt:**
> `Architectural photography of a modern Pacific Northwest luxury home in Seattle at golden hour, warm cedar wood siding, floor-to-ceiling glass windows glowing softly from inside, surrounded by lush green Douglas fir trees, Puget Sound water and subtle Mount Rainier silhouette in the misty background, crisp natural daylight, ultra-clean editorial real estate magazine aesthetic, shot on 24mm tilt-shift lens, realistic lighting, high detail, no text, no watermark --ar 21:9 --style raw --v 6.1`
