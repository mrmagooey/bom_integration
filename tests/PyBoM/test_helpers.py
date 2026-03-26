"""Tests for PyBoM helper functions."""
import pytest

from custom_components.bureau_of_meteorology_uv.PyBoM.helpers import flatten_dict, geohash_encode

BASE32_ALPHABET = set("0123456789bcdefghjkmnpqrstuvwxyz")


# ---------------------------------------------------------------------------
# flatten_dict tests
# ---------------------------------------------------------------------------

class TestFlattenDict:
    def test_flatten_dict_single_key(self):
        """Flattening a single nested dict key produces prefixed child keys."""
        d = {"wind": {"speed_km": 10, "direction": "N"}}
        result = flatten_dict(["wind"], d)
        assert result == {"wind_speed_km": 10, "wind_direction": "N"}

    def test_flatten_dict_null_value(self):
        """A key whose value is None is left as-is (not flattened)."""
        d = {"wind": None, "temp": 25}
        result = flatten_dict(["wind"], d)
        # Key should still be present with None value, not flattened
        assert "wind" in result
        assert result["wind"] is None
        assert result["temp"] == 25

    def test_flatten_dict_multiple_keys(self):
        """Multiple keys can be flattened in one call."""
        d = {
            "wind": {"speed": 15, "direction": "S"},
            "rain": {"min": 0, "max": 5},
        }
        result = flatten_dict(["wind", "rain"], d)
        assert "wind_speed" in result
        assert "wind_direction" in result
        assert "rain_min" in result
        assert "rain_max" in result
        assert "wind" not in result
        assert "rain" not in result

    def test_flatten_dict_prefixes_correctly(self):
        """Resulting keys are in parent_child format."""
        d = {"uv": {"category": "extreme", "max_index": 12}}
        result = flatten_dict(["uv"], d)
        assert "uv_category" in result
        assert result["uv_category"] == "extreme"
        assert "uv_max_index" in result
        assert result["uv_max_index"] == 12

    def test_flatten_dict_returns_same_dict(self):
        """The function returns the same dict object (in-place modification)."""
        d = {"a": {"x": 1}}
        original_id = id(d)
        result = flatten_dict(["a"], d)
        assert id(result) == original_id


# ---------------------------------------------------------------------------
# geohash_encode tests
# ---------------------------------------------------------------------------

class TestGeohashEncode:
    def test_geohash_encode_darwin(self):
        """Darwin coords produce a geohash starting with 'qvv117'."""
        result = geohash_encode(-12.463763, 130.844398)
        assert result[:6] == "qvv117"

    def test_geohash_encode_sydney(self):
        """Sydney coords produce a geohash starting with 'r3gx2'."""
        result = geohash_encode(-33.8688, 151.2093)
        assert result[:5] == "r3gx2"

    def test_geohash_encode_precision_6(self):
        """Default precision produces exactly 6 characters."""
        result = geohash_encode(-12.463763, 130.844398)
        assert len(result) == 6

    def test_geohash_encode_precision_7(self):
        """Precision=7 produces exactly 7 characters."""
        result = geohash_encode(-12.463763, 130.844398, precision=7)
        assert len(result) == 7

    def test_geohash_encode_only_base32_chars(self):
        """All characters in the result are from the base32 alphabet."""
        result = geohash_encode(-12.463763, 130.844398, precision=6)
        for char in result:
            assert char in BASE32_ALPHABET
