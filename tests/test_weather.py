"""Tests for WeatherBase, WeatherDaily, WeatherHourly entities."""
import copy
import pytest
from unittest.mock import MagicMock, patch

from homeassistant.components.weather import WeatherEntityFeature
from homeassistant.const import UnitOfSpeed, UnitOfTemperature

from custom_components.bureau_of_meteorology_uv.weather import (
    WeatherBase,
    WeatherDaily,
    WeatherHourly,
)
from custom_components.bureau_of_meteorology_uv.const import (
    ATTRIBUTION,
    COLLECTOR,
    COORDINATOR,
    MAP_CONDITION,
)

from tests.conftest import (
    SAMPLE_LOCATIONS_DATA,
    SAMPLE_OBSERVATIONS_DATA,
    SAMPLE_DAILY_FORECASTS_DATA,
    SAMPLE_HOURLY_FORECASTS_DATA,
    SAMPLE_WARNINGS_DATA,
)


# ---------------------------------------------------------------------------
# Helper factories
# ---------------------------------------------------------------------------

def _make_mock_collector():
    collector = MagicMock()
    collector.locations_data = copy.deepcopy(SAMPLE_LOCATIONS_DATA)
    collector.observations_data = copy.deepcopy(SAMPLE_OBSERVATIONS_DATA)
    collector.daily_forecasts_data = copy.deepcopy(SAMPLE_DAILY_FORECASTS_DATA)
    collector.hourly_forecasts_data = copy.deepcopy(SAMPLE_HOURLY_FORECASTS_DATA)
    collector.warnings_data = copy.deepcopy(SAMPLE_WARNINGS_DATA)
    return collector


def _make_mock_coordinator():
    coordinator = MagicMock()
    coordinator.data = {}
    coordinator.last_update_success = True
    return coordinator


def make_weather_daily(collector, coordinator):
    """Create a WeatherDaily entity."""
    hass_data = {COLLECTOR: collector, COORDINATOR: coordinator}
    return WeatherDaily(hass_data, "Test Location")


def make_weather_hourly(collector, coordinator):
    """Create a WeatherHourly entity."""
    hass_data = {COLLECTOR: collector, COORDINATOR: coordinator}
    return WeatherHourly(hass_data, "Test Location")


# ---------------------------------------------------------------------------
# Basic property tests
# ---------------------------------------------------------------------------

class TestWeatherBaseProperties:
    def test_native_temperature(self):
        """Returns temp from observations_data."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        assert entity.native_temperature == 30.5

    def test_humidity(self):
        """Returns humidity from observations_data."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        assert entity.humidity == 64

    def test_native_wind_speed(self):
        """Returns wind_speed_kilometre from observations_data."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        assert entity.native_wind_speed == 20

    def test_wind_bearing(self):
        """Returns wind_direction from observations_data."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        assert entity.wind_bearing == "NW"

    def test_condition_mapped(self):
        """icon_descriptor 'storm' maps to 'lightning-rainy'."""
        collector = _make_mock_collector()
        collector.daily_forecasts_data["data"][0]["icon_descriptor"] = "storm"
        entity = make_weather_daily(collector, _make_mock_coordinator())
        assert entity.condition == MAP_CONDITION["storm"]
        assert entity.condition == "lightning-rainy"

    def test_icon(self):
        """Returns mdi_icon from daily_forecasts_data[0]."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        assert entity.icon == collector.daily_forecasts_data["data"][0]["mdi_icon"]

    def test_attribution(self):
        """Returns the ATTRIBUTION constant."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        assert entity.attribution == ATTRIBUTION

    def test_native_temperature_unit(self):
        """Returns UnitOfTemperature.CELSIUS."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        assert entity.native_temperature_unit == UnitOfTemperature.CELSIUS

    def test_native_wind_speed_unit(self):
        """Returns UnitOfSpeed.KILOMETERS_PER_HOUR."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        assert entity.native_wind_speed_unit == UnitOfSpeed.KILOMETERS_PER_HOUR


# ---------------------------------------------------------------------------
# Forecast methods
# ---------------------------------------------------------------------------

class TestWeatherForecastMethods:
    async def test_async_forecast_daily_returns_list(self):
        """async_forecast_daily returns a list with correct length."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        forecasts = await entity.async_forecast_daily()
        assert isinstance(forecasts, list)
        assert len(forecasts) == len(collector.daily_forecasts_data["data"])

    async def test_async_forecast_daily_first_item_temperature(self):
        """First daily forecast item has the correct temperature."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        forecasts = await entity.async_forecast_daily()
        assert forecasts[0]["native_temperature"] == 34

    async def test_async_forecast_daily_includes_condition(self):
        """First daily forecast has condition from MAP_CONDITION."""
        collector = _make_mock_collector()
        icon = collector.daily_forecasts_data["data"][0]["icon_descriptor"]
        entity = make_weather_daily(collector, _make_mock_coordinator())
        forecasts = await entity.async_forecast_daily()
        assert forecasts[0]["condition"] == MAP_CONDITION[icon]

    async def test_async_forecast_hourly_returns_list(self):
        """async_forecast_hourly (via WeatherHourly) returns list with correct length."""
        collector = _make_mock_collector()
        entity = make_weather_hourly(collector, _make_mock_coordinator())
        forecasts = await entity.async_forecast_hourly()
        assert isinstance(forecasts, list)
        assert len(forecasts) == len(collector.hourly_forecasts_data["data"])

    async def test_async_forecast_hourly_includes_uv_index(self):
        """First hourly forecast has uv_index == 5."""
        collector = _make_mock_collector()
        entity = make_weather_hourly(collector, _make_mock_coordinator())
        forecasts = await entity.async_forecast_hourly()
        assert forecasts[0]["uv_index"] == 5

    async def test_weather_daily_raises_on_hourly(self):
        """WeatherDaily.async_forecast_hourly() raises NotImplementedError."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        with pytest.raises(NotImplementedError):
            await entity.async_forecast_hourly()

    async def test_weather_hourly_raises_on_daily(self):
        """WeatherHourly.async_forecast_daily() raises NotImplementedError."""
        collector = _make_mock_collector()
        entity = make_weather_hourly(collector, _make_mock_coordinator())
        with pytest.raises(NotImplementedError):
            await entity.async_forecast_daily()


# ---------------------------------------------------------------------------
# Supported features
# ---------------------------------------------------------------------------

class TestWeatherSupportedFeatures:
    def test_weather_daily_supported_features(self):
        """WeatherDaily only supports FORECAST_DAILY."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        assert entity.supported_features == WeatherEntityFeature.FORECAST_DAILY
        assert not (entity.supported_features & WeatherEntityFeature.FORECAST_HOURLY)

    def test_weather_hourly_supported_features(self):
        """WeatherHourly only supports FORECAST_HOURLY."""
        collector = _make_mock_collector()
        entity = make_weather_hourly(collector, _make_mock_coordinator())
        assert entity.supported_features == WeatherEntityFeature.FORECAST_HOURLY
        assert not (entity.supported_features & WeatherEntityFeature.FORECAST_DAILY)


# ---------------------------------------------------------------------------
# unique_id and name
# ---------------------------------------------------------------------------

class TestWeatherIdentity:
    def test_weather_daily_unique_id(self):
        """WeatherDaily unique_id is 'Test Location'."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        assert entity.unique_id == "Test Location"

    def test_weather_hourly_unique_id(self):
        """WeatherHourly unique_id is 'Test Location_hourly'."""
        collector = _make_mock_collector()
        entity = make_weather_hourly(collector, _make_mock_coordinator())
        assert entity.unique_id == "Test Location_hourly"

    def test_weather_daily_name(self):
        """WeatherDaily name is 'Test Location'."""
        collector = _make_mock_collector()
        entity = make_weather_daily(collector, _make_mock_coordinator())
        assert entity.name == "Test Location"

    def test_weather_hourly_name(self):
        """WeatherHourly name is 'Test Location Hourly'."""
        collector = _make_mock_collector()
        entity = make_weather_hourly(collector, _make_mock_coordinator())
        assert entity.name == "Test Location Hourly"
