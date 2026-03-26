# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

```bash
# Run all tests
.venv/bin/pytest tests/

# Run a single test file
.venv/bin/pytest tests/test_sensor.py

# Run a single test by name
.venv/bin/pytest tests/test_sensor.py::TestObservationSensor::test_state_temp

# Run with coverage
.venv/bin/pytest tests/ --cov=custom_components/bureau_of_meteorology_uv --cov-report=term-missing

# Run with short tracebacks (recommended)
.venv/bin/pytest tests/ --tb=short -q
```

There is no linter or build step — this is a Home Assistant custom component deployed by copying files.

## Architecture

This is a Home Assistant custom component for the Australian Bureau of Meteorology (BOM). It fetches data from the undocumented BOM API at `https://api.weather.bom.gov.au/v1/locations/` and exposes it as HA entities.

### Data flow

1. **`PyBoM/collector.py` (`Collector`)** — the data layer. Takes lat/lon, encodes a geohash, and fetches from 5 BOM endpoints: locations, observations, daily forecasts, hourly forecasts, warnings. Has a built-in retry/cache mechanism and is throttled to once per 5 minutes via HA's `@Throttle` decorator.

2. **`__init__.py` (`BomDataUpdateCoordinator`)** — wraps `Collector.async_update` in HA's `DataUpdateCoordinator` with a 5-minute interval and 60-second debounce. Also handles device cleanup when entities are removed.

3. **`sensor.py` / `weather.py`** — HA entity platforms. `async_setup_entry` in `sensor.py` creates instances of `ObservationSensor`, `ForecastSensor`, `NowLaterSensor`, and `WarningsSensor` based on the config entry options. `weather.py` creates `WeatherDaily` and `WeatherHourly` entities.

### Key geohash detail

`Collector.__init__` calls `geohash_encode(lat, lon)` which defaults to `precision=6`. Both `self.geohash7` and `self.geohash6` are **6 characters** — the variable names are misleading (historical artifact). The locations endpoint uses `geohash7` (6 chars); all other endpoints use `geohash6` (also 6 chars, a prefix of the same value).

### Config entry options vs data

The integration uses both `entry.data` (set at initial config) and `entry.options` (set via the options flow / reconfiguration). Code that reads config values always checks `options` first and falls back to `data`. When testing, `entry.options = {}` and `entry.data = {...}` is the typical pattern — but note that `dict.get(key, default)` only uses the default when the key is **absent**, not when the value is `None`.

### Sensor entity hierarchy

```
CoordinatorEntity + SensorEntity
    └── SensorBase           (shared name/unique_id/device_info)
            ├── ObservationSensor   (reads from collector.observations_data; current_uv_index reads from hourly_forecasts_data)
            ├── ForecastSensor      (reads from collector.daily_forecasts_data[day][key])
            ├── NowLaterSensor      (reads from collector.daily_forecasts_data[0])
            └── WarningsSensor      (reads from collector.warnings_data)
```

### Testing patterns

- Use `.venv/bin/pytest` (no system pytest installed).
- The `hass` fixture comes from `pytest-homeassistant-custom-component`.
- `asyncio_mode = auto` is set in `pytest.ini` — no `@pytest.mark.asyncio` needed.
- Do **not** use real `aiohttp.ClientSession` in tests — aiohttp 3.9+ leaves a background thread that HA's test cleanup detects as a leak. Use `MagicMock` with async context managers instead.
- Do **not** use `hass.config_entries.flow.async_init(DOMAIN, ...)` to test config flow steps — HA can't discover the custom component in the test environment. Instead, directly instantiate `ConfigFlow()` and set `flow.hass`, `flow.context`, etc., then call step methods directly.
- `conftest.py` provides `SAMPLE_*` data constants and `mock_collector`, `mock_coordinator`, `hass_data` fixtures.
