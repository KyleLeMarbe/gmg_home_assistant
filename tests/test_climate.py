"""Exercise the GMG YAML platform using Home Assistant's climate service."""

from pathlib import Path
from unittest.mock import Mock

import pytest
from homeassistant.core import HomeAssistant
from homeassistant import config_entries, loader
from homeassistant.bootstrap import async_load_base_functionality
from homeassistant.setup import async_setup_component
from homeassistant.util.unit_system import METRIC_SYSTEM, US_CUSTOMARY_SYSTEM


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("units", "unit", "current", "target", "requested"),
    [
        (US_CUSTOMARY_SYSTEM, "°F", 212, 230, 248),
        (METRIC_SYSTEM, "°C", 100, 110, 120),
    ],
)
async def test_configured_grill_temperature(
    tmp_path, monkeypatch, units, unit, current, target, requested
):
    """Keep the grill protocol in Fahrenheit while HA displays and accepts either unit."""
    components = tmp_path / "custom_components"
    components.mkdir()
    (components / "gmg").symlink_to(
        Path(__file__).resolve().parents[1] / "custom_components" / "gmg",
        target_is_directory=True,
    )
    hass = HomeAssistant(str(tmp_path))
    hass.config.units = units
    grill = Mock(
        _ip="192.0.2.1",
        _serial_number="TestGrill",
        MAX_TEMP_F=500,
        MIN_TEMP_F=150,
        MAX_TEMP_F_PROBE=300,
        MIN_TEMP_F_PROBE=32,
    )
    grill.status.return_value = {
        "on": 1,
        "temp": 212,
        "grill_set_temp": 230,
        "probe1_temp": 212,
        "probe1_set_temp": 230,
        "probe2_temp": 212,
        "probe2_set_temp": 230,
    }
    loader.async_setup(hass)
    hass.config_entries = config_entries.ConfigEntries(hass, {})
    await async_load_base_functionality(hass)
    await loader.async_get_integration(hass, "gmg")
    monkeypatch.setattr(
        "custom_components.gmg.climate.createGrillObject", lambda *_: [grill]
    )

    try:
        assert await async_setup_component(
            hass,
            "climate",
            {"climate": [{"platform": "gmg", "host": grill._ip, "grill_name": "TestGrill"}]},
        )
        await hass.async_block_till_done()
        entity_id = "climate.testgrill"
        state = hass.states.get(entity_id)
        assert state is not None
        assert state.attributes["current_temperature"] == pytest.approx(current, abs=0.5)
        assert state.attributes["temperature"] == pytest.approx(target, abs=0.5)
        if hasattr(type_for_climate(), "native_temperature_unit"):
            assert state.attributes["temperature_unit"] == unit

        await hass.services.async_call(
            "climate",
            "set_temperature",
            {"entity_id": entity_id, "temperature": requested},
            blocking=True,
        )
        grill.set_temp.assert_called_once_with(248)
    finally:
        await hass.async_stop()


def type_for_climate():
    """Get the real climate base class after platform setup."""
    from homeassistant.components.climate import ClimateEntity

    return ClimateEntity
