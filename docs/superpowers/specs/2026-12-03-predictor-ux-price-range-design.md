# Predictor UX fixes and price range — Design

**Date:** 2026-12-03
**Status:** Draft, awaiting approval
**Size:** Medium change, one page (`app_pages/predictor.py`) plus model artifacts and tests

## Intent and why
The live predictor at https://seattle-real-estate.streamlit.app/ has a unit toggle that silently changes
values, a single price figure that overstates how precise the model is, and a result that sits below the
fold (and after every input on mobile). This change fixes those problems and polishes the page, keeping the existing look
and structure.

## Goals
1. Unit toggle round-trips exactly: sq ft → m² → sq ft never changes a stored value.
2. The main result is an honest price range, built from the model's real test-set errors.
3. The form and result fit on the first screen at 1036×849; on a 390px phone the price is always visible.
4. Zip codes read as places ("98112 · Madison Park").
5. Polish: lot field, toggle label, Reference section, preset captions and selected state.
6. A widget change reruns only the predictor section, and predictions are cached.

## Non-goals and anti-goals
- No retraining. The model in the reran notebook (`RealEstate2`) predicts identically to the current one (0 difference on 270 sample homes).
- No `st.form` or submit button: live updates stay.
- Anti-goal: any user-visible value changing without the user editing it.
- Anti-goal: a range that looks more precise than the test data supports.

## Constraints
- The dataset has no sale date, so there is **no training date range to show**. (Skipped, by necessity.)
- Predictions are in-process (no HTTP), so the **step 6 throttle does not apply**. (Skipped, by necessity.)
- Streamlit ≥ 1.68 APIs: `@st.fragment`, `st.container(key=...)` (gives a `st-key-*` CSS class), `st.cache_data`/`st.cache_resource`.

## Approaches considered
**Where the range comes from**
- (a) A standalone script that rebuilds the test split and scores the saved model. Never retrains.
- (b) **Chosen by Mario:** new notebook section 5.6 "Prediction Range" that writes `price_intervals.json`
  from the notebook's own test predictions. This keeps the notebook as the single source of truth. Mario reran the
  notebook and supplied the new notebook, HTML, joblib and JSON.
- (c) ±MAE fallback. Kept only as a fallback when the JSON is missing, labelled "approximate".

**Mobile result** (Claude's pick, pending confirmation)
- (a) **Sticky one-line price bar** under the top nav, shown only below ~640px wide. Always visible while editing.
- (b) Static summary card above the form. It scrolls away, so it doesn't stay visible while editing.

**Reference section** (Claude's pick, pending confirmation)
- (a) **Remove it.** The top nav already links to the notebook and GitHub. Update the two tests that check it.
- (b) Keep it and fix the button border, clipping and alignment.

## Decided design

### Artifacts
- Replace `notebooks/RealEstate.ipynb` / `.html` with the supplied `RealEstate2` files, keeping the current filenames. The data now loads from
  the S3 URL, and section 5.6 is new.
- Replace `models/real_estate_model.joblib` with the supplied one (same predictions; stored metrics differ by < $0.02).
- Add `models/price_intervals.json`: 3 bands split by **predicted** price, each with p10/p90 of actual ÷ predicted
  (n = 404 test homes, about 135 per band).

### 1. Unit toggle (`src/units.py`, pure functions, plus the page)
- Canonical state: `st.session_state["size_sqft"]` and `["lot_sqft"]`, always sq ft. Only presets and user edits change them.
- Each unit has its own widget key (`size_input_sqft`, `size_input_sqm`, and likewise for lot). Before rendering, the active widget's
  state is set to the display value from the canonical one (the sq ft input shows it as-is; the m² input shows it converted and rounded).
  The `on_change` callback writes the edit back to canonical, converting m² back to sq ft and rounding to a whole sq ft. Toggling only changes which widget renders.
- Bounds: sq ft size 300–15,000 step 50; m² size 28–1,393 step 5 (the same physical range; m² min
  rounded up and max rounded down, so every m² value maps inside the sq ft range). Lot: sq ft 500–200,000 step 100;
  m² 47–18,580 step 10. These are derived from the sq ft bounds by one helper, so the two units can't drift apart.
- Tests (`tests/test_units.py`): toggling sq ft → m² → sq ft any number of times leaves canonical unchanged
  (2150 and 5400 included, plus a sweep); an m² edit writes back the right sq ft value; displayed values stay within bounds.
  Also an AppTest: toggle twice, and the inputs read 2150 / 5400 again.

### 2. Price range
- `src/model.py`: `load_price_intervals()`, plus `price_range(pred, intervals)` that picks the band by predicted price
  (below/above the edges uses the nearest band) and returns `(pred·p10, pred·p90)`. If the JSON is missing, it returns `pred ± MAE` flagged approximate.
- Result card, top to bottom:
  - **"$0.92M to $1.56M"** as the main figure (`$685k` style below $1M).
  - "Point estimate: about $1,220,000" (rounded to the nearest $10k).
  - "8 in 10 similar homes in our test set sold within this range."
  - Price per sq ft/m² stays as a secondary metric.
- Model summary becomes one plain sentence: "Typically within about $155k of the actual sale price." Underneath it, an
  `st.expander("Model details")` holds the model name, test R², MAE, RMSE, number of test homes, and how the range is built.

### 3. Layout
- Hero: wrapped in `st.container(key="hero")` with CSS `height: 200px; object-fit: cover` on the image. If 200px still
  pushes the price range below the fold at 1036×849, I'll lower it to ~160px (my call), checked in Playwright.
- Mobile: a keyed container rendered at the top of the predictor fragment shows "Est. $0.92M – $1.56M · 98112 Madison Park".
  CSS hides it above 640px; below that it's `position: sticky` under the nav.

### 4. Zip names
- `ZIP_NAMES` dict in `src/model.py` for all 26 modelled zips. It reuses the preset names (98118 South Seattle, 98103 Ballard /
  Phinney, 98112 Madison Park); the other 23 use common Seattle neighbourhood names (my call). Preset descriptions read from
  the same dict. The selectbox uses `format_func` to show "98112 · Madison Park"; its value stays "98112".

### 5. Polish
- Lot size unknown: the lot input stays visible, disabled, showing the imputed median (5,005 sq ft / 465 m²). The user's own
  lot value is kept and comes back when they uncheck the box. (Show the median rather than hide the field: my call, so the
  layout doesn't jump.)
- Toggle label: "Metric (m²)".
- Presets: each button gets a visible caption under it (e.g. "Madison Park · 4 bd, 3.5 ba, 3,650 sq ft"). The preset
  whose values match the current inputs renders as `type="primary"` (selected); others are secondary. Editing any input
  clears the selection naturally.

### 6. Rerun cost
- Model and intervals load once with `@st.cache_resource`.
- `@st.cache_data` on `cached_predict(beds, baths, size_sqft, lot_sqft_or_None, zip)`.
- `@st.fragment` wraps presets, inputs, result card and mobile bar. Hero and title sit outside and don't rerun on widget changes.

### Tests and verification
- Update `tests/test_app.py` for the new result layout and the Reference removal; add `tests/test_units.py` and interval tests in `tests/test_model.py`.
- Run the app locally. Use Playwright at 1036×849 and 390×844 to take screenshots, confirm the range is above the fold and the mobile bar
  sticks, and toggle units twice to confirm 2150 / 5400 come back.
- Update README (model summary, features) to match.

## Left to the builder
- Exact CSS selectors for the hero and mobile bar (verified in the browser).
- Neighbourhood names for the 23 non-preset zips.
- Copy tweaks, as long as the meaning above holds.
