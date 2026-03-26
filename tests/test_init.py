"""Tests for __init__.py: async_setup, async_migrate_entry, BomDataUpdateCoordinator."""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch, call

from homeassistant.const import CONF_LATITUDE, CONF_LONGITUDE

from custom_components.bureau_of_meteorology_uv.const import (
    COLLECTOR,
    COORDINATOR,
    CONF_FORECASTS_BASENAME,
    CONF_WEATHER_NAME,
    DOMAIN,
)
from custom_components.bureau_of_meteorology_uv import (
    async_setup,
    async_migrate_entry,
    BomDataUpdateCoordinator,
)


# ---------------------------------------------------------------------------
# async_setup test
# ---------------------------------------------------------------------------

class TestAsyncSetup:
    async def test_async_setup(self, hass):
        """async_setup sets hass.data[DOMAIN] to a dict and returns True."""
        result = await async_setup(hass, {})
        assert result is True
        assert DOMAIN in hass.data
        assert isinstance(hass.data[DOMAIN], dict)


# ---------------------------------------------------------------------------
# async_migrate_entry tests
# ---------------------------------------------------------------------------

class TestAsyncMigrateEntry:
    async def test_migrate_entry_v1_to_v2(self, hass):
        """v1 entry with forecasts_basename migrates to v2 with weather_name set."""
        mock_entry = MagicMock()
        mock_entry.version = 1
        mock_entry.data = {CONF_FORECASTS_BASENAME: "Darwin"}

        captured = {}

        def fake_update(entry, data):
            captured.update(data)

        hass.config_entries.async_update_entry = fake_update

        result = await async_migrate_entry(hass, mock_entry)

        assert result is True
        assert mock_entry.version == 2
        assert captured.get(CONF_WEATHER_NAME) == "Darwin"
        assert captured.get(CONF_FORECASTS_BASENAME) == "Darwin"


# ---------------------------------------------------------------------------
# BomDataUpdateCoordinator.remove_empty_devices test
# ---------------------------------------------------------------------------

class TestBomDataUpdateCoordinator:
    async def test_coordinator_entity_cleanup(self, hass):
        """remove_empty_devices removes a device with no entities from the registry."""
        mock_collector = MagicMock()
        mock_collector.async_update = AsyncMock()

        mock_entity_registry = MagicMock()
        mock_device_registry = MagicMock()

        mock_device_entry = MagicMock()
        mock_device_entry.id = "device_001"
        mock_device_entry.name = "Test Device"

        # dr/er module-level functions used by remove_empty_devices
        with (
            patch(
                "custom_components.bureau_of_meteorology_uv.er.async_get",
                return_value=mock_entity_registry,
            ),
            patch(
                "custom_components.bureau_of_meteorology_uv.dr.async_get",
                return_value=mock_device_registry,
            ),
            patch(
                "custom_components.bureau_of_meteorology_uv.dr.async_entries_for_config_entry",
                return_value=[mock_device_entry],
            ),
            patch(
                "custom_components.bureau_of_meteorology_uv.er.async_entries_for_device",
                return_value=[],  # no entities → device should be removed
            ),
            patch(
                "homeassistant.helpers.update_coordinator.DataUpdateCoordinator.__init__",
                return_value=None,
            ),
        ):
            coordinator = BomDataUpdateCoordinator.__new__(BomDataUpdateCoordinator)
            coordinator.hass = hass
            coordinator.collector = mock_collector
            coordinator.config_entry = MagicMock()
            coordinator.config_entry.entry_id = "test_entry_id"

            coordinator.remove_empty_devices()

        mock_device_registry.async_update_device.assert_called_once_with(
            "device_001", remove_config_entry_id="test_entry_id"
        )
