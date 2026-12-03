# Predictor UX Fixes and Price Range Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the unit-toggle drift, show the estimate as an evidence-based price range, get the result above the fold (sticky bar on mobile), label zips with neighbourhoods, polish the form, and limit reruns to the predictor section.

**Architecture:** Pure logic lives in `src/` and is tested with pytest: `src/units.py` (area state) and `src/model.py` (zip names, presets, intervals, formatting). `app_pages/predictor.py` is rewired so that one `@st.fragment` holds presets, inputs, the mobile bar and the result card, and calls a `@st.cache_data` prediction. CSS for the hero crop and the mobile bar targets `st.container(key=...)` classes.

**Tech Stack:** Python ≥ 3.14, Streamlit ≥ 1.68, XGBoost, pytest, `streamlit.testing.v1.AppTest`, Playwright MCP for browser checks. Run everything with `uv run`.

**Spec:** `docs/superpowers/specs/2026-12-03-predictor-ux-price-range-design.md`

## Global Constraints

- No retraining and no notebook edits. The artifacts in `models/` and `notebooks/` are the user-supplied versions already on this branch.
- No `st.form` or submit button; inputs update live.
- The stored living area and lot size are always in **sq ft**, in `st.session_state["size_sqft"]` and `st.session_state["lot_sqft"]`. Only a preset click or a user edit writes them; toggling units never does.
- Bounds: size 300–15,000 sq ft step 50, or 28–1,393 m² step 5. Lot 500–200,000 sq ft step 100, or 47–18,580 m² step 10.
- The value passed to the model stays the plain zip string (e.g. `"98112"`) or `OTHER_ZIP_LABEL`.
- Exact copy:
  - Toggle label: `"Metric (m²)"`.
  - Range caption: `"8 in 10 similar homes in our test set sold within this range."`
  - Accuracy sentence: `"Typically within about $155k of the actual sale price."`, with the number taken from the MAE and rounded to $1k.
  - Fallback range caption: `"Approximate range: ± the model's average error of $155k."`
- Keep the existing theme, the top nav, and the two-column desktop layout. Use sentence-case labels and Material icons, following the `developing-with-streamlit` skill.
- Skipped by necessity, and to be mentioned in the PR: the training-data date range (there is no date column) and the HTTP throttle (there are no remote calls).

## Review Focus

1. **Price near $1M.** A $999,600 estimate should read `"$1.00M"`, not `"$1000k"`. Owner: Task 2, `test_format_price_short_boundaries`.
2. **Predictions outside the band edges.** An estimate below the lowest band or above the highest should use the nearest band, not crash. Owner: Task 2, `test_price_range_clamps_to_edge_bands`.
3. **m² edits at the limits.** Typing 28 or 1,393 m² should store a sq ft value inside 300–15,000. Owner: Task 1, `test_commit_display_at_sqm_bounds_stays_in_sqft_bounds`.
4. **Lot unknown, then toggle, then uncheck.** The user's 5,400 sq ft lot should come back unchanged. Owner: Task 3, `test_lot_unknown_shows_median_and_restores_value`.
5. **`price_intervals.json` missing.** The app should show a ±MAE range labelled approximate. Owner: Task 2, `test_price_range_falls_back_to_mae`.

---

### Task 1: Area state module (unit toggle fix)

**Files:**
- Create: `src/units.py`
- Test: `tests/test_units.py`

**Interfaces:**
- Consumes: `sqft_to_sqm`, `sqm_to_sqft` from `src/model.py` (unchanged).
- Produces:
  - `@dataclass(frozen=True) class AreaField: min_sqft: int; max_sqft: int; step_sqft: int; step_sqm: int`
    - `.bounds(metric: bool) -> tuple[int, int, int]`: `(min, max, step)` in the display unit. The m² min is `ceil` of the converted value and the m² max is `floor`.
    - `.to_display(sqft: float, metric: bool) -> int`: rounded and clamped to the display bounds.
    - `.from_display(value: float, metric: bool) -> int`: converted to sq ft, rounded, and clamped to the sq ft bounds.
  - `SIZE_FIELD = AreaField(300, 15000, 50, 5)` and `LOT_FIELD = AreaField(500, 200000, 100, 10)`
  - `widget_key(state_key: str, metric: bool) -> str`: returns `f"{state_key}__sqm"` or `f"{state_key}__sqft"`.
  - `sync_display(state: MutableMapping[str, Any], state_key: str, field: AreaField, metric: bool, override_sqft: float | None = None) -> None`: sets `state[widget_key(...)] = field.to_display(override_sqft if override_sqft is not None else state[state_key], metric)`. It **never writes `state[state_key]`**.
  - `commit_display(state: MutableMapping[str, Any], state_key: str, field: AreaField, metric: bool) -> None`: sets `state[state_key] = field.from_display(state[widget_key(...)], metric)`. This is the on_change callback body.

- [ ] **Step 1: Write the failing tests** in `tests/test_units.py`

```python
def test_toggle_round_trip_never_changes_stored_values():
    state = {"size_sqft": 2150, "lot_sqft": 5400}
    for metric in [True, False, True, False]:
        sync_display(state, "size_sqft", SIZE_FIELD, metric)
        sync_display(state, "lot_sqft", LOT_FIELD, metric)
    assert state["size_sqft"] == 2150 and state["lot_sqft"] == 5400
    assert state["size_sqft__sqft"] == 2150 and state["lot_sqft__sqft"] == 5400
    assert state["size_sqft__sqm"] == 200 and state["lot_sqft__sqm"] == 502

@pytest.mark.parametrize("sqft", range(300, 15001, 50))
def test_round_trip_sweep_size(sqft):
    state = {"size_sqft": sqft}
    sync_display(state, "size_sqft", SIZE_FIELD, True)
    sync_display(state, "size_sqft", SIZE_FIELD, False)
    assert state["size_sqft"] == sqft == state["size_sqft__sqft"]

def test_sqm_edit_writes_back_sqft():
    state = {"size_sqft": 2150, "size_sqft__sqm": 300}
    commit_display(state, "size_sqft", SIZE_FIELD, True)
    assert state["size_sqft"] == 3229

def test_bounds_in_both_units():
    assert SIZE_FIELD.bounds(False) == (300, 15000, 50)
    assert SIZE_FIELD.bounds(True) == (28, 1393, 5)
    assert LOT_FIELD.bounds(True) == (47, 18580, 10)

def test_commit_display_at_sqm_bounds_stays_in_sqft_bounds():
    for v in SIZE_FIELD.bounds(True)[:2]:
        state = {"size_sqft__sqm": v}
        commit_display(state, "size_sqft", SIZE_FIELD, True)
        assert 300 <= state["size_sqft"] <= 15000

def test_override_displays_value_without_storing():
    state = {"lot_sqft": 5400}
    sync_display(state, "lot_sqft", LOT_FIELD, False, override_sqft=5005)
    assert state["lot_sqft__sqft"] == 5005 and state["lot_sqft"] == 5400
```

- [ ] **Step 2: Run the tests and confirm they fail.** `uv run pytest tests/test_units.py -q` should FAIL with `ModuleNotFoundError: src.units`.
- [ ] **Step 3: Implement `src/units.py`** using the Interfaces block above.
- [ ] **Step 4: Run the tests and confirm they pass.** `uv run pytest tests/test_units.py -q` should PASS.
- [ ] **Step 5: Commit.** `git add src/units.py tests/test_units.py && git commit -m "feat: add unit-safe area state helpers"`

---

### Task 2: Model helpers (zip names, presets, price range) plus new artifacts

**Files:**
- Modify: `src/model.py`
- Test: `tests/test_model.py`
- Add (already on disk, uncommitted): `models/real_estate_model.joblib`, `models/price_intervals.json`, `notebooks/RealEstate.ipynb`, `notebooks/RealEstate.html`

**Interfaces:**
- Produces (all in `src/model.py`):
  - `INTERVALS_PATH = Path("models/price_intervals.json")`
  - `ZIP_NAMES: dict[str, str]`, exactly these 26 entries:
    `98101` Downtown, `98102` Eastlake / Capitol Hill, `98103` Ballard / Phinney, `98105` University District, `98106` Delridge, `98107` Ballard, `98108` Georgetown / Beacon Hill, `98109` Queen Anne / South Lake Union, `98112` Madison Park, `98115` Wedgwood / Ravenna, `98116` West Seattle / Alki, `98117` Crown Hill / Loyal Heights, `98118` South Seattle, `98119` Queen Anne, `98121` Belltown, `98122` Central District, `98125` Lake City / Northgate, `98126` West Seattle / High Point, `98133` Bitter Lake / Haller Lake, `98136` Fauntleroy / Gatewood, `98144` Mount Baker / Beacon Hill, `98146` White Center, `98168` Boulevard Park / Tukwila, `98177` Broadview / Richmond Beach, `98178` Rainier Beach / Skyway, `98199` Magnolia.
  - `zip_label(zip_code: str) -> str`: returns `"98112 · Madison Park"`. `OTHER_ZIP_LABEL` is returned unchanged; an unnamed zip returns the bare zip.
  - In `get_demo_presets`, each `description` becomes `f"{ZIP_NAMES.get(zip, zip)} · {beds} bd, {baths:g} ba, {size:,} sq ft"`. Labels and values stay as they are.
  - `matching_preset_index(presets: list[PresetHome], *, zip_code: str, beds: int, baths: float, size_sqft: int, lot_sqft: int, lot_unknown: bool) -> int | None`: returns the index of the preset whose zip, beds, baths, size and lot all match. A preset lot of `None` matches only when `lot_unknown` is true.
  - `@dataclass(frozen=True) class PriceRange: low: float; high: float; approximate: bool`
  - `load_price_intervals(path: Path = INTERVALS_PATH) -> dict[str, Any] | None`: returns `None` if the file is missing.
  - `price_range(pred: float, intervals: dict[str, Any] | None, mae: float | None) -> PriceRange`:
    - With intervals, use the first band where `pred <= band["max_pred"]`, otherwise the last band. Return `(pred*p10_ratio, pred*p90_ratio, False)`.
    - Without intervals but with an MAE, return `(max(pred-mae, 0), pred+mae, True)`.
    - Without either, return `(pred, pred, True)`.
  - `format_price_short(value: float) -> str`: round to the nearest $1k first. Then return `"$685k"` below $1M, otherwise `f"${value/1e6:.2f}M"`.
  - `round_to_nearest(value: float, step: int = 10_000) -> int`

- [ ] **Step 1: Write the failing tests** (append to `tests/test_model.py`)

```python
def test_zip_label_and_names_cover_common_zips():
    artifact = load_raw_artifact()
    assert set(artifact["common_zips"]) <= set(ZIP_NAMES)
    assert zip_label("98112") == "98112 · Madison Park"
    assert zip_label(OTHER_ZIP_LABEL) == OTHER_ZIP_LABEL
    assert zip_label("98999") == "98999"

def test_preset_descriptions_use_zip_names():
    presets = get_demo_presets(load_raw_artifact()["common_zips"])
    assert presets[2].description == "Madison Park · 4 bd, 3.5 ba, 3,650 sq ft"

def test_matching_preset_index():
    presets = get_demo_presets(load_raw_artifact()["common_zips"])
    p = presets[1]
    assert matching_preset_index(presets, zip_code=p.zip_code, beds=p.beds, baths=p.baths,
        size_sqft=p.size, lot_sqft=p.lot_size, lot_unknown=False) == 1
    assert matching_preset_index(presets, zip_code=p.zip_code, beds=p.beds, baths=p.baths,
        size_sqft=p.size + 50, lot_sqft=p.lot_size, lot_unknown=False) is None

def test_price_intervals_file_has_three_contiguous_bands():
    bands = load_price_intervals()["bands"]
    assert len(bands) == 3
    assert bands[0]["max_pred"] == bands[1]["min_pred"]
    assert all(b["p10_ratio"] < 1 < b["p90_ratio"] for b in bands)

def test_price_range_uses_band_ratios():
    r = price_range(1_000_000, load_price_intervals(), 154_874)
    assert not r.approximate
    assert round(r.low) == 762_543 and round(r.high) == 1_297_947

def test_price_range_clamps_to_edge_bands():
    iv = load_price_intervals()
    assert price_range(100_000, iv, None).low == pytest.approx(100_000 * iv["bands"][0]["p10_ratio"])
    assert price_range(9_000_000, iv, None).high == pytest.approx(9_000_000 * iv["bands"][-1]["p90_ratio"])

def test_price_range_falls_back_to_mae(tmp_path):
    iv = load_price_intervals(tmp_path / "missing.json")
    assert iv is None
    assert price_range(500_000, iv, 154_874) == PriceRange(345_126, 654_874, True)

def test_format_price_short_boundaries():
    assert format_price_short(684_600) == "$685k"
    assert format_price_short(999_600) == "$1.00M"
    assert format_price_short(1_356_000) == "$1.36M"
    assert round_to_nearest(1_224_999) == 1_220_000
```

- [ ] **Step 2: Run the tests and confirm they fail.** `uv run pytest tests/test_model.py -q` should FAIL with `ImportError` (the names aren't defined yet).
- [ ] **Step 3: Implement the Interfaces block in `src/model.py`.**
- [ ] **Step 4: Run the full suite.** `uv run pytest -q` should PASS, with the existing tests still green.
- [ ] **Step 5: Commit** the code together with the user-supplied artifacts:
  `git add src/model.py tests/test_model.py models/ notebooks/ && git commit -m "feat: price range from test-set residuals, zip names, updated notebook artifacts"`

---

### Task 3: Predictor page rewiring (fragment, caching, inputs, result card)

**Files:**
- Modify: `app_pages/predictor.py` (full restructure)
- Test: `tests/test_app.py`

**Interfaces:**
- Consumes: everything Task 1 produces; `ZIP_NAMES`, `zip_label`, `matching_preset_index`, `load_price_intervals`, `price_range`, `format_price_short` and `round_to_nearest` from Task 2.
- Produces (used by Task 4):
  - The containers `st.container(key="hero")`, wrapping `st.image`, and `st.container(key="mobile_price_bar")`, created as the first element inside the fragment and filled after the prediction is made.
  - The mobile bar text: `f"**{low} to {high}** · {zip_label(zip_code)}"`.
- Page structure, top to bottom:
  1. Cached loaders:
     - `@st.cache_resource get_model_artifact()`, as it is now.
     - `@st.cache_resource get_price_intervals()`
     - `@st.cache_data(show_spinner=False) cached_predict(beds: int, baths: float, size_sqft: int, lot_sqft: int | None, zip_code: str) -> float`, which calls `predict_price(get_model_artifact(), ...)`.
  2. Session-state defaults:
     - `size_sqft`, `lot_sqft` and the other inputs come from preset 1.
     - `use_sqm=False` and `lot_size_unknown=False`.
  3. Hero container, title and caption. These sit outside the fragment.
  4. `@st.fragment def predictor_section()`, called once:
     - **Mobile bar:** the empty keyed container.
     - **Presets:**
       - Each preset is a column with an `st.button` and an `st.caption(preset.description)`. Drop the `help=` tooltip.
       - Set `type="primary"` on the index from `matching_preset_index`, `"secondary"` otherwise.
       - Keep the keys `preset_{idx}`.
       - `apply_preset` writes `size_sqft`, `lot_sqft` (only when the preset lot isn't `None`), `lot_size_unknown`, `zip_code`, `beds` and `baths`.
     - **Left column, toggle:**
       - `st.toggle("Metric (m²)", key="use_sqm")`, with no on_change.
       - The size and lot inputs then render with `sync_display` called before each `st.number_input(key=widget_key(...), on_change=commit_display, args=(st.session_state, key, field, metric), min/max/step=field.bounds(metric))`.
     - **Left column, lot unknown:**
       - Call `sync_display(..., override_sqft=median_lot)` and `disabled=True`.
       - The checkbox label is `"Lot size unknown (use training median)"`.
     - **Left column, zip selectbox:** `format_func=zip_label`.
     - **Right column, result card:**
       - `st.metric("Estimated price range", f"{format_price_short(low)} to {format_price_short(high)}")`.
       - Then the caption `f"Point estimate: about ${round_to_nearest(pred):,}"`.
       - Then the range caption, or the fallback caption from the Global Constraints.
       - Then `st.metric(f"Price per {unit}", ...)`.
       - Then the inputs summary caption, now using `zip_label`.
       - Then a divider.
       - Then the accuracy sentence and an `st.expander("Model details")` with the model name, test R², MAE, RMSE, the 404 test homes, and one line on how the range is built.
       - **Remove the Reference section.**
  - Delete `convert_area_units`, `_clamp` and the old `SIZE_/LOT_BOUNDS_*` constants.

- [ ] **Step 1: Update `tests/test_app.py` so it fails against the old page**
  - In `test_predictor_page_loads_and_shows_prediction`, replace the page_link and link_button assertions with:
    - `assert " to " in at.metric[0].value`
    - `assert not any(l.value == "Open analysis notebook" for l in at.page_link)`
    - `assert at.expander`
  - Replace `test_unit_toggle_switches_to_square_meters` with:

```python
def test_unit_toggle_twice_restores_values():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    at.toggle(key="use_sqm").set_value(True).run()
    assert at.number_input(key="size_sqft__sqm").value == 200
    assert at.metric[1].label == "Price per m²"
    at.toggle(key="use_sqm").set_value(False).run()
    assert at.number_input(key="size_sqft__sqft").value == 2150
    assert at.number_input(key="lot_sqft__sqft").value == 5400

def test_sqm_edit_updates_stored_sqft():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    at.toggle(key="use_sqm").set_value(True).run()
    at.number_input(key="size_sqft__sqm").set_value(300).run()
    assert at.session_state["size_sqft"] == 3229

def test_lot_unknown_shows_median_and_restores_value():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    at.checkbox(key="lot_size_unknown").check().run()
    lot = at.number_input(key="lot_sqft__sqft")
    assert lot.value == 5005 and lot.disabled
    at.toggle(key="use_sqm").set_value(True).run()
    at.toggle(key="use_sqm").set_value(False).run()
    at.checkbox(key="lot_size_unknown").uncheck().run()
    assert at.number_input(key="lot_sqft__sqft").value == 5400

def test_zip_selectbox_shows_names_and_preset_selected_state():
    at = AppTest.from_file(APP_PATH, default_timeout=10).run()
    assert "98112 · Madison Park" in at.selectbox(key="zip_code").options
    at.button(key="preset_2").click().run()
    assert at.selectbox(key="zip_code").value == "98112"
    assert at.button(key="preset_2").proto.type == "primary"
    assert at.button(key="preset_1").proto.type == "secondary"
```

- [ ] **Step 2: Run the tests and confirm they fail.** `uv run pytest tests/test_app.py -q` should FAIL on the new tests (for example, key `size_sqft__sqm` not found).
- [ ] **Step 3: Restructure `app_pages/predictor.py`** as described in Interfaces.
- [ ] **Step 4: Run the full suite.** `uv run pytest -q` should PASS.
- [ ] **Step 5: Commit.** `git commit -am "fix: unit toggle no longer drifts; price range result; fragment and cached predictions"`

---

### Task 4: Above-the-fold layout (hero crop, mobile sticky bar) and browser verification

**Files:**
- Modify: `app_pages/predictor.py` (one `st.html("<style>…</style>")` block near the top)
- Modify: `README.md`

**Interfaces:**
- Consumes: the `st-key-hero` and `st-key-mobile_price_bar` containers from Task 3.

- [ ] **Step 1: Add the CSS**
  - `.st-key-hero img { height: 200px; width: 100%; object-fit: cover; }`
  - `.st-key-mobile_price_bar { display: none; }`
  - `@media (max-width: 640px)`: show the bar with `position: sticky`, `top` just under the top nav, `z-index` above the content, an opaque background that follows the theme in light and dark, and a bottom border.
  - Verify the selector names and the sticky behaviour in the browser. If an ancestor's overflow breaks `sticky`, fall back to `position: fixed` plus top padding on the block.
- [ ] **Step 2: Run the app.** `uv run streamlit run app.py --server.headless true --server.port 8599`, in the background.
- [ ] **Step 3: Check the desktop layout with Playwright at 1036×849.**
  - Screenshot the page.
  - The price-range metric's bounding box bottom should be at most 849, and the size and lot inputs should be visible.
  - The mobile bar should be hidden.
  - If the range sits below the fold, lower the hero to 160px and recheck.
- [ ] **Step 4: Check the mobile layout with Playwright at 390×844.**
  - Take a screenshot at the top of the page and another after scrolling to the lot input.
  - The mobile bar should be visible in both, and its text should change after editing the size.
- [ ] **Step 5: Check the toggle round-trip in the browser.** Load the family preset, toggle Metric on and then off, and read the inputs: they should be 2150 and 5400. Check both the light and dark themes.
- [ ] **Step 6: Update `README.md`.**
  - Features: price range, zip names, preset captions, the "Metric (m²)" toggle, and the sticky mobile bar.
  - Model summary: add a "Prediction range" row (3 bands, p10–p90 of actual ÷ predicted, 404 test homes).
  - Project structure: add `models/price_intervals.json`, `src/units.py` and `tests/test_units.py`.
- [ ] **Step 7: Run the full suite and commit.** `uv run pytest -q` should PASS. Then `git commit -am "feat: compact hero and sticky mobile price bar; docs"`.

---

### Task 5: Pull request

- [ ] **Step 1: Push and open the PR.** `git push -u origin fix/predictor-ux-price-range`, then create the PR against `main`.
  - The body should cover changes by spec item, the Playwright results (screenshots described), and the skipped items: the date range (there is no date column) and the HTTP throttle (there are no remote calls).
  - It should note that the model is unchanged: identical predictions, and stored metrics that differ by less than $0.02.
  - End the body with the attribution line.
- [ ] **Step 2: Link the PR** with `link_pull_request`.
