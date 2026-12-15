"""Tests for the selects, buttons, sensors and update backed by the app protocol."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from tplink_deco_api import (
    BandChannelWidth,
    FirmwareUpdate,
    NetworkQuality,
    QosSettings,
)

from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot, TpLinkDecoSnapshot
from custom_components.tplink_deco.button.deco_network_scan import (
    TpLinkDecoDecoNetworkScanButton,
)
from custom_components.tplink_deco.button.deco_optimize_channels import (
    TpLinkDecoDecoOptimizeChannelsButton,
)
from custom_components.tplink_deco.select.deco_coverage_type import (
    TpLinkDecoDecoCoverageTypeSelect,
)
from custom_components.tplink_deco.select.deco_qos_mode import (
    TpLinkDecoDecoQosModeSelect,
)
from custom_components.tplink_deco.sensor.deco_channel_2g import (
    TpLinkDecoDecoChannel2gSensor,
)
from custom_components.tplink_deco.sensor.deco_channel_5g import (
    TpLinkDecoDecoChannel5gSensor,
)
from custom_components.tplink_deco.sensor.deco_channel_quality import (
    TpLinkDecoDecoChannelQualitySensor,
)
from custom_components.tplink_deco.sensor.deco_channel_width_2g import (
    TpLinkDecoDecoChannelWidth2gSensor,
)
from custom_components.tplink_deco.sensor.deco_channel_width_5g import (
    TpLinkDecoDecoChannelWidth5gSensor,
)
from custom_components.tplink_deco.update.deco_firmware import (
    TpLinkDecoDecoFirmwareUpdate,
)

from .factories import make_node

NODE_MAC = "11:22:33:44:55:66"


def _width(band: str, bandwidth: int, channel: int) -> BandChannelWidth:
    return BandChannelWidth(
        band=band,
        bandwidth=bandwidth,
        configured_bandwidth=bandwidth,
        auto_bandwidth=True,
        auto_switch=False,
        channel=channel,
        auto_channel=True,
        supported_bandwidths=(),
    )


def _firmware(model: str, version: str, *, needed: bool) -> FirmwareUpdate:
    return FirmwareUpdate(
        device_model=model,
        name=model,
        version=version,
        hw_id="",
        oem_id="",
        need_to_upgrade=needed,
        need_force_upgrade=False,
        need_to_download=False,
        release_date="",
        release_note="Fixes" if needed else "",
        file_size=0,
        device_ids=(),
    )


SNAPSHOT = TpLinkDecoAppSnapshot(
    qos=QosSettings(mode="fair", priorities={}),
    coverage_type="auto",
    network_quality=NetworkQuality(
        state="idle", checks={"channel_quality": "optimizable"}
    ),
    channel_widths={
        "band2_4": _width("band2_4", 40, 10),
        "band5": _width("band5", 80, 48),
    },
    firmware_updates=(
        _firmware("X1500", "1.4.0", needed=False),
        _firmware("X20", "1.5.0 Build 1", needed=True),
    ),
)


def _coordinator(snapshot: TpLinkDecoAppSnapshot | None = SNAPSHOT) -> MagicMock:
    coordinator = MagicMock()
    coordinator.data = snapshot
    coordinator.last_update_success = True
    coordinator.async_execute = AsyncMock()
    coordinator.config_entry.runtime_data.coordinator.data = TpLinkDecoSnapshot(
        clients=[],
        nodes=[
            make_node(mac=NODE_MAC, device_model="X20", software_ver="1.4.0 Build 9")
        ],
        performance=None,
    )
    return coordinator


async def _sent(coordinator: MagicMock) -> MagicMock:
    app = MagicMock()
    coordinator.async_execute.call_args.args[0](app)
    return app


async def test_qos_mode_select() -> None:
    """The QoS select shows the mode and sends the chosen one."""
    coordinator = _coordinator()
    select = TpLinkDecoDecoQosModeSelect(coordinator, NODE_MAC)
    assert select.current_option == "fair"
    assert "game" in select.options
    assert "custom" not in select.options
    assert TpLinkDecoDecoQosModeSelect.is_supported(SNAPSHOT)
    await select.async_select_option("game")
    (await _sent(coordinator)).qos.set_qos.assert_called_once_with(mode="game")


async def test_coverage_type_select() -> None:
    """The coverage select shows the antenna mode and sends the chosen one."""
    coordinator = _coordinator()
    select = TpLinkDecoDecoCoverageTypeSelect(coordinator, NODE_MAC)
    assert select.current_option == "auto"
    assert select.options == ["auto", "horizontal", "vertical"]
    await select.async_select_option("vertical")
    app = await _sent(coordinator)
    app.wireless.set_coverage_type.assert_called_once_with("vertical")


def test_selects_without_data() -> None:
    """Missing settings read as unknown."""
    empty = _coordinator(TpLinkDecoAppSnapshot())
    assert TpLinkDecoDecoQosModeSelect(empty, NODE_MAC).current_option is None
    assert TpLinkDecoDecoCoverageTypeSelect(empty, NODE_MAC).current_option is None
    assert not TpLinkDecoDecoCoverageTypeSelect.is_supported(TpLinkDecoAppSnapshot())


@pytest.mark.parametrize(
    ("cls", "method"),
    [
        (TpLinkDecoDecoNetworkScanButton, "start_quality_scan"),
        (TpLinkDecoDecoOptimizeChannelsButton, "optimize_channels"),
    ],
)
async def test_optimization_buttons(cls: type, method: str) -> None:
    """The buttons start a scan or apply the recommended channels."""
    coordinator = _coordinator()
    button = cls(coordinator, NODE_MAC)
    assert cls.is_supported(SNAPSHOT)
    assert not cls.is_supported(TpLinkDecoAppSnapshot())
    await button.async_press()
    getattr((await _sent(coordinator)).optimization, method).assert_called_once_with()


def test_channel_quality_sensor() -> None:
    """The channel-quality sensor reports the scan's verdict."""
    sensor = TpLinkDecoDecoChannelQualitySensor(_coordinator(), NODE_MAC)
    assert sensor.native_value == "optimizable"
    assert "optimal" in (sensor.options or [])
    assert sensor.extra_state_attributes == {"scan_state": "idle"}
    empty = TpLinkDecoDecoChannelQualitySensor(
        _coordinator(TpLinkDecoAppSnapshot()), NODE_MAC
    )
    assert empty.native_value is None
    assert empty.extra_state_attributes == {}


@pytest.mark.parametrize(
    ("cls", "value"),
    [
        (TpLinkDecoDecoChannel2gSensor, 10),
        (TpLinkDecoDecoChannel5gSensor, 48),
        (TpLinkDecoDecoChannelWidth2gSensor, 40),
        (TpLinkDecoDecoChannelWidth5gSensor, 80),
    ],
)
def test_band_sensors(cls: type, value: int) -> None:
    """Channel and width sensors read their band."""
    assert cls(_coordinator(), NODE_MAC).native_value == value
    assert cls.is_supported(SNAPSHOT)
    assert cls(_coordinator(TpLinkDecoAppSnapshot()), NODE_MAC).native_value is None
    no_bands = TpLinkDecoAppSnapshot(channel_widths={})
    assert not cls.is_supported(no_bands)


async def test_firmware_update_pending() -> None:
    """The update entity offers the newer firmware of the main Deco's model."""
    coordinator = _coordinator()
    update = TpLinkDecoDecoFirmwareUpdate(coordinator, NODE_MAC)
    assert update.installed_version == "1.4.0 Build 9"
    assert update.latest_version == "1.5.0 Build 1"
    assert update.release_summary == "Fixes"
    assert TpLinkDecoDecoFirmwareUpdate.is_supported(SNAPSHOT)
    await update.async_install(None, backup=False)
    app = await _sent(coordinator)
    app.firmware.start_firmware_upgrade.assert_called_once_with()


def test_firmware_up_to_date() -> None:
    """Without a pending firmware the latest version is the installed one."""
    snapshot = TpLinkDecoAppSnapshot(
        firmware_updates=(_firmware("X20", "1.4.0 Build 9", needed=False),)
    )
    update = TpLinkDecoDecoFirmwareUpdate(_coordinator(snapshot), NODE_MAC)
    assert update.latest_version == update.installed_version
    assert update.release_summary is None


def test_firmware_without_node_or_list() -> None:
    """Unknown node or firmware list leaves the versions unknown."""
    coordinator = _coordinator(TpLinkDecoAppSnapshot())
    coordinator.config_entry.runtime_data.coordinator.data = None
    update = TpLinkDecoDecoFirmwareUpdate(coordinator, NODE_MAC)
    assert update.installed_version is None
    assert update.latest_version is None
