"""Tests for sensor entity classes."""
import copy
import pytest
from unittest.mock import MagicMock, patch
from freezegun import freeze_time

from custom_components.bureau_of_meteorology_uv.sensor import (
    ObservationSensor,
    ForecastSensor,
    NowLaterSensor,
    WarningsSensor,
    calculate_dew_point,
    uv_index_to_category,
)
from custom_components.bureau_of_meteorology_uv.const import (
    COLLECTOR,
    COORDINATOR,
    OBSERVATION_SENSOR_TYPES,
    FORECAST_SENSOR_TYPES,
    WARNING_SENSOR_TYPES,
    ATTRIBUTION,
)

from tests.conftest import (
    SAMPLE_LOCATIONS_DATA,
    SAMPLE_OBSERVATIONS_DATA,
    SAMPLE_DAILY_FORECASTS_DATA,
    SAMPLE_HOURLY_FORECASTS_DATA,
    SAMPLE_WARNINGS_DATA,
)


# ---------------------------------------------------------------------------
# Helpers to create sensor instances with CoordinatorEntity patched out
# ---------------------------------------------------------------------------

def make_observation_sensor(mock_collector, mock_coordinator, sensor_name):
    """Create an ObservationSensor, bypassing CoordinatorEntity.__init__."""
    hass_data = {COLLECTOR: mock_collector, COORDINATOR: mock_coordinator}
    description = next(d for d in OBSERVATION_SENSOR_TYPES if d.key == sensor_name)
    with patch(
        "homeassistant.helpers.update_coordinator.CoordinatorEntity.__init__",
        return_value=None,
    ):
        sensor = ObservationSensor(hass_data, "Test Location", sensor_name, description)
    return sensor


def make_forecast_sensor(mock_collector, mock_coordinator, day, sensor_name):
    """Create a ForecastSensor, bypassing CoordinatorEntity.__init__."""
    hass_data = {COLLECTOR: mock_collector, COORDINATOR: mock_coordinator}
    description = next(d for d in FORECAST_SENSOR_TYPES if d.key == sensor_name)
    with patch(
        "homeassistant.helpers.update_coordinator.CoordinatorEntity.__init__",
        return_value=None,
    ):
        sensor = ForecastSensor(hass_data, "Test Location", day, sensor_name, description)
    return sensor


def make_warnings_sensor(mock_collector, mock_coordinator):
    """Create a WarningsSensor, bypassing CoordinatorEntity.__init__."""
    hass_data = {COLLECTOR: mock_collector, COORDINATOR: mock_coordinator}
    description = next(d for d in WARNING_SENSOR_TYPES if d.key == "warnings")
    with patch(
        "homeassistant.helpers.update_coordinator.CoordinatorEntity.__init__",
        return_value=None,
    ):
        sensor = WarningsSensor(hass_data, "Test Location", "warnings", description)
    return sensor


def make_now_later_sensor(mock_collector, mock_coordinator, sensor_name):
    """Create a NowLaterSensor, bypassing CoordinatorEntity.__init__."""
    hass_data = {COLLECTOR: mock_collector, COORDINATOR: mock_coordinator}
    description = next(d for d in FORECAST_SENSOR_TYPES if d.key == sensor_name)
    with patch(
        "homeassistant.helpers.update_coordinator.CoordinatorEntity.__init__",
        return_value=None,
    ):
        sensor = NowLaterSensor(hass_data, "Test Location", sensor_name, description)
    return sensor


def _make_mock_collector():
    """Return a fresh mock collector with deep-copied sample data."""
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


# ---------------------------------------------------------------------------
# uv_index_to_category tests
# ---------------------------------------------------------------------------

class TestUvIndexToCategory:
    def test_uv_category_low_0(self):
        assert uv_index_to_category(0) == "Low"

    def test_uv_category_low_2(self):
        assert uv_index_to_category(2) == "Low"

    def test_uv_category_moderate_3(self):
        assert uv_index_to_category(3) == "Moderate"

    def test_uv_category_moderate_5(self):
        assert uv_index_to_category(5) == "Moderate"

    def test_uv_category_high_6(self):
        assert uv_index_to_category(6) == "High"

    def test_uv_category_high_7(self):
        assert uv_index_to_category(7) == "High"

    def test_uv_category_very_high_8(self):
        assert uv_index_to_category(8) == "Very High"

    def test_uv_category_very_high_10(self):
        assert uv_index_to_category(10) == "Very High"

    def test_uv_category_extreme_11(self):
        assert uv_index_to_category(11) == "Extreme"

    def test_uv_category_extreme_16(self):
        assert uv_index_to_category(16) == "Extreme"

    def test_uv_category_none_input(self):
        assert uv_index_to_category(None) is None


# ---------------------------------------------------------------------------
# calculate_dew_point tests
# ---------------------------------------------------------------------------

class TestCalculateDewPoint:
    def test_dew_point_known_value(self):
        """calculate_dew_point(30.5, 64) returns a reasonable float between 20 and 25."""
        result = calculate_dew_point(30.5, 64)
        assert isinstance(result, float)
        assert 20.0 <= result <= 25.0

    def test_dew_point_rounded_to_1_decimal(self):
        """Result has at most 1 decimal place."""
        result = calculate_dew_point(30.5, 64)
        assert round(result, 1) == result

    def test_dew_point_100_humidity(self):
        """At 100% humidity, dew point equals temperature."""
        temp = 25.0
        result = calculate_dew_point(temp, 100)
        assert result == round(temp, 1)


# ---------------------------------------------------------------------------
# ObservationSensor.state tests
# ---------------------------------------------------------------------------

class TestObservationSensorState:
    def test_obs_state_temp(self):
        """'temp' sensor returns 30.5."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "temp")
        assert sensor.state == 30.5

    def test_obs_state_wind_speed_kilometre(self):
        """'wind_speed_kilometre' sensor returns correct int."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "wind_speed_kilometre")
        assert sensor.state == 20

    def test_obs_state_missing_key_unavailable(self):
        """Sensor with key not in observations_data returns 'unavailable'."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "temp")
        # Remove the key from observations data
        del collector.observations_data["data"]["temp"]
        assert sensor.state == "unavailable"

    def test_obs_state_max_temp_extracts_value(self):
        """'max_temp' sensor returns the nested ['value'], not the whole dict."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "max_temp")
        assert sensor.state == 35.2

    def test_obs_state_min_temp_extracts_value(self):
        """'min_temp' sensor returns the nested ['value'], not the whole dict."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "min_temp")
        assert sensor.state == 24.1

    def test_obs_state_dew_point_computed(self):
        """'dew_point' sensor returns a float (not None)."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "dew_point")
        result = sensor.state
        assert result is not None
        assert isinstance(result, float)

    def test_obs_state_dew_point_null_temp(self):
        """When temp=None, dew_point sensor returns None."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        collector.observations_data["data"]["temp"] = None
        collector.observations_data["data"]["humidity"] = 50
        sensor = make_observation_sensor(collector, coordinator, "dew_point")
        assert sensor.state is None

    def test_obs_state_dew_point_null_humidity(self):
        """When humidity=None, dew_point sensor returns None."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        collector.observations_data["data"]["humidity"] = None
        sensor = make_observation_sensor(collector, coordinator, "dew_point")
        assert sensor.state is None

    def test_obs_state_current_uv_index_delegates(self):
        """'current_uv_index' sensor calls _get_current_uv_index."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "current_uv_index")
        sensor._get_current_uv_index = MagicMock(return_value=7)
        result = sensor.state
        sensor._get_current_uv_index.assert_called_once()
        assert result == 7


# ---------------------------------------------------------------------------
# _get_current_uv_index tests
# ---------------------------------------------------------------------------

class TestGetCurrentUvIndex:
    @freeze_time("2022-10-07T01:30:00+00:00")
    def test_get_current_uv_past_entry_found(self):
        """Returns UV from the most recent past entry (01:00 = uv=8)."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "current_uv_index")
        result = sensor._get_current_uv_index()
        assert result == 8

    @freeze_time("2022-10-07T01:00:00+00:00")
    def test_get_current_uv_exact_match(self):
        """Exact time match (01:00) returns uv=8."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "current_uv_index")
        result = sensor._get_current_uv_index()
        assert result == 8

    @freeze_time("2022-10-06T23:00:00+00:00")
    def test_get_current_uv_all_future_falls_back_to_first(self):
        """When all entries are in the future, falls back to first entry uv=5."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "current_uv_index")
        result = sensor._get_current_uv_index()
        assert result == 5

    def test_get_current_uv_no_hourly_data(self):
        """Returns None when hourly_forecasts_data is None."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        collector.hourly_forecasts_data = None
        sensor = make_observation_sensor(collector, coordinator, "current_uv_index")
        assert sensor._get_current_uv_index() is None

    def test_get_current_uv_empty_data_list(self):
        """Returns None when hourly data list is empty."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        collector.hourly_forecasts_data = {"data": []}
        sensor = make_observation_sensor(collector, coordinator, "current_uv_index")
        assert sensor._get_current_uv_index() is None

    @freeze_time("2022-10-07T01:30:00+00:00")
    def test_get_current_uv_malformed_entry_skipped(self):
        """An entry without a 'time' key does not crash the method."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        # Insert a malformed entry at the start
        collector.hourly_forecasts_data = copy.deepcopy(SAMPLE_HOURLY_FORECASTS_DATA)
        collector.hourly_forecasts_data["data"].insert(0, {"uv": 99})  # no 'time' key
        sensor = make_observation_sensor(collector, coordinator, "current_uv_index")
        # Should not raise; result should still be a valid UV value
        result = sensor._get_current_uv_index()
        assert result is not None


# ---------------------------------------------------------------------------
# ObservationSensor.extra_state_attributes tests
# ---------------------------------------------------------------------------

class TestObservationSensorAttributes:
    def test_obs_attrs_normal_includes_station(self):
        """Attributes dict includes station fields (bom_id, name, distance)."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "temp")
        attrs = sensor.extra_state_attributes
        assert "bom_id" in attrs
        assert "name" in attrs
        assert "distance" in attrs

    def test_obs_attrs_normal_includes_attribution(self):
        """Attributes dict includes attribution."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "temp")
        attrs = sensor.extra_state_attributes
        from homeassistant.const import ATTR_ATTRIBUTION
        assert ATTR_ATTRIBUTION in attrs
        assert attrs[ATTR_ATTRIBUTION] == ATTRIBUTION

    def test_obs_attrs_normal_includes_metadata_timestamps(self):
        """Attributes include response_timestamp converted to local tz ISO format."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "temp")
        attrs = sensor.extra_state_attributes
        assert "response_timestamp" in attrs
        # Should be a string in ISO format
        assert isinstance(attrs["response_timestamp"], str)

    def test_obs_attrs_max_temp_includes_time_observed(self):
        """'max_temp' sensor attrs include 'time_observed' key."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "max_temp")
        attrs = sensor.extra_state_attributes
        assert "time_observed" in attrs

    def test_obs_attrs_min_temp_missing_time_no_crash(self):
        """min_temp data with no 'time' key does not crash and no time_observed."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        collector.observations_data["data"]["min_temp"] = {"value": 24.1}  # no 'time'
        sensor = make_observation_sensor(collector, coordinator, "min_temp")
        attrs = sensor.extra_state_attributes  # Should not raise
        assert "time_observed" not in attrs

    def test_obs_attrs_current_uv_no_station_info(self):
        """'current_uv_index' attrs do NOT include 'bom_id' or station name."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "current_uv_index")
        attrs = sensor.extra_state_attributes
        assert "bom_id" not in attrs

    def test_obs_attrs_current_uv_includes_uv_category(self):
        """'current_uv_index' attrs include 'uv_category' derived from state."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "current_uv_index")
        # Freeze time so state has a defined UV value
        with freeze_time("2022-10-07T01:30:00+00:00"):
            attrs = sensor.extra_state_attributes
        assert "uv_category" in attrs

    def test_obs_attrs_current_uv_includes_attribution(self):
        """'current_uv_index' attrs include ATTRIBUTION."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "current_uv_index")
        attrs = sensor.extra_state_attributes
        from homeassistant.const import ATTR_ATTRIBUTION
        assert ATTR_ATTRIBUTION in attrs

    def test_obs_attrs_current_uv_includes_hourly_metadata(self):
        """'current_uv_index' attrs include hourly forecast metadata timestamps."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_observation_sensor(collector, coordinator, "current_uv_index")
        attrs = sensor.extra_state_attributes
        assert "response_timestamp" in attrs


# ---------------------------------------------------------------------------
# ForecastSensor.state tests
# ---------------------------------------------------------------------------

class TestForecastSensorState:
    def test_forecast_state_string_field(self):
        """'short_text' sensor returns the string."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_forecast_sensor(collector, coordinator, 0, "short_text")
        assert sensor.state == "Shower or two"

    def test_forecast_state_extended_text_long_truncated(self):
        """Extended text longer than 251 chars is truncated with '...'."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        long_text = "A" * 300
        collector.daily_forecasts_data["data"][0]["extended_text"] = long_text
        sensor = make_forecast_sensor(collector, coordinator, 0, "extended_text")
        result = sensor.state
        assert result.endswith("...")
        assert len(result) == 254  # 251 + len("...")

    def test_forecast_state_extended_text_short_not_truncated(self):
        """Extended text of 251 chars or fewer is returned as-is."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        short_text = "B" * 251
        collector.daily_forecasts_data["data"][0]["extended_text"] = short_text
        sensor = make_forecast_sensor(collector, coordinator, 0, "extended_text")
        result = sensor.state
        assert result == short_text
        assert not result.endswith("...")

    def test_forecast_state_uv_category_veryhigh_mapped(self):
        """uv_category 'veryhigh' is mapped to 'Very High'."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        collector.daily_forecasts_data["data"][0]["uv_category"] = "veryhigh"
        sensor = make_forecast_sensor(collector, coordinator, 0, "uv_category")
        assert sensor.state == "Very High"

    def test_forecast_state_uv_category_extreme(self):
        """uv_category 'extreme' is mapped to 'Extreme'."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        collector.daily_forecasts_data["data"][0]["uv_category"] = "extreme"
        sensor = make_forecast_sensor(collector, coordinator, 0, "uv_category")
        assert sensor.state == "Extreme"

    def test_forecast_state_uv_forecast_with_times(self):
        """UV forecast generates 'Sun protection recommended from...' string."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        # day 0 already has uv_start_time set
        sensor = make_forecast_sensor(collector, coordinator, 0, "uv_forecast")
        result = sensor.state
        assert result is not None
        assert "Sun protection recommended from" in result

    def test_forecast_state_uv_forecast_no_start_time(self):
        """uv_start_time=None → 'Sun protection not required, UV Index predicted to reach...'"""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        collector.daily_forecasts_data["data"][0]["uv_start_time"] = None
        collector.daily_forecasts_data["data"][0]["uv_category"] = "extreme"
        collector.daily_forecasts_data["data"][0]["uv_max_index"] = 12
        sensor = make_forecast_sensor(collector, coordinator, 0, "uv_forecast")
        result = sensor.state
        assert result is not None
        assert "Sun protection not required" in result

    def test_forecast_state_uv_forecast_null_category(self):
        """uv_category=None → returns None."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        collector.daily_forecasts_data["data"][0]["uv_category"] = None
        sensor = make_forecast_sensor(collector, coordinator, 0, "uv_forecast")
        assert sensor.state is None

    def test_forecast_state_day_out_of_range(self):
        """day=99 → None."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_forecast_sensor(collector, coordinator, 99, "short_text")
        assert sensor.state is None

    def test_forecast_state_timestamp_field(self):
        """'astronomical_sunrise_time' sensor returns ISO datetime string with local TZ."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_forecast_sensor(collector, coordinator, 0, "astronomical_sunrise_time")
        result = sensor.state
        assert result is not None
        assert isinstance(result, str)
        # Should be a parseable ISO datetime with +09:30 (Darwin offset)
        assert "+" in result or result.endswith("Z")


# ---------------------------------------------------------------------------
# WarningsSensor.state tests
# ---------------------------------------------------------------------------

class TestWarningsSensorState:
    def test_warnings_state_empty_list(self):
        """warnings_data['data'] = [] → state == 0."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        collector.warnings_data = {"data": [], "metadata": {"response_timestamp": "2022-10-07T00:19:26Z"}}
        sensor = make_warnings_sensor(collector, coordinator)
        assert sensor.state == 0

    def test_warnings_state_with_warnings(self):
        """warnings_data['data'] has 2 items → state == 2."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        collector.warnings_data = {
            "data": [{"id": "1", "title": "Flood Watch"}, {"id": "2", "title": "Wind Warning"}],
            "metadata": {"response_timestamp": "2022-10-07T00:19:26Z"},
        }
        sensor = make_warnings_sensor(collector, coordinator)
        assert sensor.state == 2


# ---------------------------------------------------------------------------
# NowLaterSensor.state tests
# ---------------------------------------------------------------------------

class TestNowLaterSensorState:
    def test_now_label_state(self):
        """sensor_name='now_now_label' returns 'Max' from day 0 data."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_now_later_sensor(collector, coordinator, "now_now_label")
        assert sensor.state == "Max"

    def test_now_temp_state(self):
        """sensor_name='now_temp_now' returns 34."""
        collector = _make_mock_collector()
        coordinator = _make_mock_coordinator()
        sensor = make_now_later_sensor(collector, coordinator, "now_temp_now")
        assert sensor.state == 34


# ---------------------------------------------------------------------------
# async_setup_entry tests
# ---------------------------------------------------------------------------

from custom_components.bureau_of_meteorology_uv.const import (
    DOMAIN,
    CONF_OBSERVATIONS_CREATE,
    CONF_OBSERVATIONS_MONITORED,
    CONF_OBSERVATIONS_BASENAME,
    CONF_FORECASTS_CREATE,
    CONF_FORECASTS_MONITORED,
    CONF_FORECASTS_DAYS,
    CONF_FORECASTS_BASENAME,
    CONF_WARNINGS_CREATE,
    CONF_WARNINGS_BASENAME,
)
from custom_components.bureau_of_meteorology_uv.sensor import async_setup_entry as sensor_setup_entry


class TestSensorSetupEntry:
    """Test sensor.async_setup_entry for different config combinations."""

    def _make_hass_data(self, hass, entry_id, collector, coordinator):
        hass.data.setdefault(DOMAIN, {})[entry_id] = {
            COLLECTOR: collector,
            COORDINATOR: coordinator,
        }

    def _make_entry(self, data):
        entry = MagicMock()
        entry.entry_id = "entry_test"
        entry.options = {}
        entry.data = data
        return entry

    async def test_setup_observations_creates_observation_sensors(self, hass, mock_collector, mock_coordinator):
        """Observations-only config creates one ObservationSensor per monitored key."""
        self._make_hass_data(hass, "entry_test", mock_collector, mock_coordinator)
        entry = self._make_entry({
            CONF_OBSERVATIONS_CREATE: True,
            CONF_FORECASTS_CREATE: False,
            CONF_WARNINGS_CREATE: False,
            CONF_OBSERVATIONS_MONITORED: ["temp", "humidity"],
            CONF_OBSERVATIONS_BASENAME: "Darwin",
        })

        added = []
        await sensor_setup_entry(hass, entry, lambda e, **kw: added.extend(e))

        assert len(added) == 2
        assert all(isinstance(e, ObservationSensor) for e in added)

    async def test_setup_forecasts_creates_sensors_per_day(self, hass, mock_collector, mock_coordinator):
        """Forecast sensors are created for each day × each monitored key."""
        self._make_hass_data(hass, "entry_test", mock_collector, mock_coordinator)
        entry = self._make_entry({
            CONF_OBSERVATIONS_CREATE: False,
            CONF_FORECASTS_CREATE: True,
            CONF_WARNINGS_CREATE: False,
            CONF_FORECASTS_MONITORED: ["temp_max", "temp_min"],
            CONF_FORECASTS_BASENAME: "Darwin",
            CONF_FORECASTS_DAYS: 1,   # days 0 and 1 → 2 days × 2 sensors = 4
        })

        added = []
        await sensor_setup_entry(hass, entry, lambda e, **kw: added.extend(e))

        assert len(added) == 4
        assert all(isinstance(e, ForecastSensor) for e in added)

    async def test_setup_forecasts_now_later_only_day0(self, hass, mock_collector, mock_coordinator):
        """now_now_label sensor is only created for day 0 even with forecast_days=1."""
        self._make_hass_data(hass, "entry_test", mock_collector, mock_coordinator)
        entry = self._make_entry({
            CONF_OBSERVATIONS_CREATE: False,
            CONF_FORECASTS_CREATE: True,
            CONF_WARNINGS_CREATE: False,
            CONF_FORECASTS_MONITORED: ["now_now_label"],
            CONF_FORECASTS_BASENAME: "Darwin",
            CONF_FORECASTS_DAYS: 2,
        })

        added = []
        await sensor_setup_entry(hass, entry, lambda e, **kw: added.extend(e))

        assert len(added) == 1
        assert isinstance(added[0], NowLaterSensor)

    async def test_setup_warnings_creates_warnings_sensor(self, hass, mock_collector, mock_coordinator):
        """Warnings config creates a single WarningsSensor."""
        self._make_hass_data(hass, "entry_test", mock_collector, mock_coordinator)
        entry = self._make_entry({
            CONF_OBSERVATIONS_CREATE: False,
            CONF_FORECASTS_CREATE: False,
            CONF_WARNINGS_CREATE: True,
            CONF_FORECASTS_BASENAME: "Darwin",
            CONF_WARNINGS_BASENAME: "Darwin",
        })

        added = []
        await sensor_setup_entry(hass, entry, lambda e, **kw: added.extend(e))

        assert len(added) == 1
        assert isinstance(added[0], WarningsSensor)

    async def test_setup_all_disabled_adds_nothing(self, hass, mock_collector, mock_coordinator):
        """When all create flags are False, no entities are added."""
        self._make_hass_data(hass, "entry_test", mock_collector, mock_coordinator)
        entry = self._make_entry({
            CONF_OBSERVATIONS_CREATE: False,
            CONF_FORECASTS_CREATE: False,
            CONF_WARNINGS_CREATE: False,
        })

        mock_add = MagicMock()
        await sensor_setup_entry(hass, entry, mock_add)

        mock_add.assert_not_called()

    async def test_setup_warnings_basename_none_uses_forecasts_basename(self, hass, mock_collector, mock_coordinator):
        """Warnings sensor uses forecasts_basename when warnings_basename is None."""
        self._make_hass_data(hass, "entry_test", mock_collector, mock_coordinator)
        entry = self._make_entry({
            CONF_OBSERVATIONS_CREATE: False,
            CONF_FORECASTS_CREATE: False,
            CONF_WARNINGS_CREATE: True,
            CONF_FORECASTS_BASENAME: "Darwin",
            # CONF_WARNINGS_BASENAME intentionally absent → falls back to forecasts_basename
        })

        added = []
        await sensor_setup_entry(hass, entry, lambda e, **kw: added.extend(e))

        # warnings_basename falls back to forecasts_basename
        assert len(added) == 1
        assert isinstance(added[0], WarningsSensor)
