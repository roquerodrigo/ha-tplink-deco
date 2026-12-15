"""Adds the entities backed by the Deco app protocol as the router reports them."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .const import LOGGER

if TYPE_CHECKING:
    from homeassistant.helpers.entity_platform import AddEntitiesCallback

    from .api import TpLinkDecoAppSnapshot
    from .data import TpLinkDecoConfigEntry
    from .device import TpLinkDecoAppDevice

_MASTER_ROLE = "master"


class TpLinkDecoAppEntityRegistration:
    """
    Creates each app entity once the router has reported its setting.

    Models differ in what they offer, and a setting may only appear after a
    later poll, so the check runs on every coordinator update.
    """

    def __init__(
        self,
        entry: TpLinkDecoConfigEntry,
        async_add_entities: AddEntitiesCallback,
        candidates: tuple[type[TpLinkDecoAppDevice], ...],
    ) -> None:
        """Remember the entry, the platform callback and the entity classes."""
        self._entry = entry
        self._async_add_entities = async_add_entities
        self._candidates = candidates
        self._added: set[type[TpLinkDecoAppDevice]] = set()

    def register(self) -> None:
        """Add the supported entities now and whenever the settings change."""
        app_coordinator = self._entry.runtime_data.app_coordinator
        node_mac = self._master_mac()
        if app_coordinator is None or node_mac is None:
            return

        def add_supported() -> None:
            snapshot: TpLinkDecoAppSnapshot | None = app_coordinator.data
            if snapshot is None:
                return
            new = [
                candidate
                for candidate in self._candidates
                if candidate not in self._added and candidate.is_supported(snapshot)
            ]
            if not new:
                return
            self._added.update(new)
            LOGGER.debug("Adding %d app entities", len(new))
            self._async_add_entities(
                candidate(app_coordinator, node_mac) for candidate in new
            )

        add_supported()
        self._entry.async_on_unload(app_coordinator.async_add_listener(add_supported))

    def _master_mac(self) -> str | None:
        """Return the MAC of the main Deco, where mesh-wide settings live."""
        snapshot = self._entry.runtime_data.coordinator.data
        nodes = snapshot.nodes if snapshot else []
        master = next((node for node in nodes if node.role == _MASTER_ROLE), None)
        if master is None and nodes:
            master = nodes[0]
        return master.mac if master else None
