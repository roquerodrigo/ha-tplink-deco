"""Base entities for tplink_deco."""

from .client_entity import TpLinkDecoClientEntity
from .deco_entity import TpLinkDecoDecoEntity
from .entity_adder import TpLinkDecoEntityAdder
from .setting_entity import TpLinkDecoSettingEntity

__all__ = [
    "TpLinkDecoClientEntity",
    "TpLinkDecoDecoEntity",
    "TpLinkDecoEntityAdder",
    "TpLinkDecoSettingEntity",
]
