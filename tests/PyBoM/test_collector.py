"""Tests for the Collector class."""
import asyncio
import copy
import time
from unittest.mock import AsyncMock, MagicMock, patch

import aiohttp
import pytest

from custom_components.bureau_of_meteorology_uv.PyBoM.collector import Collector
from custom_components.bureau_of_meteorology_uv.PyBoM.const import (
    URL_BASE,
    URL_DAILY,
    URL_HOURLY,
    URL_OBSERVATIONS,
    URL_WARNINGS,
)

# Darwin lat/lon used throughout
LAT = -12.463763
LON = 130.844398


def make_collector():
    """Return a fresh Collector for Darwin."""
    return Collector(LAT, LON)


# ---------------------------------------------------------------------------
# __init__ tests
# ---------------------------------------------------------------------------

class TestCollectorInit:
    def test_init_geohash_lengths(self):
        """geohash_encode defaults to precision=6, so both geohash7 and geohash6
        are 6 chars, and geohash6 == geohash7[:6]."""
        c = make_collector()
        assert len(c.geohash7) == 6
        assert len(c.geohash6) == 6
        assert c.geohash6 == c.geohash7[:6]

    def test_init_cache_empty(self):
        """All cache entries start with data=None and timestamp=0."""
        c = make_collector()
        for key in ("locations", "observations", "daily_forecasts", "hourly_forecasts", "warnings"):
            assert c._cache[key]["data"] is None
            assert c._cache[key]["timestamp"] == 0


# ---------------------------------------------------------------------------
# _fetch_with_retry tests
# ---------------------------------------------------------------------------

def _make_mock_session(status=200, payload=None, side_effects=None):
    """Build a mock aiohttp session.

    side_effects: list of (status, payload | exception) tuples, one per call.
    If side_effects is provided it overrides status/payload.
    """
    def _make_cm(status_code, data):
        mock_resp = MagicMock()
        mock_resp.status = status_code
        mock_resp.json = AsyncMock(return_value=data)
        cm = AsyncMock()
        cm.__aenter__.return_value = mock_resp
        cm.__aexit__.return_value = False
        return cm

    def _make_error_cm(exc):
        cm = AsyncMock()
        cm.__aenter__.side_effect = exc
        cm.__aexit__.return_value = False
        return cm

    if side_effects is not None:
        cms = []
        for effect in side_effects:
            if isinstance(effect, Exception):
                cms.append(_make_error_cm(effect))
            else:
                s, p = effect
                cms.append(_make_cm(s, p))
        mock_session = MagicMock()
        mock_session.get.side_effect = cms
    else:
        mock_session = MagicMock()
        mock_session.get.return_value = _make_cm(status, payload)

    return mock_session


class TestFetchWithRetry:
    async def test_fetch_success_first_attempt(self):
        """A 200 response returns the data and updates the cache."""
        c = make_collector()
        url = URL_BASE + c.geohash6
        response_data = {"data": {"name": "Darwin City"}}
        session = _make_mock_session(status=200, payload=response_data)

        result = await c._fetch_with_retry(session, url, "locations")

        assert result == response_data
        assert c._cache["locations"]["data"] == response_data
        assert c._cache["locations"]["timestamp"] > 0

    async def test_fetch_retries_on_client_error(self):
        """First request raises ClientError, second returns 200; data is returned."""
        c = make_collector()
        url = URL_BASE + c.geohash6
        response_data = {"data": {"name": "Darwin City"}}
        session = _make_mock_session(side_effects=[
            aiohttp.ClientError("fail"),
            (200, response_data),
        ])

        with patch("asyncio.sleep", new_callable=AsyncMock):
            result = await c._fetch_with_retry(session, url, "locations")

        assert result == response_data

    async def test_fetch_all_retries_fail_with_cache(self):
        """When all retries fail but cache is primed, cached data is returned."""
        c = make_collector()
        url = URL_BASE + c.geohash6
        cached_data = {"data": {"name": "Darwin City (cached)"}}
        c._cache["locations"]["data"] = cached_data
        c._cache["locations"]["timestamp"] = time.time() - 60
        session = _make_mock_session(side_effects=[
            aiohttp.ClientError("fail"),
            aiohttp.ClientError("fail"),
            aiohttp.ClientError("fail"),
        ])

        with patch("asyncio.sleep", new_callable=AsyncMock):
            result = await c._fetch_with_retry(session, url, "locations")

        assert result == cached_data

    async def test_fetch_all_retries_fail_no_cache(self):
        """When all retries fail and no cache exists, None is returned."""
        c = make_collector()
        url = URL_BASE + c.geohash6
        session = _make_mock_session(side_effects=[
            aiohttp.ClientError("fail"),
            aiohttp.ClientError("fail"),
            aiohttp.ClientError("fail"),
        ])

        with patch("asyncio.sleep", new_callable=AsyncMock):
            result = await c._fetch_with_retry(session, url, "locations")

        assert result is None

    async def test_fetch_non_200_response(self):
        """A 404 response returns None and does not update the cache."""
        c = make_collector()
        url = URL_BASE + c.geohash6
        session = _make_mock_session(status=404, payload=None)

        result = await c._fetch_with_retry(session, url, "locations")

        assert result is None
        assert c._cache["locations"]["data"] is None


# ---------------------------------------------------------------------------
# format_daily_forecast_data tests
# ---------------------------------------------------------------------------

def _make_raw_daily_data():
    """Return raw (un-formatted) daily forecast data matching the API response."""
    return {
        "data": [
            {
                "date": "2022-10-07T00:00:00Z",
                "temp_max": 34,
                "temp_min": 25,
                "extended_text": "Mostly sunny.",
                "short_text": "Shower or two",
                "icon_descriptor": "shower",
                "rain": {
                    "amount": {"min": 1, "max": 10},
                    "chance": 70,
                },
                "uv": {
                    "category": "extreme",
                    "max_index": 12,
                    "start_time": "2022-10-07T00:30:00Z",
                    "end_time": "2022-10-07T06:30:00Z",
                },
                "astronomical": {
                    "sunrise_time": "2022-10-07T20:02:00Z",
                    "sunset_time": "2022-10-08T09:10:00Z",
                },
                "now": {
                    "now_label": "Max",
                    "temp_now": 34,
                    "later_label": "Overnight Min",
                    "temp_later": 25,
                    "is_night": False,
                },
                "fire_danger": "Low-Moderate",
                "fire_danger_category": {"default_colour": "#ffcc00", "text": "Low-Moderate"},
            },
            {
                "date": "2022-10-08T00:00:00Z",
                "temp_max": 33,
                "temp_min": 24,
                "extended_text": "Partly cloudy.",
                "short_text": "Partly cloudy",
                "icon_descriptor": "partly_cloudy",
                "rain": {
                    "amount": {"min": 0, "max": None},
                    "chance": 10,
                },
                "uv": {
                    "category": None,
                    "max_index": None,
                    "start_time": None,
                    "end_time": None,
                },
                "astronomical": {
                    "sunrise_time": "2022-10-08T20:01:00Z",
                    "sunset_time": "2022-10-09T09:11:00Z",
                },
                "fire_danger": "Low-Moderate",
                "fire_danger_category": {"default_colour": "#ffcc00", "text": "Low-Moderate"},
            },
        ],
        "metadata": {"response_timestamp": "2022-10-07T00:27:52Z"},
    }


class TestFormatDailyForecastData:
    async def test_format_daily_flattens_nested_keys(self):
        """After formatting, flat keys like uv_category and rain_amount_min exist."""
        c = make_collector()
        c.daily_forecasts_data = _make_raw_daily_data()
        await c.format_daily_forecast_data()
        for day in c.daily_forecasts_data["data"]:
            assert "uv_category" in day
            assert "rain_amount_min" in day
            assert "astronomical_sunrise_time" in day

    async def test_format_daily_mdi_icon_set(self):
        """mdi_icon key is set on each entry after formatting."""
        c = make_collector()
        c.daily_forecasts_data = _make_raw_daily_data()
        await c.format_daily_forecast_data()
        for day in c.daily_forecasts_data["data"]:
            assert "mdi_icon" in day

    async def test_format_daily_rain_range_formatted(self):
        """When both min and max rain present, rain_amount_range is 'min–max' string."""
        c = make_collector()
        c.daily_forecasts_data = _make_raw_daily_data()
        await c.format_daily_forecast_data()
        day0 = c.daily_forecasts_data["data"][0]
        assert day0["rain_amount_range"] == "1\u201310"

    async def test_format_daily_rain_max_none_set_to_min(self):
        """When max is None, rain_amount_max is set to min value."""
        c = make_collector()
        c.daily_forecasts_data = _make_raw_daily_data()
        await c.format_daily_forecast_data()
        day1 = c.daily_forecasts_data["data"][1]
        assert day1["rain_amount_max"] == day1["rain_amount_min"]

    async def test_format_daily_day0_night_sunny_to_clear(self):
        """Day 0 with is_night=True and icon_descriptor='sunny' becomes 'clear'."""
        c = make_collector()
        data = _make_raw_daily_data()
        data["data"][0]["now"]["is_night"] = True
        data["data"][0]["icon_descriptor"] = "sunny"
        c.daily_forecasts_data = data
        await c.format_daily_forecast_data()
        assert c.daily_forecasts_data["data"][0]["icon_descriptor"] == "clear"

    async def test_format_daily_day0_day_clear_to_sunny(self):
        """Day 0 with is_night=False and icon_descriptor='clear' becomes 'sunny'."""
        c = make_collector()
        data = _make_raw_daily_data()
        data["data"][0]["now"]["is_night"] = False
        data["data"][0]["icon_descriptor"] = "clear"
        c.daily_forecasts_data = data
        await c.format_daily_forecast_data()
        assert c.daily_forecasts_data["data"][0]["icon_descriptor"] == "sunny"

    async def test_format_daily_empty_data_none(self):
        """No crash when daily_forecasts_data is None."""
        c = make_collector()
        c.daily_forecasts_data = None
        await c.format_daily_forecast_data()  # Should not raise

    async def test_format_daily_empty_data_no_data_key(self):
        """No crash when daily_forecasts_data has no 'data' key."""
        c = make_collector()
        c.daily_forecasts_data = {"metadata": {}}
        await c.format_daily_forecast_data()  # Should not raise


# ---------------------------------------------------------------------------
# format_hourly_forecast_data tests
# ---------------------------------------------------------------------------

def _make_raw_hourly_data():
    """Return raw (un-formatted) hourly forecast data."""
    return {
        "data": [
            {
                "time": "2022-10-07T00:00:00Z",
                "temp": 28,
                "icon_descriptor": "partly_cloudy",
                "is_night": False,
                "uv": 5,
                "wind": {"direction": "NW", "speed_kilometre": 18, "gust_speed_kilometre": 28},
                "rain": {
                    "amount": {"min": 0, "max": 1},
                    "chance": 20,
                },
                "relative_humidity": 65,
            },
            {
                "time": "2022-10-07T01:00:00Z",
                "temp": 29,
                "icon_descriptor": "mostly_sunny",
                "is_night": True,
                "uv": 0,
                "wind": {"direction": "NW", "speed_kilometre": 20, "gust_speed_kilometre": 30},
                "rain": {
                    "amount": {"min": 0, "max": None},
                    "chance": 5,
                },
                "relative_humidity": 60,
            },
        ],
        "metadata": {"response_timestamp": "2022-10-07T00:27:52Z"},
    }


class TestFormatHourlyForecastData:
    async def test_format_hourly_flattens_wind_and_rain(self):
        """Flat wind and rain keys exist after formatting."""
        c = make_collector()
        c.hourly_forecasts_data = _make_raw_hourly_data()
        await c.format_hourly_forecast_data()
        hour = c.hourly_forecasts_data["data"][0]
        assert "wind_direction" in hour
        assert "wind_speed_kilometre" in hour
        assert "rain_chance" in hour
        assert "rain_amount_min" in hour

    async def test_format_hourly_night_mostly_sunny_to_clear(self):
        """is_night=True + icon_descriptor='mostly_sunny' becomes 'clear'."""
        c = make_collector()
        c.hourly_forecasts_data = _make_raw_hourly_data()
        await c.format_hourly_forecast_data()
        # Second entry has is_night=True and icon_descriptor='mostly_sunny'
        assert c.hourly_forecasts_data["data"][1]["icon_descriptor"] == "clear"

    async def test_format_hourly_empty_data(self):
        """No crash when hourly_forecasts_data is None."""
        c = make_collector()
        c.hourly_forecasts_data = None
        await c.format_hourly_forecast_data()  # Should not raise


# ---------------------------------------------------------------------------
# async_update tests
# ---------------------------------------------------------------------------

def _build_url(geohash6, geohash7):
    return {
        "locations": URL_BASE + geohash7,
        "observations": URL_BASE + geohash6 + URL_OBSERVATIONS,
        "daily": URL_BASE + geohash6 + URL_DAILY,
        "hourly": URL_BASE + geohash6 + URL_HOURLY,
        "warnings": URL_BASE + geohash6 + URL_WARNINGS,
    }


def _sample_observations_raw():
    return {
        "data": {
            "temp": 30.5,
            "temp_feels_like": 33.0,
            "max_temp": {"time": "2022-10-07T06:00:00Z", "value": 35.2},
            "min_temp": {"time": "2022-10-07T00:00:00Z", "value": 24.1},
            "rain_since_9am": 0.2,
            "humidity": 64,
            "wind": {"direction": "NW", "speed_kilometre": 20, "speed_knot": 11},
            "gust": {"speed_kilometre": 35, "speed_knot": 19},
            "station": {"bom_id": "014015", "name": "Darwin Airport", "distance": 4.3},
        },
        "metadata": {"response_timestamp": "2022-10-07T00:30:00Z"},
    }


def _sample_daily_raw():
    return {
        "data": [
            {
                "date": "2022-10-07T00:00:00Z",
                "temp_max": 34,
                "temp_min": 25,
                "extended_text": "Mostly sunny.",
                "short_text": "Shower or two",
                "icon_descriptor": "shower",
                "rain": {"amount": {"min": 1, "max": 10}, "chance": 70},
                "uv": {
                    "category": "extreme",
                    "max_index": 12,
                    "start_time": "2022-10-07T00:30:00Z",
                    "end_time": "2022-10-07T06:30:00Z",
                },
                "astronomical": {
                    "sunrise_time": "2022-10-07T20:02:00Z",
                    "sunset_time": "2022-10-08T09:10:00Z",
                },
                "now": {
                    "now_label": "Max",
                    "temp_now": 34,
                    "later_label": "Min",
                    "temp_later": 25,
                    "is_night": False,
                },
                "fire_danger": "Low-Moderate",
                "fire_danger_category": {"default_colour": "#ffcc00", "text": "Low-Moderate"},
            }
        ],
        "metadata": {"response_timestamp": "2022-10-07T00:27:52Z"},
    }


def _sample_hourly_raw():
    return {
        "data": [
            {
                "time": "2022-10-07T00:00:00Z",
                "temp": 28,
                "icon_descriptor": "partly_cloudy",
                "is_night": False,
                "uv": 5,
                "wind": {"direction": "NW", "speed_kilometre": 18, "gust_speed_kilometre": 28},
                "rain": {"amount": {"min": 0, "max": 1}, "chance": 20},
                "relative_humidity": 65,
            }
        ],
        "metadata": {"response_timestamp": "2022-10-07T00:27:52Z"},
    }


def _sample_warnings_raw():
    return {"data": [], "metadata": {"response_timestamp": "2022-10-07T00:19:26Z"}}


def _sample_locations_raw():
    return {
        "data": {"name": "Darwin City", "timezone": "Australia/Darwin", "geohash": "qvv117n"},
        "metadata": {"response_timestamp": "2022-10-07T00:27:52Z"},
    }


def _patch_async_update(c, responses_by_url):
    """Patch collector._fetch_with_retry to return preset data by URL substring."""
    async def fake_fetch(session, url, cache_key):
        for key, data in responses_by_url.items():
            if key in url:
                return data
        return None

    return patch.object(c, "_fetch_with_retry", side_effect=fake_fetch)


def _patch_client_session():
    """Patch aiohttp.ClientSession so no real socket is opened."""
    mock_session = AsyncMock()
    mock_ctx = MagicMock()
    mock_ctx.__aenter__ = AsyncMock(return_value=mock_session)
    mock_ctx.__aexit__ = AsyncMock(return_value=False)
    return patch(
        "custom_components.bureau_of_meteorology_uv.PyBoM.collector.aiohttp.ClientSession",
        return_value=mock_ctx,
    )


class TestAsyncUpdate:
    async def test_async_update_fetches_all_endpoints(self):
        """All 5 data attributes are populated after async_update."""
        c = make_collector()
        responses = {
            c.geohash6 + URL_OBSERVATIONS: _sample_observations_raw(),
            URL_DAILY: _sample_daily_raw(),
            URL_HOURLY: _sample_hourly_raw(),
            URL_WARNINGS: _sample_warnings_raw(),
            c.geohash6: _sample_locations_raw(),
        }

        with _patch_client_session(), _patch_async_update(c, responses):
            await c.async_update()

        assert c.observations_data is not None
        assert c.daily_forecasts_data is not None
        assert c.hourly_forecasts_data is not None
        assert c.warnings_data is not None

    async def test_async_update_wind_null_sets_unavailable_strings(self):
        """Observations with wind=null result in 'unavailable' string fields."""
        c = make_collector()
        c.locations_data = _sample_locations_raw()

        obs = _sample_observations_raw()
        obs["data"]["wind"] = None

        responses = {
            c.geohash6 + URL_OBSERVATIONS: obs,
            URL_DAILY: _sample_daily_raw(),
            URL_HOURLY: _sample_hourly_raw(),
            URL_WARNINGS: _sample_warnings_raw(),
        }

        with _patch_client_session(), _patch_async_update(c, responses):
            await c.async_update()

        data = c.observations_data["data"]
        assert data["wind_direction"] == "unavailable"
        assert data["wind_speed_kilometre"] == "unavailable"
        assert data["wind_speed_knot"] == "unavailable"

    async def test_async_update_gust_null_sets_unavailable_strings(self):
        """Observations with gust=null result in 'unavailable' string fields."""
        c = make_collector()
        c.locations_data = _sample_locations_raw()

        obs = _sample_observations_raw()
        obs["data"]["gust"] = None

        responses = {
            c.geohash6 + URL_OBSERVATIONS: obs,
            URL_DAILY: _sample_daily_raw(),
            URL_HOURLY: _sample_hourly_raw(),
            URL_WARNINGS: _sample_warnings_raw(),
        }

        with _patch_client_session(), _patch_async_update(c, responses):
            await c.async_update()

        data = c.observations_data["data"]
        assert data["gust_speed_kilometre"] == "unavailable"
        assert data["gust_speed_knot"] == "unavailable"


# ---------------------------------------------------------------------------
# get_locations_data test
# ---------------------------------------------------------------------------

class TestGetLocationsData:
    async def test_get_locations_data_success(self):
        """After calling get_locations_data(), collector.locations_data is set."""
        c = make_collector()
        response_data = _sample_locations_raw()
        responses = {c.geohash6: response_data}

        with _patch_client_session(), _patch_async_update(c, responses):
            # Simulate what _fetch_with_retry would do in get_locations_data
            with patch.object(c, "_fetch_with_retry", new=AsyncMock(return_value=response_data)):
                await c.get_locations_data()

        assert c.locations_data is not None
        assert c.locations_data["data"]["name"] == "Darwin City"
