"""Creation of the entities of the clients and nodes a poll brings."""

from typing import TYPE_CHECKING

from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er

from ..const import DOMAIN, LOGGER
from ..devices import find_device

if TYPE_CHECKING:
    from collections.abc import Iterator

    from homeassistant.const import Platform
    from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

    from ..models import TpLinkDecoConfigEntry, TpLinkDecoSnapshot
    from .client_app_entity import TpLinkDecoClientAppEntity
    from .client_entity import TpLinkDecoClientEntity
    from .deco_app_entity import TpLinkDecoDecoAppEntity
    from .deco_entity import TpLinkDecoDecoEntity
    from .setting_entity import TpLinkDecoSettingEntity


class TpLinkDecoEntityAdder:
    """
    Add the entities of the clients that are connected and of the nodes.

    The entities stay while a client is offline, so its return adds nothing. They
    go away with its device, which the user can delete while it is offline, or
    with the node it is nested under. Only the entity registry knows, so it is
    asked on every poll. The device registry cannot tell, because by then another
    platform may have registered the device again.

    The router lists clients long after they leave. One that is offline gets
    entities only when it has a device, or one the user removed would come back
    on every restart.

    With a TP-Link ID there are also the entities that need the app. The main node
    gets the settings its model offers, which the first poll of the app tells.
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
        client_app_entities: tuple[type[TpLinkDecoClientAppEntity], ...] = (),
        node_app_entities: tuple[type[TpLinkDecoDecoAppEntity], ...] = (),
        setting_entities: tuple[type[TpLinkDecoSettingEntity], ...] = (),
    ) -> None:
        """Take the entities one platform has for each client and node."""
        self._entry = entry
        self._coordinator = entry.runtime_data.coordinator
        self._app_coordinator = entry.runtime_data.app_coordinator
        self._platform = platform
        self._async_add_entities = async_add_entities
        self._client_entities = client_entities
        self._node_entities = node_entities
        self._master_entities = master_entities
        self._client_app_entities = client_app_entities
        self._node_app_entities = node_app_entities
        self._setting_entities = setting_entities
        self._registry = er.async_get(self._coordinator.hass)
        # Whether Home Assistant took each entity, by unique id.
        self._registered: dict[str, bool] = {}

    @callback
    def async_start(self) -> None:
        """Add what is listed now, and from now on what each poll brings."""
        self._async_add()
        self._entry.async_on_unload(
            self._coordinator.async_add_listener(self._async_add)
        )
        if self._app_coordinator is not None:
            self._entry.async_on_unload(
                self._app_coordinator.async_add_listener(self._async_add)
            )

    @callback
    def _async_add(self) -> None:
        """Add the entities that are missing, whoever is their owner."""
        missing = [
            entity
            for entity in self._build_entities(self._coordinator.data)
            if self._is_missing(str(entity.unique_id))
        ]
        if not missing:
            return
        LOGGER.debug("Adding %d entities of %s", len(missing), self._platform)
        self._async_add_entities(missing)
        for entity in missing:
            unique_id = str(entity.unique_id)
            self._registered[unique_id] = self._is_registered(unique_id)

    def _build_entities(
        self, snapshot: TpLinkDecoSnapshot
    ) -> Iterator[
        TpLinkDecoClientEntity | TpLinkDecoDecoEntity | TpLinkDecoSettingEntity
    ]:
        """
        Return what the mesh should have.

        The nodes come first: one that the router also lists as a client shares two
        unique ids with it, and only the first entity of each is added.
        """
        for mac, node in snapshot.nodes.items():
            for deco_class in self._node_entities:
                yield deco_class(self._coordinator, mac)
            if node.is_master:
                for deco_class in self._master_entities:
                    yield deco_class(self._coordinator, mac)
                yield from self._build_settings(mac)
            if self._app_coordinator is not None:
                for node_class in self._node_app_entities:
                    yield node_class(self._coordinator, self._app_coordinator, mac)
        for mac, client in snapshot.clients.items():
            if client.is_online or self._has_device(mac):
                for client_class in self._client_entities:
                    yield client_class(self._coordinator, mac)
                if self._app_coordinator is not None:
                    for app_class in self._client_app_entities:
                        yield app_class(self._coordinator, self._app_coordinator, mac)

    def _build_settings(self, mac: str) -> Iterator[TpLinkDecoSettingEntity]:
        """Return the settings the model offers, none without a TP-Link ID."""
        if self._app_coordinator is None:
            return
        for setting_class in self._setting_entities:
            if setting_class.is_offered(self._app_coordinator.data):
                yield setting_class(self._app_coordinator, mac)

    def _is_missing(self, unique_id: str) -> bool:
        """
        Tell whether to add an entity, which is new or was there and is gone.

        Asking takes note of it, so the same unique id is added once. One that Home
        Assistant refused is not tried again, or it would log it on every poll.
        """
        was_registered = self._registered.get(unique_id)
        is_registered = self._is_registered(unique_id)
        self._registered[unique_id] = was_registered is not None and is_registered
        return was_registered is None or (was_registered and not is_registered)

    def _is_registered(self, unique_id: str) -> bool:
        return (
            self._registry.async_get_entity_id(self._platform, DOMAIN, unique_id)
            is not None
        )

    def _has_device(self, mac: str) -> bool:
        return (
            find_device(self._coordinator.hass, self._entry.entry_id, mac) is not None
        )
