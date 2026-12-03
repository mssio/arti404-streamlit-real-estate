import math
from pathlib import Path

import pytest

from src.model import (
    OTHER_ZIP_LABEL,
    build_feature_row,
    find_hero_image,
    get_demo_presets,
    get_model_summary,
    load_raw_artifact,
    predict_price,
    sqft_to_sqm,
    sqm_to_sqft,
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


@pytest.mark.parametrize(
    "size,lot_size", [(0, 4000), (-100, 4000), (1500, 0), (1500, -50)]
)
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


def test_find_hero_image_finds_existing_asset_and_handles_missing_dir(tmp_path: Path):
    assert find_hero_image() is not None
    assert find_hero_image(tmp_path) is None


def test_area_unit_conversions_round_trip():
    assert math.isclose(sqft_to_sqm(1000.0), 92.90304, rel_tol=1e-5)
    assert math.isclose(sqm_to_sqft(sqft_to_sqm(2150.0)), 2150.0, rel_tol=1e-9)
