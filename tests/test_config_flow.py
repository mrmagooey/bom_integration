"""Tests for ConfigFlow and BomOptionsFlow."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE

from custom_components.bureau_of_meteorology_uv.config_flow import ConfigFlow
from custom_components.bureau_of_meteorology_uv.const import (
    CONF_FORECASTS_BASENAME,
    CONF_OBSERVATIONS_CREATE,
    CONF_FORECASTS_CREATE,
    CONF_WARNINGS_CREATE,
    CONF_WEATHER_NAME,
    DOMAIN,
)

from tests.conftest import SAMPLE_LOCATIONS_DATA, SAMPLE_OBSERVATIONS_DATA


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_mock_collector():
    """Return a Collector mock that has valid locations_data."""
    collector = MagicMock()
    collector.locations_data = SAMPLE_LOCATIONS_DATA
    collector.observations_data = SAMPLE_OBSERVATIONS_DATA
    collector.get_locations_data = AsyncMock()
    collector.async_update = AsyncMock()
    return collector


def _make_null_collector():
    """Return a Collector mock whose locations_data stays None (bad location)."""
    collector = MagicMock()
    collector.locations_data = None
    collector.get_locations_data = AsyncMock()
    collector.async_update = AsyncMock()
    return collector


def _make_flow(hass):
    """Instantiate ConfigFlow directly, bypassing HA integration discovery."""
    flow = ConfigFlow()
    flow.hass = hass
    flow.flow_id = "test_flow"
    flow.handler = DOMAIN
    flow.context = {"source": "user"}
    flow.data = {}
    return flow


# ---------------------------------------------------------------------------
# ConfigFlow tests
# ---------------------------------------------------------------------------

class TestConfigFlow:
    async def test_user_step_shows_form(self, hass):
        """GET user step shows form with latitude/longitude fields."""
        flow = _make_flow(hass)
        result = await flow.async_step_user(None)

        assert result["type"] == "form"
        assert result["step_id"] == "user"
        schema_keys = [str(k) for k in result["data_schema"].schema]
        assert any("latitude" in k for k in schema_keys)
        assert any("longitude" in k for k in schema_keys)

    async def test_user_step_valid_location(self, hass):
        """POST valid coords with a mocked valid Collector → proceeds to weather_name."""
        mock_collector = _make_mock_collector()
        flow = _make_flow(hass)

        with patch(
            "custom_components.bureau_of_meteorology_uv.config_flow.Collector",
            return_value=mock_collector,
        ):
            result = await flow.async_step_user(
                {CONF_LATITUDE: -12.463763, CONF_LONGITUDE: 130.844398}
            )

        assert result["type"] == "form"
        assert result["step_id"] == "weather_name"

    async def test_user_step_bad_location(self, hass):
        """POST coords where get_locations_data leaves locations_data=None → bad_location error."""
        mock_collector = _make_null_collector()
        flow = _make_flow(hass)

        with patch(
            "custom_components.bureau_of_meteorology_uv.config_flow.Collector",
            return_value=mock_collector,
        ):
            result = await flow.async_step_user(
                {CONF_LATITUDE: -12.463763, CONF_LONGITUDE: 130.844398}
            )

        assert result["type"] == "form"
        assert result["step_id"] == "user"
        assert result["errors"]["base"] == "bad_location"

    async def test_weather_name_step_shows_form(self, hass):
        """After user step, weather_name step shows a form."""
        mock_collector = _make_mock_collector()
        flow = _make_flow(hass)
        flow.collector = mock_collector

        result = await flow.async_step_weather_name(None)

        assert result["type"] == "form"
        assert result["step_id"] == "weather_name"

    async def test_sensors_create_step_shows_form(self, hass):
        """async_step_sensors_create returns a toggle form."""
        flow = _make_flow(hass)
        result = await flow.async_step_sensors_create(None)

        assert result["type"] == "form"
        assert result["step_id"] == "sensors_create"


# ---------------------------------------------------------------------------
# async_migrate_entry test
# ---------------------------------------------------------------------------

class TestMigrateEntry:
    async def test_migration_v1_to_v2_copies_forecasts_basename(self, hass):
        """v1 entry with forecasts_basename → v2 entry has weather_name set."""
        from custom_components.bureau_of_meteorology_uv import async_migrate_entry

        mock_entry = MagicMock()
        mock_entry.version = 1
        mock_entry.data = {CONF_FORECASTS_BASENAME: "Darwin"}

        updated_data = {}

        def fake_update(entry, data):
            updated_data.update(data)

        hass.config_entries.async_update_entry = fake_update

        result = await async_migrate_entry(hass, mock_entry)

        assert result is True
        assert mock_entry.version == 2
        assert updated_data.get(CONF_WEATHER_NAME) == "Darwin"
