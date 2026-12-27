"""Snapshot of the settings the Deco app manages."""

from dataclasses import dataclass
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

    from tplink_deco_api import (
        AutoUpdate,
        BandChannelWidth,
        ClientLink,
        Device,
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


@dataclass(frozen=True, slots=True)
class TpLinkDecoAppSnapshot:
    """
    What one session read, with ``None`` for what the model does not offer.

    The settings are the frozen values of the library, which already are clean:
    copying each into a model of our own would only repeat them.
    """

    led: LedSettings | None = None
    eco_mode: EcoMode | None = None
    wifi_schedule: WifiSchedule | None = None
    beamforming: bool | None = None
    ofdma: OfdmaSettings | None = None
    client_isolation: bool | None = None
    coverage_type: str | None = None
    channel_widths: Mapping[str, BandChannelWidth] | None = None
    network_quality: NetworkQuality | None = None
    firmware_updates: tuple[FirmwareUpdate, ...] | None = None
    auto_update: AutoUpdate | None = None
    reboot_schedule: RebootSchedule | None = None
    qos: QosSettings | None = None
    antivirus: bool | None = None
    protection: ProtectionSettings | None = None
    upnp: bool | None = None
    sip_alg: bool | None = None
    smart_dhcp: bool | None = None
    devices: tuple[Device, ...] | None = None
    client_links: tuple[ClientLink, ...] | None = None
    iot_network: IotNetwork | None = None
