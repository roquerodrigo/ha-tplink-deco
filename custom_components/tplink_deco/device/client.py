"""Base device for TP-Link Deco clients."""

from __future__ import annotations

from typing import TYPE_CHECKING

from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import (
    CONNECTION_NETWORK_MAC,
    ChildDeviceInfo,
    DeviceInfo,
)
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from custom_components.tplink_deco.const import (
    ATTRIBUTION,
    CONF_LINK_CLIENTS_BY_MAC,
    DEFAULT_LINK_CLIENTS_BY_MAC,
    DOMAIN,
)
from custom_components.tplink_deco.coordinator import TpLinkDecoDataUpdateCoordinator

if TYPE_CHECKING:
    from tplink_deco_api import ClientDevice

    from custom_components.tplink_deco.api import TpLinkDecoSnapshot


class TpLinkDecoClientDevice(CoordinatorEntity[TpLinkDecoDataUpdateCoordinator]):
    """Device representing a client connected to the TP-Link Deco network."""

    _attr_attribution = ATTRIBUTION
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: TpLinkDecoDataUpdateCoordinator,
        client: ClientDevice,
    ) -> None:
        """Initialize the client device with the coordinator and client."""
        super().__init__(coordinator)
        self._client_mac = client.mac

    @property
    def device_info(self) -> ChildDeviceInfo | DeviceInfo | None:
        """
        Return this client as a child device of the master Deco node.

        With linking by MAC address on, the client is a main device that
        carries its MAC address instead, so Home Assistant links it to the
        devices other integrations register for the same hardware; it then
        hangs from the node it is connected to through ``via_device_id``.
        """
        name = self.client.name if self.client else None
        identifiers = {(DOMAIN, self._client_mac)}
        if self._link_by_mac:
            info = DeviceInfo(
                connections={(CONNECTION_NETWORK_MAC, self._client_mac)},
                identifiers=identifiers,
                name=name,
            )
            if (via_device_id := self._via_device_id) is not None:
                info.via_device_id = via_device_id
            return info
        parent_device_id = self._parent_device_id
        if parent_device_id is None:
            return DeviceInfo(identifiers=identifiers, name=name)
        return ChildDeviceInfo(
            identifiers=identifiers,
            parent_device_id=parent_device_id,
            name=name,
        )

    @property
    def _parent_device_id(self) -> str | None:
        """
        Return the registry id of the device this client nests under.

        The device registry refuses to reparent a child device, so a client
        stays under the node it was first nested under when the mesh elects
        another master.
        """
        registry = dr.async_get(self.hass)
        entry_id = self.coordinator.config_entry.entry_id
        child = registry.async_get_child_device_by_identifier(
            (DOMAIN, self._client_mac),
            entry_id,
        )
        if child is not None:
            return child.parent_device_id
        return self._master_device_id

    @property
    def _via_device_id(self) -> str | None:
        """
        Return the registry id of the node this client hangs from.

        The node of each client is only known some seconds after setup, so a
        registered client keeps the one it was last seen on until then.
        """
        if self._is_node:
            return None
        registry = dr.async_get(self.hass)
        entry = self.coordinator.config_entry
        node_mac = entry.runtime_data.client_node_coordinator.data.get(self._client_mac)
        if node_mac is not None:
            node = registry.async_get_device_by_identifier(
                (DOMAIN, node_mac), entry.entry_id
            )
            if node is not None:
                return node.id
        device = registry.async_get_device_by_identifier(
            (DOMAIN, self._client_mac), entry.entry_id
        )
        if device is not None and device.via_device_id is not None:
            return device.via_device_id
        return self._master_device_id

    @property
    def _is_node(self) -> bool:
        """Return whether the router also reports this client as a mesh node."""
        snapshot: TpLinkDecoSnapshot | None = self.coordinator.data
        return snapshot is not None and any(
            node.mac == self._client_mac for node in snapshot.nodes
        )

    @property
    def _master_device_id(self) -> str | None:
        """Return the registry id of the master node, unless this is a node."""
        snapshot: TpLinkDecoSnapshot | None = self.coordinator.data
        if snapshot is None or self._is_node:
            return None
        master = next((n for n in snapshot.nodes if n.role == "master"), None)
        if master is None:
            return None
        device = dr.async_get(self.hass).async_get_device_by_identifier(
            (DOMAIN, master.mac),
            self.coordinator.config_entry.entry_id,
        )
        return device.id if device else None

    @property
    def _link_by_mac(self) -> bool:
        """Return whether clients are linked to other devices by MAC address."""
        data = self.coordinator.config_entry.data
        return bool(data.get(CONF_LINK_CLIENTS_BY_MAC, DEFAULT_LINK_CLIENTS_BY_MAC))

    @property
    def available(self) -> bool:
        """Return whether the entity is available."""
        return super().available and self.client is not None

    @property
    def client(self) -> ClientDevice | None:
        """Return the current client from the (grace-augmented) snapshot."""
        snapshot: TpLinkDecoSnapshot | None = self.coordinator.data
        if snapshot is None:
            return None
        return next((c for c in snapshot.clients if c.mac == self._client_mac), None)
