from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

MODEL_PATH = Path("models/real_estate_model.joblib")
HERO_IMAGE_STEM = "hero_seattle_home"
HERO_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")
OTHER_ZIP_LABEL = "Other / unlisted zip code"
SQM_PER_SQFT = 0.09290304


def sqft_to_sqm(sqft: float) -> float:
    """Convert square feet to square meters."""
    return sqft * SQM_PER_SQFT


def sqm_to_sqft(sqm: float) -> float:
    """Convert square meters to square feet."""
    return sqm / SQM_PER_SQFT


@dataclass(frozen=True)
class PresetHome:
    label: str
    description: str
    zip_code: str
    beds: int
    baths: float
    size: int
    lot_size: int | None


@dataclass(frozen=True)
class ModelSummary:
    model_name: str
    r2: float | None
    mae: float | None
    rmse: float | None


def load_raw_artifact(path: Path = MODEL_PATH) -> dict[str, Any]:
    """Load the serialized model bundle produced by notebooks/RealEstate.html."""
    return joblib.load(path)


def find_hero_image(assets_dir: Path = Path("assets")) -> Path | None:
    """Return the hero banner image path if one exists in assets_dir."""
    for ext in HERO_IMAGE_EXTENSIONS:
        candidate = assets_dir / f"{HERO_IMAGE_STEM}{ext}"
        if candidate.is_file():
            return candidate
    return None


def build_feature_row(
    artifact: dict[str, Any],
    *,
    beds: int,
    baths: float,
    size: float,
    lot_size: float | None,
    zip_code: str,
) -> pd.DataFrame:
    """Build a single-row feature DataFrame matching the notebook's exact pipeline."""
    if size <= 0:
        raise ValueError("Living area (size) must be greater than 0.")
    if lot_size is not None and lot_size <= 0:
        raise ValueError("Lot size must be greater than 0 when provided.")

    columns: list[str] = list(artifact["columns"])
    row: dict[str, float | int] = {col: 0 for col in columns}

    lot_size_missing = 1 if lot_size is None else 0
    effective_lot = float(artifact["median_lot"]) if lot_size is None else float(lot_size)

    row["beds"] = int(beds)
    row["baths"] = float(baths)
    row["size"] = float(size)
    row["lot_size"] = effective_lot
    row["lot_size_missing"] = lot_size_missing

    for col in artifact.get("log_features", []):
        if col in row:
            row[col] = float(np.log(row[col]))

    common_zips = {str(z) for z in artifact.get("common_zips", [])}
    normalized_zip = str(zip_code).strip()
    zip_bucket = normalized_zip if normalized_zip in common_zips else "Rare"
    zip_col = f"zip_code_{zip_bucket}"
    if zip_col in row:
        row[zip_col] = 1

    return pd.DataFrame([row], columns=columns)


def predict_price(
    artifact: dict[str, Any],
    *,
    beds: int,
    baths: float,
    size: float,
    lot_size: float | None,
    zip_code: str,
) -> float:
    """Predict residential sale price in USD."""
    features = build_feature_row(
        artifact,
        beds=beds,
        baths=baths,
        size=size,
        lot_size=lot_size,
        zip_code=zip_code,
    )
    scaler = artifact.get("scaler")
    model_input = scaler.transform(features) if scaler is not None else features

    raw_pred = float(artifact["model"].predict(model_input)[0])
    if artifact.get("log_target", False):
        return float(np.exp(raw_pred))
    return raw_pred


def get_model_summary(artifact: dict[str, Any]) -> ModelSummary:
    """Extract the winning model's name and evaluation metrics from artifact['results']."""
    results = artifact.get("results")
    if isinstance(results, pd.DataFrame) and not results.empty:
        best = results.iloc[0]
        return ModelSummary(
            model_name=str(best.get("Model", type(artifact["model"]).__name__)),
            r2=_to_float(best.get("R²")),
            mae=_to_float(best.get("MAE ($)")),
            rmse=_to_float(best.get("RMSE ($)")),
        )
    return ModelSummary(
        model_name=type(artifact["model"]).__name__,
        r2=None,
        mae=None,
        rmse=None,
    )


def _to_float(value: Any) -> float | None:
    if value is None or pd.isna(value):
        return None
    return float(value)


def get_demo_presets(common_zips: list[str]) -> list[PresetHome]:
    """Return 3 representative Seattle homes for one-click live demonstration."""
    available = {str(z) for z in common_zips}
    fallback = str(common_zips[0]) if common_zips else OTHER_ZIP_LABEL

    def pick_zip(preferred: str) -> str:
        return preferred if preferred in available else fallback

    return [
        PresetHome(
            label="Starter bungalow",
            description="South Seattle · 2 bd, 1.5 ba, 1,180 sq ft",
            zip_code=pick_zip("98118"),
            beds=2,
            baths=1.5,
            size=1180,
            lot_size=4200,
        ),
        PresetHome(
            label="Family home",
            description="Ballard / Phinney · 3 bd, 2.5 ba, 2,150 sq ft",
            zip_code=pick_zip("98103"),
            beds=3,
            baths=2.5,
            size=2150,
            lot_size=5400,
        ),
        PresetHome(
            label="Luxury view home",
            description="Madison Park · 4 bd, 3.5 ba, 3,650 sq ft",
            zip_code=pick_zip("98112"),
            beds=4,
            baths=3.5,
            size=3650,
            lot_size=8200,
        ),
    ]
