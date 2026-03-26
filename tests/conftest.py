"""Shared fixtures and sample data for bureau_of_meteorology tests."""
import pytest
from unittest.mock import MagicMock

from custom_components.bureau_of_meteorology_uv.const import COLLECTOR, COORDINATOR


SAMPLE_LOCATIONS_DATA = {
    "data": {
        "name": "Darwin City",
        "timezone": "Australia/Darwin",
        "geohash": "qvv117n",
    },
    "metadata": {
        "response_timestamp": "2022-10-07T00:27:52Z",
    },
}

SAMPLE_OBSERVATIONS_DATA = {
    "data": {
        "temp": 30.5,
        "temp_feels_like": 33.0,
        "max_temp": {"time": "2022-10-07T06:00:00Z", "value": 35.2},
        "min_temp": {"time": "2022-10-07T00:00:00Z", "value": 24.1},
        "rain_since_9am": 0.2,
        "humidity": 64,
        "wind_direction": "NW",
        "wind_speed_kilometre": 20,
        "wind_speed_knot": 11,
        "gust_speed_kilometre": 35,
        "gust_speed_knot": 19,
        "station": {
            "bom_id": "014015",
            "name": "Darwin Airport",
            "distance": 4.3,
        },
    },
    "metadata": {
        "response_timestamp": "2022-10-07T00:30:00Z",
        "issue_time": "2022-10-07T00:25:00Z",
    },
}

SAMPLE_DAILY_FORECASTS_DATA = {
    "data": [
        {
            "date": "2022-10-07T00:00:00Z",
            "temp_max": 34,
            "temp_min": 25,
            "extended_text": "Mostly sunny. High chance of showers, most likely in the afternoon and evening.",
            "short_text": "Shower or two",
            "icon_descriptor": "shower",
            "mdi_icon": "mdi:weather-rainy",
            "uv_category": "extreme",
            "uv_max_index": 12,
            "uv_start_time": "2022-10-07T00:30:00Z",
            "uv_end_time": "2022-10-07T06:30:00Z",
            "rain_amount_min": 1,
            "rain_amount_max": 10,
            "rain_amount_range": "1\u201310",
            "rain_chance": 70,
            "fire_danger": "Low-Moderate",
            "fire_danger_category": {
                "default_colour": "#ffcc00",
                "text": "Low-Moderate",
            },
            "now_now_label": "Max",
            "now_temp_now": 34,
            "now_later_label": "Overnight Min",
            "now_temp_later": 25,
            "astronomical_sunrise_time": "2022-10-07T20:02:00Z",
            "astronomical_sunset_time": "2022-10-08T09:10:00Z",
        },
        {
            "date": "2022-10-08T00:00:00Z",
            "temp_max": 33,
            "temp_min": 24,
            "extended_text": "Partly cloudy.",
            "short_text": "Partly cloudy",
            "icon_descriptor": "partly_cloudy",
            "mdi_icon": "mdi:weather-partly-cloudy",
            "uv_category": None,
            "uv_max_index": None,
            "uv_start_time": None,
            "uv_end_time": None,
            "rain_amount_min": 0,
            "rain_amount_max": 0,
            "rain_amount_range": "0",
            "rain_chance": 10,
            "fire_danger": "Low-Moderate",
            "fire_danger_category": {
                "default_colour": "#ffcc00",
                "text": "Low-Moderate",
            },
            "now_now_label": None,
            "now_temp_now": None,
            "now_later_label": None,
            "now_temp_later": None,
            "astronomical_sunrise_time": "2022-10-08T20:01:00Z",
            "astronomical_sunset_time": "2022-10-09T09:11:00Z",
        },
    ],
    "metadata": {
        "response_timestamp": "2022-10-07T00:27:52Z",
        "issue_time": "2022-10-07T00:20:00Z",
    },
}

SAMPLE_HOURLY_FORECASTS_DATA = {
    "data": [
        {
            "time": "2022-10-07T00:00:00Z",
            "temp": 28,
            "icon_descriptor": "partly_cloudy",
            "mdi_icon": "mdi:weather-partly-cloudy",
            "is_night": False,
            "uv": 5,
            "wind_direction": "NW",
            "wind_speed_kilometre": 18,
            "wind_gust_speed_kilometre": 28,
            "rain_chance": 20,
            "rain_amount_min": 0,
            "rain_amount_max": 1,
            "rain_amount_range": "0 to 1",
            "relative_humidity": 65,
        },
        {
            "time": "2022-10-07T01:00:00Z",
            "temp": 29,
            "icon_descriptor": "sunny",
            "mdi_icon": "mdi:weather-sunny",
            "is_night": False,
            "uv": 8,
            "wind_direction": "NW",
            "wind_speed_kilometre": 20,
            "wind_gust_speed_kilometre": 30,
            "rain_chance": 15,
            "rain_amount_min": 0,
            "rain_amount_max": 0,
            "rain_amount_range": "0",
            "relative_humidity": 60,
        },
        {
            "time": "2022-10-07T02:00:00Z",
            "temp": 31,
            "icon_descriptor": "sunny",
            "mdi_icon": "mdi:weather-sunny",
            "is_night": False,
            "uv": 10,
            "wind_direction": "N",
            "wind_speed_kilometre": 22,
            "wind_gust_speed_kilometre": 33,
            "rain_chance": 10,
            "rain_amount_min": 0,
            "rain_amount_max": 0,
            "rain_amount_range": "0",
            "relative_humidity": 55,
        },
    ],
    "metadata": {
        "response_timestamp": "2022-10-07T00:27:52Z",
        "issue_time": "2022-10-07T00:20:00Z",
    },
}

SAMPLE_WARNINGS_DATA = {
    "data": [],
    "metadata": {
        "response_timestamp": "2022-10-07T00:19:26Z",
    },
}


@pytest.fixture
def mock_collector():
    """Return a mock Collector with all data attributes populated."""
    collector = MagicMock()
    collector.locations_data = SAMPLE_LOCATIONS_DATA
    collector.observations_data = SAMPLE_OBSERVATIONS_DATA
    collector.daily_forecasts_data = SAMPLE_DAILY_FORECASTS_DATA
    collector.hourly_forecasts_data = SAMPLE_HOURLY_FORECASTS_DATA
    collector.warnings_data = SAMPLE_WARNINGS_DATA
    return collector


@pytest.fixture
def mock_coordinator():
    """Return a mock coordinator."""
    coordinator = MagicMock()
    coordinator.data = {}
    coordinator.last_update_success = True
    return coordinator


@pytest.fixture
def hass_data(mock_collector, mock_coordinator):
    """Return hass_data dict using real COLLECTOR and COORDINATOR constants."""
    return {
        COLLECTOR: mock_collector,
        COORDINATOR: mock_coordinator,
    }
