"""Switch for whether a client may roam between Deco nodes."""

from __future__ import annotations

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import EntityCategory

from custom_components.tplink_deco.device import TpLinkDecoClientAppDevice


class TpLinkDecoClientMeshSwitch(TpLinkDecoClientAppDevice, SwitchEntity):
    """
    Lets the client roam between Decos, or keeps it on the one it joined.

    The state comes from the web API's client list; the change goes through
    the app protocol, as the app sends it.
    """

    entity_description = SwitchEntityDescription(
        key="client_mesh",
        translation_key="client_mesh",
        entity_category=EntityCategory.CONFIG,
        icon="mdi:access-point-network",
    )

    @property
    def unique_id(self) -> str:
        """Return the unique entity ID."""
        return f"{self._client_mac}_client_mesh"

    @property
    def is_on(self) -> bool | None:
        """Return whether the client may roam between Decos."""
        client = self.client
        return client.client_mesh if client else None

    async def async_turn_on(self, **_kwargs: object) -> None:
        """Let the client roam."""
        mac = self._client_mac
        await self.async_execute(
            lambda app: app.clients.set_client_mesh(mac, enabled=True)
        )

    async def async_turn_off(self, **_kwargs: object) -> None:
        """Keep the client on its Deco."""
        mac = self._client_mac
        await self.async_execute(
            lambda app: app.clients.set_client_mesh(mac, enabled=False)
        )
