from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd

MODEL_PATH = Path("models/real_estate_model.joblib")
INTERVALS_PATH = Path("models/price_intervals.json")
HERO_IMAGE_STEM = "hero_seattle_home"
HERO_IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")
OTHER_ZIP_LABEL = "Other / unlisted zip code"
SQM_PER_SQFT = 0.09290304

# Neighbourhood names for the modelled zip codes. The three preset names
# (South Seattle, Ballard / Phinney, Madison Park) come from the demo presets.
ZIP_NAMES: dict[str, str] = {
    "98101": "Downtown",
    "98102": "Eastlake / Capitol Hill",
    "98103": "Ballard / Phinney",
    "98105": "University District",
    "98106": "Delridge",
    "98107": "Ballard",
    "98108": "Georgetown / Beacon Hill",
    "98109": "Queen Anne / South Lake Union",
    "98112": "Madison Park",
    "98115": "Wedgwood / Ravenna",
    "98116": "West Seattle / Alki",
    "98117": "Crown Hill / Loyal Heights",
    "98118": "South Seattle",
    "98119": "Queen Anne",
    "98121": "Belltown",
    "98122": "Central District",
    "98125": "Lake City / Northgate",
    "98126": "West Seattle / High Point",
    "98133": "Bitter Lake / Haller Lake",
    "98136": "Fauntleroy / Gatewood",
    "98144": "Mount Baker / Beacon Hill",
    "98146": "White Center",
    "98168": "Boulevard Park / Tukwila",
    "98177": "Broadview / Richmond Beach",
    "98178": "Rainier Beach / Skyway",
    "98199": "Magnolia",
}


def zip_label(zip_code: str) -> str:
    """Selectbox label such as "98112 · Madison Park"; the value stays the plain zip."""
    name = ZIP_NAMES.get(str(zip_code))
    return f"{zip_code} · {name}" if name else str(zip_code)


def sqft_to_sqm(sqft: float) -> float:
    """Convert square feet to square meters."""
    return sqft * SQM_PER_SQFT


def sqm_to_sqft(sqm: float) -> float:
    """Convert square meters to square feet."""
    return sqm / SQM_PER_SQFT


@dataclass(frozen=True)
class PresetHome:
    label: str
    zip_code: str
    beds: int
    baths: float
    size: int
    lot_size: int | None

    @property
    def description(self) -> str:
        """Visible caption, e.g. "Madison Park · 4 bd, 3.5 ba, 3,650 sq ft"."""
        name = ZIP_NAMES.get(self.zip_code, self.zip_code)
        return f"{name} · {self.beds} bd, {self.baths:g} ba, {self.size:,} sq ft"


@dataclass(frozen=True)
class ModelSummary:
    model_name: str
    r2: float | None
    mae: float | None
    rmse: float | None


@dataclass(frozen=True)
class PriceRange:
    low: float
    high: float
    approximate: bool


def load_raw_artifact(path: Path = MODEL_PATH) -> dict[str, Any]:
    """Load the serialized model bundle produced by notebooks/RealEstate.html."""
    return joblib.load(path)


def load_price_intervals(path: Path = INTERVALS_PATH) -> dict[str, Any] | None:
    """Load the residual bands written by notebook section 5.6, or None if missing."""
    if not path.is_file():
        return None
    return json.loads(path.read_text())


def price_range(
    pred: float, intervals: dict[str, Any] | None, mae: float | None
) -> PriceRange:
    """10th-90th percentile range for a prediction, from its predicted-price band.

    Predictions outside the band edges use the nearest band. Without the
    intervals file, fall back to +/- MAE, flagged as approximate.
    """
    if intervals and intervals.get("bands"):
        bands = intervals["bands"]
        band = next((b for b in bands if pred <= b["max_pred"]), bands[-1])
        return PriceRange(pred * band["p10_ratio"], pred * band["p90_ratio"], False)
    if mae is not None:
        return PriceRange(max(pred - mae, 0.0), pred + mae, True)
    return PriceRange(pred, pred, True)


def format_price_short(value: float) -> str:
    """$685k below $1M, $1.36M from $1M up (rounded to $1k first)."""
    thousands = round(value / 1000)
    if thousands < 1000:
        return f"${thousands}k"
    return f"${thousands / 1000:.2f}M"


def round_to_nearest(value: float, step: int = 10_000) -> int:
    return int(round(value / step) * step)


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
            zip_code=pick_zip("98118"),
            beds=2,
            baths=1.5,
            size=1180,
            lot_size=4200,
        ),
        PresetHome(
            label="Family home",
            zip_code=pick_zip("98103"),
            beds=3,
            baths=2.5,
            size=2150,
            lot_size=5400,
        ),
        PresetHome(
            label="Luxury view home",
            zip_code=pick_zip("98112"),
            beds=4,
            baths=3.5,
            size=3650,
            lot_size=8200,
        ),
    ]


def matching_preset_index(
    presets: list[PresetHome],
    *,
    zip_code: str,
    beds: int,
    baths: float,
    size_sqft: int,
    lot_sqft: int,
    lot_unknown: bool,
) -> int | None:
    """Index of the preset whose values all match the current inputs, if any."""
    for idx, p in enumerate(presets):
        lot_matches = lot_unknown if p.lot_size is None else (
            not lot_unknown and lot_sqft == p.lot_size
        )
        if (
            p.zip_code == str(zip_code)
            and p.beds == int(beds)
            and p.baths == float(baths)
            and p.size == int(size_sqft)
            and lot_matches
        ):
            return idx
    return None
