import math
from pathlib import Path

import pytest

from src.model import (
    OTHER_ZIP_LABEL,
    ZIP_NAMES,
    PriceRange,
    format_price_short,
    load_price_intervals,
    matching_preset_index,
    price_range,
    round_to_nearest,
    zip_label,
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
    common = dict(zip_code=p.zip_code, beds=p.beds, baths=p.baths, lot_unknown=False)
    assert matching_preset_index(presets, size_sqft=p.size, lot_sqft=p.lot_size, **common) == 1
    assert (
        matching_preset_index(presets, size_sqft=p.size + 50, lot_sqft=p.lot_size, **common)
        is None
    )
    unknown = {**common, "lot_unknown": True}
    assert matching_preset_index(presets, size_sqft=p.size, lot_sqft=p.lot_size, **unknown) is None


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
    low = price_range(100_000, iv, None).low
    high = price_range(9_000_000, iv, None).high
    assert low == pytest.approx(100_000 * iv["bands"][0]["p10_ratio"])
    assert high == pytest.approx(9_000_000 * iv["bands"][-1]["p90_ratio"])


def test_price_range_falls_back_to_mae(tmp_path):
    iv = load_price_intervals(tmp_path / "missing.json")
    assert iv is None
    assert price_range(500_000, iv, 154_874) == PriceRange(345_126, 654_874, True)


def test_format_price_short_boundaries():
    assert format_price_short(684_600) == "$685k"
    assert format_price_short(999_600) == "$1.00M"
    assert format_price_short(1_356_000) == "$1.36M"
    assert round_to_nearest(1_224_999) == 1_220_000
