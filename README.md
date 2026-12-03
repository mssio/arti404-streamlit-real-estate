# Seattle Home Price Predictor

An interactive [Streamlit](https://streamlit.io/) web application that estimates residential home sale prices in Seattle using a trained **XGBoost** regression model, alongside the full exploratory data analysis and modeling notebook.

## Features

- **Interactive Price Predictor** (`app_pages/predictor.py`):
  - Live **price range** (10th to 90th percentile of the model's test-set errors for similar homes), with the point estimate rounded to the nearest $10k and price per unit (`sq ft` or `m²`).
  - **Quick demo presets** (*Starter bungalow*, *Family home*, *Luxury view home*) with visible details; the loaded preset is highlighted.
  - **Metric (m²) toggle**: sizes are stored once in square feet, so switching units back and forth never changes a value.
  - **26 individually modeled Seattle zip codes**, labelled with neighbourhood names (e.g. `98112 · Madison Park`), plus automatic mapping of unlisted zip codes to the `Rare` bucket.
  - **Missing lot size support** that shows and uses the training median lot size and sets the `lot_size_missing` indicator to match the training pipeline.
  - Compact hero so the form and result fit on one screen, and a **sticky price bar** on phones.
  - Inputs and result run in a fragment with cached predictions, so an edit only reruns that section.
- **Analysis Notebook Viewer** (`app_pages/notebook.py`):
  - Renders the exported Jupyter notebook (`notebooks/RealEstate.html`) directly inside the app.
  - Automatically adapts to Streamlit's **Light / Dark** theme.
  - Includes a one-click `.ipynb` download.
- **Dual Light/Dark Theme**:
  - Custom shadcn-inspired dual theme configured in `.streamlit/config.toml` using Streamlit's built-in appearance switcher.

## Model Summary

The serialized model bundle (`models/real_estate_model.joblib`) was produced from `notebooks/RealEstate.ipynb` using log-transformed area features and target:

| Metric | Value |
| --- | --- |
| Winning model | **XGBoost** |
| Test $R^2$ | `0.678` |
| Test MAE | `$154,874` |
| Test RMSE | `$325,713` |
| Modeled zip codes | `26` (+ `Rare` bucket) |
| Price range | 10th–90th percentile of actual ÷ predicted price, in 3 predicted-price bands (404 test homes) |

The price range comes from notebook section 5.6, which writes `models/price_intervals.json`. If that file is missing, the app falls back to ± test MAE and labels the range as approximate. The dataset has no sale dates, so the training period isn't shown.

## Getting Started

### Prerequisites

- Python `>= 3.14`
- [`uv`](https://docs.astral.sh/uv/) package manager

### Installation

```bash
git clone https://github.com/mssio/arti404-streamlit-real-estate.git
cd arti404-streamlit-real-estate
uv sync
```

### Run the App

```bash
uv run streamlit run app.py
```

### Run Tests

```bash
uv run pytest -v
```

## Project Structure

```text
.
├── .streamlit/
│   └── config.toml           # Dual light/dark theme configuration
├── app.py                    # Streamlit multipage entrypoint
├── app_pages/
│   ├── predictor.py          # Interactive home price predictor page
│   └── notebook.py           # Embedded analysis notebook page
├── assets/
│   └── hero_seattle_home.png # Hero banner image
├── models/
│   ├── real_estate_model.joblib
│   └── price_intervals.json  # Residual bands for the price range (notebook 5.6)
├── notebooks/
│   ├── RealEstate.ipynb      # Source Jupyter notebook (EDA & modeling)
│   └── RealEstate.html       # Exported HTML notebook for in-app viewing
├── src/
│   ├── model.py              # Artifact loading, feature pipeline, inference, presets, price range
│   ├── units.py              # sq ft / m² inputs backed by one stored sq ft value
│   └── notebook.py           # Dark/light theme injection for exported notebook HTML
├── tests/
│   ├── test_app.py           # Streamlit AppTest integration tests
│   ├── test_model.py         # Unit tests for preprocessing, prediction and price range
│   ├── test_units.py         # Unit toggle round-trip tests
│   └── test_notebook.py      # Unit tests for notebook theming
├── pyproject.toml
└── uv.lock
```
