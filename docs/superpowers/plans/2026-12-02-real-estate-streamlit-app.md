# Seattle Real Estate Price Predictor Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a polished two-page Streamlit app for a live class demo that predicts Seattle home prices using `models/real_estate_model.joblib` (with a Midjourney hero banner and 3 demo presets) and displays `notebooks/RealEstate.html` on a linked second route.

**Architecture:** `app.py` configures top navigation via `st.navigation` and `st.Page` pointing to `app_pages/predictor.py` (default) and `app_pages/notebook.py`. Model loading and feature preprocessing live in `src/model.py` (cached via `@st.cache_resource` in the Streamlit layer) so the pure prediction logic is directly unit-tested with pytest while UI flows are verified with `st.testing.v1.AppTest` and the Streamlit agent API.

**Tech Stack:** Python 3.14, Streamlit 1.68, XGBoost, scikit-learn, pandas, numpy, joblib, pytest, `uv`.

**Spec:** `docs/superpowers/specs/2026-12-02-real-estate-streamlit-app-design.md`

## Global Constraints
- Follow `developing-with-streamlit` rules: no `use_container_width` (use `width="stretch"` / `width="content"`), no `st.components.v1.html` (use `st.iframe`), `app_pages/` directory (never `pages/`), sentence casing for titles/labels, Material Symbols (`:material/...:`) icons, keyword-only `alt=` on `st.image` and `st.iframe`, real labels on all input widgets, no flattening global `page_title` in `st.set_page_config`.
- Add `xgboost` to `pyproject.toml` and install into `.venv` so `models/real_estate_model.joblib` loads cleanly.
- Styling via `.streamlit/config.toml` (`shadcn-dual` light/dark theme) — no custom CSS.
- Graceful fallback if `assets/hero_seattle_home.png` or `notebooks/RealEstate.html` is missing.

## Review Focus
- **Unknown lot size (`lot_size=None`):** Must set `lot_size_missing = 1` and impute `lot_size = median_lot` before `np.log`, matching section 3.2–3.3 of the notebook.
- **Unlisted / `"Other"` zip code:** Must map to `"Rare"` (matching section 3.4) and align cleanly to `columns` with zeroed non-matching zip dummies instead of raising `KeyError`.
- **Non-positive `size` or `lot_size` (`<= 0`):** Must raise `ValueError` before `np.log` rather than producing `-inf`/`NaN` predictions.
- **Missing hero image file:** Predictor page must render a clean `st.info` placeholder instead of crashing with `FileNotFoundError`.
- **Missing notebook HTML file:** Notebook page must render a clean `st.error` callout instead of crashing.

---

### Task 1: Dependencies & Model Prediction Module

**Files:**
- Modify: `pyproject.toml`
- Create: `src/__init__.py`
- Create: `src/model.py`
- Create: `tests/test_model.py`

**Interfaces:**
- Produces in `src/model.py`:
  - `MODEL_PATH: Path` (`Path("models/real_estate_model.joblib")`)
  - `OTHER_ZIP_LABEL: str` (`"Other / unlisted zip code"`)
  - `dataclass PresetHome(label: str, description: str, zip_code: str, beds: int, baths: float, size: int, lot_size: int | None)`
  - `dataclass ModelSummary(model_name: str, r2: float | None, mae: float | None, rmse: float | None)`
  - `load_raw_artifact(path: Path = MODEL_PATH) -> dict[str, Any]`
  - `build_feature_row(artifact: dict[str, Any], *, beds: int, baths: float, size: float, lot_size: float | None, zip_code: str) -> pd.DataFrame`
  - `predict_price(artifact: dict[str, Any], *, beds: int, baths: float, size: float, lot_size: float | None, zip_code: str) -> float`
  - `get_model_summary(artifact: dict[str, Any]) -> ModelSummary`
  - `get_demo_presets(common_zips: list[str]) -> list[PresetHome]`
  - `find_hero_image(assets_dir: Path = Path("assets")) -> Path | None`

- [ ] **Step 1: Add `xgboost` and dev `pytest` via `uv`**

Run: `uv add xgboost && uv add --dev pytest`
Expected: `pyproject.toml` and `uv.lock` updated; `.venv/bin/python -c "import xgboost, joblib; print(list(joblib.load('models/real_estate_model.joblib').keys()))"` succeeds and prints the artifact keys.

- [ ] **Step 2: Write failing unit tests in `tests/test_model.py`**

```python
import math
import pytest
from src.model import (
    OTHER_ZIP_LABEL,
    build_feature_row,
    get_demo_presets,
    get_model_summary,
    load_raw_artifact,
    predict_price,
)


def test_predict_price_known_zip_returns_positive_finite_float():
    artifact = load_raw_artifact()
    zip_code = artifact["common_zips"][0]
    price = predict_price(
        artifact, beds=3, baths=2.0, size=1800, lot_size=5000, zip_code=zip_code
    )
    assert isinstance(price, float)
    assert math.isfinite(price) and 50_000 < price < 10_000_000


def test_unknown_lot_size_sets_missing_flag_and_uses_median():
    artifact = load_raw_artifact()
    row = build_feature_row(
        artifact,
        beds=2,
        baths=1.5,
        size=1200,
        lot_size=None,
        zip_code=artifact["common_zips"][0],
    )
    assert list(row.columns) == artifact["columns"]
    assert row["lot_size_missing"].iloc[0] == 1
    assert math.isclose(row["lot_size"].iloc[0], math.log(artifact["median_lot"]))


def test_unlisted_zip_maps_to_rare_and_predicts():
    artifact = load_raw_artifact()
    price = predict_price(
        artifact, beds=3, baths=2.0, size=1600, lot_size=4500, zip_code=OTHER_ZIP_LABEL
    )
    assert math.isfinite(price) and price > 0


@pytest.mark.parametrize("size,lot_size", [(0, 4000), (-100, 4000), (1500, 0), (1500, -50)])
def test_non_positive_areas_raise_value_error(size, lot_size):
    artifact = load_raw_artifact()
    with pytest.raises(ValueError):
        build_feature_row(
            artifact,
            beds=3,
            baths=2.0,
            size=size,
            lot_size=lot_size,
            zip_code=artifact["common_zips"][0],
        )


def test_model_summary_and_demo_presets():
    artifact = load_raw_artifact()
    summary = get_model_summary(artifact)
    assert summary.model_name
    presets = get_demo_presets(artifact["common_zips"])
    assert len(presets) == 3
    for preset in presets:
        price = predict_price(
            artifact,
            beds=preset.beds,
            baths=preset.baths,
            size=preset.size,
            lot_size=preset.lot_size,
            zip_code=preset.zip_code,
        )
        assert math.isfinite(price) and price > 0
```

- [ ] **Step 3: Run tests to verify they fail**

Run: `.venv/bin/pytest tests/test_model.py -v`
Expected: FAIL (`ModuleNotFoundError: No module named 'src'`).

- [ ] **Step 4: Implement `src/__init__.py` and `src/model.py`**

Implement `load_raw_artifact`, `build_feature_row`, `predict_price`, `get_model_summary`, and `get_demo_presets` in `src/model.py`:
- Validate `size > 0` and (when `lot_size is not None`) `lot_size > 0`, raising `ValueError`.
- Replicate notebook sections 3.2–3.4: set `lot_size_missing = 1` if `lot_size is None` else `0`; fill `lot_size` with `artifact["median_lot"]`; apply `np.log` to columns listed in `artifact["log_features"]`; bucket zip codes not in `artifact["common_zips"]` (including `OTHER_ZIP_LABEL`) to `"Rare"`; set the matching `zip_code_<bucket>` column (if present in `artifact["columns"]`) to `1` and all other zip columns to `0`; order columns strictly to `artifact["columns"]`; apply `artifact["scaler"].transform` if `scaler` is not `None`; apply `np.exp` on the prediction if `artifact["log_target"]` is `True`.
- Parse `artifact["results"]` robustly (whether list of dicts or DataFrame) to extract the best model name and R²/MAE/RMSE metrics for `get_model_summary`.
- Return 3 realistic Seattle demo presets (`Starter bungalow`, `Family home`, `Luxury view home`) using zips guaranteed to be in `common_zips`.

- [ ] **Step 5: Run unit tests to verify they pass**

Run: `.venv/bin/pytest tests/test_model.py -v`
Expected: All tests PASS.

- [ ] **Step 6: Commit Task 1**

```bash
git add pyproject.toml uv.lock src/__init__.py src/model.py tests/test_model.py docs/superpowers/specs/2026-12-02-real-estate-streamlit-app-design.md docs/superpowers/plans/2026-12-02-real-estate-streamlit-app.md assets/hero_seattle_home.png
git commit -m "feat: add xgboost dependency and real estate prediction module"
```

---

### Task 2: Streamlit Theme, Multipage Entrypoint, and Pages

**Files:**
- Create: `.streamlit/config.toml`
- Modify: `app.py`
- Create: `app_pages/predictor.py`
- Create: `app_pages/notebook.py`

**Interfaces:**
- Consumes from `src/model.py`: `MODEL_PATH`, `OTHER_ZIP_LABEL`, `PresetHome`, `ModelSummary`, `load_raw_artifact`, `predict_price`, `get_model_summary`, `get_demo_presets`.
- Produces routes in `app.py`:
  - `app_pages/predictor.py` (`title="Price predictor"`, `icon=":material/home_work:"`, `url_path="predictor"`, `default=True`)
  - `app_pages/notebook.py` (`title="Analysis notebook"`, `icon=":material/menu_book:"`, `url_path="notebook"`)

- [ ] **Step 1: Create `.streamlit/config.toml`**

Copy the `shadcn-dual` theme configuration from `.agents/skills/developing-with-streamlit/assets/templates/themes/configs/shadcn-dual.toml` into `.streamlit/config.toml` so both light and dark modes work cleanly with accessible contrast.

- [ ] **Step 2: Update `app.py` with `st.navigation` and `st.Page`**

Configure `st.set_page_config(layout="wide")` (omitting global `page_title` so each `st.Page` title sets the browser tab title), define the two `st.Page` entries with Material Symbols icons and concise `help=` descriptions, call `st.navigation(pages, position="top")`, and execute `page.run()`.

- [ ] **Step 3: Create `app_pages/predictor.py`**

Build the predictor page as a direct script:
- `@st.cache_resource` wrapper around `load_raw_artifact()` to load the model once.
- Resolve `assets/hero_seattle_home.png` (or `.jpg`/`.webp`); render via `st.image(hero_path, width="stretch", alt="Modern Pacific Northwest cedar and glass home overlooking Puget Sound and Mount Rainier at golden hour")` if present, otherwise `st.info(..., title="Hero image placeholder")`.
- Page heading (`st.title("Seattle home price predictor")`) and concise `st.caption`.
- Quick demo presets row using `st.container(horizontal=True)` with 3 preset buttons (`key="preset_0"`, `key="preset_1"`, `key="preset_2"`) that populate `st.session_state` inputs on click.
- Two-column layout (`st.columns([1.15, 1], gap="large")`):
  - **Left column** (`st.container(border=True)`): Property details inputs (`zip_code` `st.selectbox`, `beds` & `baths` side-by-side `st.number_input`, `size` `st.number_input`, `lot_size_unknown` `st.checkbox`, `lot_size` `st.number_input` disabled when unknown is checked) — all with real labels and explicit `key=` values — plus a primary `st.button("Predict price", type="primary", icon=":material/calculate:", width="stretch", key="predict_btn")` (or reactive prediction that always displays the current estimate and updates on click/change). Keeping inputs reactive or form-based: since `lot_size_unknown` toggles `lot_size` disabled state and presets update widget state, direct widgets with instant prediction (XGBoost single-row inference takes <5ms) + clear state keys give the smoothest live demo experience without stale form state.
  - **Right column** (`st.container(border=True)`):
    - Estimated market value via `st.metric("Estimated market value", f"${price:,.0f}")` and `st.metric("Estimated price per sq ft", f"${price / size:,.0f}")` side by side.
    - Input summary line (`st.caption`) showing selected zip, beds/baths, living area, and lot size (or "median lot imputed").
    - Model summary from `get_model_summary(artifact)` (model name + R² / MAE if available).
    - Reference section with `st.page_link("app_pages/notebook.py", label="Open analysis notebook", icon=":material/menu_book:", width="stretch")` and a short note explaining it contains the full EDA, feature engineering, and model comparison.

- [ ] **Step 4: Create `app_pages/notebook.py`**

Build the notebook viewer page as a direct script:
- Top bar (`st.container(horizontal=True, vertical_alignment="bottom")`): `st.title("Analysis notebook")` + `st.page_link("app_pages/predictor.py", label="Back to predictor", icon=":material/arrow_back:")` + `st.download_button` (when file exists) for `RealEstate.html`.
- `st.caption` summarizing the notebook (EDA, feature engineering, model comparison, and joblib export).
- If `Path("notebooks/RealEstate.html").exists()`, render via `st.iframe(Path("notebooks/RealEstate.html"), height=850, alt="Exported Jupyter notebook covering Seattle real estate exploratory data analysis, feature engineering, and price prediction models")`. Otherwise render `st.error(..., title="Notebook file not found")`.

- [ ] **Step 5: Commit Task 2**

```bash
git add .streamlit/config.toml app.py app_pages/predictor.py app_pages/notebook.py
git commit -m "feat: build two-page Streamlit app for predictor and notebook"
```

---

### Task 3: AppTest UI Suite, Accessibility Gate, and Agent API Verification

**Files:**
- Create: `tests/test_app.py`

**Interfaces:**
- Tests `app.py`, `app_pages/predictor.py`, and `app_pages/notebook.py` via `st.testing.v1.AppTest`.

- [ ] **Step 1: Write `tests/test_app.py`**

```python
from pathlib import Path
from unittest.mock import patch
from streamlit.testing.v1 import AppTest


def test_predictor_page_loads_and_shows_prediction():
    at = AppTest.from_file("app.py", default_timeout=10).run()
    assert not at.exception
    assert len(at.metric) >= 2
    assert at.metric[0].value.startswith("$")
    assert any(link.value == "Open analysis notebook" for link in at.page_link)


def test_preset_button_updates_prediction():
    at = AppTest.from_file("app.py", default_timeout=10).run()
    initial_price = at.metric[0].value
    at.button(key="preset_2").click().run()
    assert not at.exception
    assert at.metric[0].value != initial_price


def test_unknown_lot_size_toggle_runs_without_error():
    at = AppTest.from_file("app.py", default_timeout=10).run()
    at.checkbox(key="lot_size_unknown").check().run()
    assert not at.exception
    assert at.metric[0].value.startswith("$")


def test_notebook_page_switches_and_renders():
    at = AppTest.from_file("app.py", default_timeout=10).run()
    at.switch_page("app_pages/notebook.py").run()
    assert not at.exception
    assert any(link.value == "Back to predictor" for link in at.page_link)


def test_missing_hero_image_shows_placeholder():
    with patch("src.model.find_hero_image", return_value=None):
        at = AppTest.from_file("app.py", default_timeout=10).run()
    assert not at.exception
    assert at.info
```

- [ ] **Step 2: Run full pytest suite**

Run: `.venv/bin/pytest -v`
Expected: All model and AppTest tests PASS.

- [ ] **Step 3: Verify in the running app via Streamlit Agent API (Step 4 of `developing-with-streamlit`)**

Start headless Streamlit server on `127.0.0.1:8765` with `--server.enableAgentApi=true`, wait for `/_stcore/health` to print `ok`, then:
1. `POST /_stcore/agent/interact` with `{}` → confirm `status: "ready"`, hero image present, metrics rendered, no exceptions.
2. Trigger a preset button and toggle `lot_size_unknown` via `session_id` → confirm updated prediction and `status: "ready"`.
3. Navigate to `page: "notebook"` → confirm `status: "ready"` and iframe rendered.
4. Check server console logs for any warnings or deprecations, and verify the `references/accessibility.md` checklist.
5. Stop the headless server.

- [ ] **Step 4: Commit Task 3**

```bash
git add tests/test_app.py
git commit -m "test: add AppTest UI suite for predictor and notebook pages"
```

---

### Task 4: GitHub Actions Auto-Tagging Workflow

**Files:**
- Create: `.github/workflows/auto-tag.yml`

**Interfaces:**
- Triggered on `pull_request` (`types: [closed]`) targeting `main` when `github.event.pull_request.merged == true`.
- Reads PR labels:
  - `release:major` or `major` → bumps major (`v(X+1).0.0`)
  - `release:minor` or `minor` → bumps minor (`vX.(Y+1).0`)
  - `release:patch` or `patch` → bumps patch (`vX.Y.(Z+1)`)
  - If multiple release labels exist, highest precedence wins (`major` > `minor` > `patch`).
  - If no release label is present, exits cleanly without creating a tag.

- [ ] **Step 1: Create `.github/workflows/auto-tag.yml`**

Create a GitHub Actions workflow with `permissions: { contents: write }`:
1. Checkout with `fetch-depth: 0` (so all existing tags are fetched).
2. Determine bump level from `${{ toJson(github.event.pull_request.labels.*.name) }}`.
3. If bump level is set: find latest `v*.*.*` tag (default `v0.0.0`), compute next semver tag, create an annotated git tag pointing to `github.event.pull_request.merge_commit_sha`, push the tag, and create a GitHub Release with `--generate-notes` via `gh release create`.

- [ ] **Step 2: Validate workflow YAML syntax**

Run: `.venv/bin/python -c "import pathlib, yaml; ..."` (or syntax check with python if PyYAML is installed, otherwise inspect carefully).

- [ ] **Step 3: Commit Task 4**

```bash
git add .github/workflows/auto-tag.yml
git commit -m "ci: add auto-tag workflow based on PR release labels"
```
