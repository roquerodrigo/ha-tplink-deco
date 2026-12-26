"""Creation of the entities of the clients and nodes a poll brings."""

from typing import TYPE_CHECKING

from homeassistant.core import callback

from ..const import LOGGER
from ..devices import find_device

if TYPE_CHECKING:
    from homeassistant.const import Platform
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import TpLinkDecoConfigEntry, TpLinkDecoSnapshot
    from .client_entity import TpLinkDecoClientEntity
    from .deco_entity import TpLinkDecoDecoEntity


class TpLinkDecoEntityAdder:
    """
    Add the entities of the clients that are connected and of the nodes.

    The entities stay while a client is offline, so its return adds nothing.

    The router lists clients long after they leave. One that is offline gets
    entities only when it has a device, or one the user removed would come back
    on every restart.
    """

    def __init__(  # noqa: PLR0913 -- a platform names what it has for each kind of device
        self,
        entry: TpLinkDecoConfigEntry,
        platform: Platform,
        async_add_entities: AddConfigEntryEntitiesCallback,
        *,
        client_entities: tuple[type[TpLinkDecoClientEntity], ...] = (),
        node_entities: tuple[type[TpLinkDecoDecoEntity], ...] = (),
        master_entities: tuple[type[TpLinkDecoDecoEntity], ...] = (),
    ) -> None:
        """Take the entities one platform has for each client and node."""
        self._entry = entry
        self._coordinator = entry.runtime_data.coordinator
        self._platform = platform
        self._async_add_entities = async_add_entities
        self._client_entities = client_entities
        self._node_entities = node_entities
        self._master_entities = master_entities
        self._known_clients: set[str] = set()
        self._known_nodes: set[str] = set()

    @callback
    def async_start(self) -> None:
        """Add what is listed now, and from now on what each poll brings."""
        self._async_add()
        self._entry.async_on_unload(
            self._coordinator.async_add_listener(self._async_add)
        )

    @callback
    def _async_add(self) -> None:
        """Add the entities of the clients and nodes that appeared."""
        snapshot = self._coordinator.data
        entities = [
            *self._build_client_entities(snapshot),
            *self._build_node_entities(snapshot),
        ]
        if entities:
            LOGGER.debug("Adding %d entities of %s", len(entities), self._platform)
            self._async_add_entities(entities)

    def _build_client_entities(
        self, snapshot: TpLinkDecoSnapshot
    ) -> list[TpLinkDecoClientEntity | TpLinkDecoDecoEntity]:
        wanted = [
            mac
            for mac, client in snapshot.clients.items()
            if (
                mac not in self._known_clients
                if self._has_device(mac)
                else client.is_online
            )
        ]
        self._known_clients.update(wanted)
        return [
            entity_class(self._coordinator, mac)
            for mac in wanted
            for entity_class in self._client_entities
        ]

    def _build_node_entities(
        self, snapshot: TpLinkDecoSnapshot
    ) -> list[TpLinkDecoDecoEntity]:
        appeared = [
            node for mac, node in snapshot.nodes.items() if mac not in self._known_nodes
        ]
        self._known_nodes.update(snapshot.nodes)
        return [
            entity_class(self._coordinator, node.mac)
            for node in appeared
            for entity_class in (
                *self._node_entities,
                *(self._master_entities if node.is_master else ()),
            )
        ]

    def _has_device(self, mac: str) -> bool:
        return (
            find_device(self._coordinator.hass, self._entry.entry_id, mac) is not None
        )
