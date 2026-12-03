# Seattle Home Price Predictor

An interactive [Streamlit](https://streamlit.io/) web application that estimates residential home sale prices in Seattle using a trained **XGBoost** regression model, alongside the full exploratory data analysis and modeling notebook.

## Features

- **Interactive Price Predictor** (`app_pages/predictor.py`):
  - Real-time estimated market value and price per unit (`sq ft` or `m²`).
  - **Quick demo presets** (*Starter bungalow*, *Family home*, *Luxury view home*) for one-click exploration.
  - **Unit toggle** between square feet (`sq ft`) and square meters (`m²`) with automatic input conversion.
  - **26 individually modeled Seattle zip codes** plus automatic mapping of unlisted zip codes to the `Rare` bucket.
  - **Missing lot size support** that imputes the training median lot size and sets the `lot_size_missing` indicator to match the training pipeline.
- **Analysis Notebook Viewer** (`app_pages/notebook.py`):
  - Renders the exported Jupyter notebook (`notebooks/RealEstate.html`) directly inside the app.
  - Automatically adapts to Streamlit's **Light / Dark** theme.
  - Includes one-click downloads for both `.ipynb` and `.html` formats.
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
│   └── real_estate_model.joblib
├── notebooks/
│   ├── RealEstate.ipynb      # Source Jupyter notebook (EDA & modeling)
│   └── RealEstate.html       # Exported HTML notebook for in-app viewing
├── src/
│   ├── model.py              # Artifact loading, feature pipeline, inference, presets
│   └── notebook.py           # Dark/light theme injection for exported notebook HTML
├── tests/
│   ├── test_app.py           # Streamlit AppTest integration tests
│   ├── test_model.py         # Unit tests for preprocessing and prediction
│   └── test_notebook.py      # Unit tests for notebook theming
├── pyproject.toml
└── uv.lock
```
