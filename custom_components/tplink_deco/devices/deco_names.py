"""Names of the nodes, as the app lists them."""

from collections import Counter
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from tplink_deco_api import Device


def name_decos(devices: Iterable[Device]) -> Mapping[str, str]:
    """
    Return the name of each node by its device id.

    Nodes with the same name carry their MAC address, or nobody could choose
    between them.
    """
    names = {
        device: device.custom_nickname or device.nickname or device.device_model
        for device in devices
    }
    uses = Counter(names.values())
    return {
        device.device_id: name if uses[name] == 1 else f"{name} ({device.mac})"
        for device, name in names.items()
    }
