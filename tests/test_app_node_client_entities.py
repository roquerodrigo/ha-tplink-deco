"""Tests for the per-Deco and per-client entities backed by the Deco app protocol."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest
from tplink_deco_api import ClientLink, FirmwareUpdate

from custom_components.tplink_deco.api import TpLinkDecoAppSnapshot, TpLinkDecoSnapshot
from custom_components.tplink_deco.button.deco_reboot import TpLinkDecoDecoRebootButton
from custom_components.tplink_deco.button.deco_wps import TpLinkDecoDecoWpsButton
from custom_components.tplink_deco.select.client_preferred_deco import (
    TpLinkDecoClientPreferredDecoSelect,
)
from custom_components.tplink_deco.sensor.client_deco import TpLinkDecoClientDecoSensor
from custom_components.tplink_deco.sensor.client_signal import (
    TpLinkDecoClientSignalSensor,
)
from custom_components.tplink_deco.sensor.deco_node_clients import (
    TpLinkDecoDecoNodeClientsSensor,
)
from custom_components.tplink_deco.update.deco_firmware import (
    TpLinkDecoDecoFirmwareUpdate,
)

from .factories import make_client, make_node

MASTER = make_node(mac="11:22:33:44:55:66", device_id="AAAA", nickname="Living Room")
SATELLITE = make_node(
    mac="11:22:33:44:55:77",
    role="slave",
    device_id="BBBB",
    device_model="X1500",
    software_ver="1.4.0 Build 1",
    nickname="custom",
    custom_nickname="Office",
)
PHONE = make_client(mac="AA:BB:CC:DD:EE:01")
LAPTOP = make_client(mac="AA:BB:CC:DD:EE:02")


def _link(mac: str, device_id: str, *, preferred: str | None = None) -> ClientLink:
    return ClientLink(
        mac=mac,
        device_id=device_id,
        band="band5",
        signal_strength=-61,
        signal_level=3,
        preferred_device_id=preferred,
    )


def _firmware(model: str, version: str, *, ids: tuple[str, ...]) -> FirmwareUpdate:
    return FirmwareUpdate(
        device_model=model,
        name=model,
        version=version,
        hw_id="",
        oem_id="",
        need_to_upgrade=True,
        need_force_upgrade=False,
        need_to_download=False,
        release_date="",
        release_note="Fixes",
        file_size=0,
        device_ids=ids,
    )


APP = TpLinkDecoAppSnapshot(
    devices=(MASTER, SATELLITE),
    client_links=(
        _link(PHONE.mac, "BBBB", preferred="BBBB"),
        _link(LAPTOP.mac, "BBBB"),
    ),
    firmware_updates=(_firmware("X1500", "1.5.0 Build 2", ids=("BBBB",)),),
)


def _coordinator(app: TpLinkDecoAppSnapshot | None = APP) -> MagicMock:
    """Build a main coordinator whose entry carries an app coordinator."""
    coordinator = MagicMock()
    coordinator.data = TpLinkDecoSnapshot(
        clients=[PHONE, LAPTOP], nodes=[MASTER, SATELLITE], performance=None
    )
    coordinator.last_update_success = True
    app_coordinator = coordinator.config_entry.runtime_data.app_coordinator
    app_coordinator.data = app
    app_coordinator.last_update_success = True
    app_coordinator.async_execute = AsyncMock()
    return coordinator


async def _sent(coordinator: MagicMock) -> MagicMock:
    execute = coordinator.config_entry.runtime_data.app_coordinator.async_execute
    app = MagicMock()
    execute.call_args.args[0](app)
    return app


@pytest.mark.parametrize(
    ("cls", "service", "method", "key"),
    [
        (TpLinkDecoDecoRebootButton, "mesh", "reboot", "reboot"),
        (TpLinkDecoDecoWpsButton, "wireless", "start_wps", "wps"),
    ],
)
async def test_node_buttons_target_their_deco(
    cls: type, service: str, method: str, key: str
) -> None:
    """Reboot and WPS act on the pressed Deco only."""
    coordinator = _coordinator()
    button = cls(coordinator, SATELLITE)
    assert button.unique_id == f"{SATELLITE.mac}_{key}"
    assert button.available is True
    await button.async_press()
    getattr(getattr(await _sent(coordinator), service), method).assert_called_once_with(
        ["BBBB"]
    )


async def test_node_button_unavailable_without_app_data() -> None:
    """Without the app data the Deco's id is unknown, so the button is unavailable."""
    button = TpLinkDecoDecoRebootButton(_coordinator(None), SATELLITE)
    assert button.available is False


async def test_node_button_unavailable_when_deco_unknown() -> None:
    """A Deco missing from the app's list cannot be targeted."""
    button = TpLinkDecoDecoRebootButton(
        _coordinator(TpLinkDecoAppSnapshot(devices=(MASTER,))), SATELLITE
    )
    assert button.available is False


async def test_firmware_per_deco() -> None:
    """Each Deco shows the firmware pending for its own model."""
    coordinator = _coordinator()
    satellite = TpLinkDecoDecoFirmwareUpdate(coordinator, SATELLITE)
    master = TpLinkDecoDecoFirmwareUpdate(coordinator, MASTER)
    assert satellite.installed_version == "1.4.0 Build 1"
    assert satellite.latest_version == "1.5.0 Build 2"
    assert satellite.release_summary == "Fixes"
    assert master.latest_version == master.installed_version
    assert master.release_summary is None
    await satellite.async_install(None, backup=False)
    (await _sent(coordinator)).firmware.start_firmware_upgrade.assert_called_once_with()


def test_node_clients_sensor_counts_its_clients() -> None:
    """Each Deco counts the clients attached to it."""
    coordinator = _coordinator()
    assert TpLinkDecoDecoNodeClientsSensor(coordinator, SATELLITE).native_value == 2
    assert TpLinkDecoDecoNodeClientsSensor(coordinator, MASTER).native_value == 0
    assert (
        TpLinkDecoDecoNodeClientsSensor(
            _coordinator(TpLinkDecoAppSnapshot()), MASTER
        ).native_value
        is None
    )


def test_client_deco_and_signal_sensors() -> None:
    """A client shows the Deco it uses and its signal."""
    coordinator = _coordinator()
    deco = TpLinkDecoClientDecoSensor(coordinator, PHONE)
    assert deco.native_value == "Office"
    assert deco.extra_state_attributes == {"band": "band5", "deco_mac": SATELLITE.mac}
    assert deco.unique_id == f"{PHONE.mac}_deco"
    signal = TpLinkDecoClientSignalSensor(coordinator, PHONE)
    assert signal.native_value == -61
    unknown = make_client(mac="AA:BB:CC:DD:EE:09")
    assert TpLinkDecoClientDecoSensor(coordinator, unknown).native_value is None
    assert TpLinkDecoClientDecoSensor(coordinator, unknown).extra_state_attributes == {}
    assert TpLinkDecoClientSignalSensor(coordinator, unknown).native_value is None


async def test_preferred_deco_select() -> None:
    """The select lists the Decos, shows the pinned one and pins the chosen one."""
    coordinator = _coordinator()
    phone = TpLinkDecoClientPreferredDecoSelect(coordinator, PHONE)
    laptop = TpLinkDecoClientPreferredDecoSelect(coordinator, LAPTOP)
    assert phone.options == ["auto", "Living Room", "Office"]
    assert phone.current_option == "Office"
    assert laptop.current_option == "auto"
    await laptop.async_select_option("Living Room")
    (await _sent(coordinator)).clients.set_preferred_deco.assert_called_once_with(
        LAPTOP.mac, "AAAA"
    )
    await phone.async_select_option("auto")
    (await _sent(coordinator)).clients.set_preferred_deco.assert_called_once_with(
        PHONE.mac, None
    )


def test_preferred_deco_select_names_twins_apart() -> None:
    """Two Decos with the same name get their MAC appended."""
    twin = make_node(mac="11:22:33:44:55:88", device_id="CCCC", nickname="Living Room")
    coordinator = _coordinator(
        TpLinkDecoAppSnapshot(devices=(MASTER, twin), client_links=())
    )
    select = TpLinkDecoClientPreferredDecoSelect(coordinator, PHONE)
    assert select.options == [
        "auto",
        f"Living Room ({MASTER.mac})",
        f"Living Room ({twin.mac})",
    ]
    assert select.current_option is None
    assert TpLinkDecoClientPreferredDecoSelect(_coordinator(None), PHONE).options == [
        "auto"
    ]
    assert (
        TpLinkDecoClientPreferredDecoSelect(_coordinator(None), PHONE).available
        is False
    )
