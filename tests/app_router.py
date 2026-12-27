"""Stand-in for the protocol of the Deco app, at the edge of the library."""

from contextlib import contextmanager
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, create_autospec, patch

from tplink_deco_api import (
    ApiError,
    AutoUpdate,
    BandChannelWidth,
    ClientLink,
    EcoMode,
    FirmwareUpdate,
    IotNetwork,
    LedSettings,
    NetworkQuality,
    OfdmaSettings,
    ProtectionSettings,
    QosSettings,
    RebootSchedule,
    WifiSchedule,
)
from tplink_deco_api.services.client_access_service import ClientAccessService
from tplink_deco_api.services.eco_service import EcoService
from tplink_deco_api.services.firmware_service import FirmwareService
from tplink_deco_api.services.homeshield_service import HomeShieldService
from tplink_deco_api.services.mesh_service import MeshService
from tplink_deco_api.services.network_optimization_service import (
    NetworkOptimizationService,
)
from tplink_deco_api.services.qos_service import QosService
from tplink_deco_api.services.router_service import RouterService
from tplink_deco_api.services.wireless_feature_service import WirelessFeatureService

from .factories import make_node
from .router import MASTER_MAC, PHONE_MAC, PRINTER_MAC, SATELLITE_MAC

if TYPE_CHECKING:
    from collections.abc import Generator

APP_EMAIL = "owner@example.com"
APP_PASSWORD = "test-app-password"
APP_LOGIN = {"app_email": APP_EMAIL, "app_password": APP_PASSWORD}

MASTER_ID = "MASTER-ID"
SATELLITE_ID = "SATELLITE-ID"
NOT_OFFERED = ApiError(-3222)

SERVICES = {
    "clients": ClientAccessService,
    "eco": EcoService,
    "firmware": FirmwareService,
    "homeshield": HomeShieldService,
    "mesh": MeshService,
    "optimization": NetworkOptimizationService,
    "qos": QosService,
    "router": RouterService,
    "wireless": WirelessFeatureService,
}


def make_width(band: str, bandwidth: int, channel: int) -> BandChannelWidth:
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


def make_firmware(
    model: str, version: str, device_ids: tuple[str, ...], *, is_pending: bool = True
) -> FirmwareUpdate:
    return FirmwareUpdate(
        device_model=model,
        name=model,
        version=version,
        hw_id="",
        oem_id="",
        need_to_upgrade=is_pending,
        need_force_upgrade=False,
        need_to_download=False,
        release_date="",
        release_note="Fixes" if is_pending else "",
        file_size=0,
        device_ids=device_ids,
    )


def make_link(
    mac: str, device_id: str, preferred: str | None = None, band: str | None = "band5"
) -> ClientLink:
    return ClientLink(
        mac=mac,
        device_id=device_id,
        band=band,
        signal_strength=-61 if band else None,
        signal_level=3 if band else None,
        preferred_device_id=preferred,
    )


def _answers() -> dict[str, object]:
    """What a model that offers everything answers to each read."""
    return {
        "eco.get_led": LedSettings(
            enabled=True, night_mode=False, night_start=0, night_end=0
        ),
        "eco.get_eco_mode": EcoMode(
            enabled=True,
            configured=True,
            power_type="normal_power",
            schedule_mode="all_day",
            start=0,
            end=0,
            eco_mode_minutes=0,
            led_control_minutes=0,
            wifi_schedule_minutes=0,
        ),
        "eco.get_wifi_schedule": WifiSchedule(
            enabled=False, configured=True, start=0, end=420, include_band2_4=False
        ),
        "wireless.get_beamforming": True,
        "wireless.get_ofdma": OfdmaSettings(enabled=False, mode="ofdma_mumimo"),
        "wireless.get_client_isolation": False,
        "wireless.get_coverage_type": "auto",
        "wireless.get_channel_widths": {
            "band2_4": make_width("band2_4", 40, 10),
            "band5": make_width("band5", 80, 48),
        },
        "wireless.get_iot_network": IotNetwork(
            band2_4=True, band5=False, band5_2=None, band6=None
        ),
        "optimization.get_network_quality": NetworkQuality(
            state="idle", checks={"channel_quality": "optimizable"}
        ),
        "firmware.get_firmware_updates": (
            make_firmware("X20", "1.5.10", (MASTER_ID,), is_pending=False),
            make_firmware("X1500", "1.6.0", (SATELLITE_ID,)),
        ),
        "firmware.get_auto_update": AutoUpdate(enabled=True, start=120, end=240),
        "firmware.get_reboot_schedule": RebootSchedule(
            enabled=False, mode="every_week", time=240, day=5
        ),
        "qos.get_qos": QosSettings(mode="fair", priorities={}),
        "homeshield.get_antivirus": False,
        "homeshield.get_protection": ProtectionSettings(
            web_protection=True, iot_protection=False, intrusion_prevention=True
        ),
        "router.get_upnp": True,
        "router.get_sip_alg": False,
        "router.get_smart_dhcp": True,
        "mesh.get_devices": (
            make_node(mac=MASTER_MAC, device_id=MASTER_ID, nickname="Deco 1"),
            make_node(
                mac=SATELLITE_MAC,
                role="slave",
                device_id=SATELLITE_ID,
                device_model="X1500",
                nickname="custom",
                custom_nickname="Deco 2",
            ),
        ),
        "clients.get_client_links": (
            make_link(PHONE_MAC, SATELLITE_ID, preferred=SATELLITE_ID),
            make_link(PRINTER_MAC, MASTER_ID, band=None),
        ),
    }


class FakeAppRouter:
    """Router that answers the Deco app, whose services check how they are called."""

    def __init__(self) -> None:
        self.answers = _answers()
        self.login_failure: Exception | None = None
        self.logins: list[tuple[str, str, str, float]] = []
        self.sessions = 0
        self.most_sessions_at_once = 0
        self.app = MagicMock(spec_set=[*SERVICES, "__enter__", "__exit__"])
        self.app.__enter__.side_effect = self._open
        self.app.__exit__.side_effect = self._close
        for name, service in SERVICES.items():
            setattr(self.app, name, create_autospec(service, instance=True))
        for name in self.answers:
            service_name, method = name.split(".")
            read = getattr(getattr(self.app, service_name), method)
            read.side_effect = lambda name=name: self._read(name)

    @contextmanager
    def on_the_network(self) -> Generator[None]:
        with patch(
            "custom_components.tplink_deco.api.app_client.DecoAppClient", self._connect
        ):
            yield

    def withdraw(self, *names: str) -> None:
        """Answer like a model that does not offer these settings."""
        for name in names or tuple(self.answers):
            self.answers[name] = NOT_OFFERED

    def _connect(
        self, host: str, email: str, password: str, *, timeout: float
    ) -> MagicMock:
        self.logins.append((host, email, password, timeout))
        return self.app

    def _open(self) -> MagicMock:
        if self.login_failure:
            raise self.login_failure
        self.sessions += 1
        self.most_sessions_at_once = max(self.most_sessions_at_once, self.sessions)
        return self.app

    def _close(self, *_error: object) -> None:
        self.sessions -= 1

    def _read(self, name: str) -> object:
        assert self.sessions, "read outside a session"
        answer = self.answers[name]
        if isinstance(answer, Exception):
            raise answer
        return answer
