"""Base entities for tplink_deco."""

from .client_entity import TpLinkDecoClientEntity
from .deco_entity import TpLinkDecoDecoEntity
from .entity_adder import TpLinkDecoEntityAdder

__all__ = ["TpLinkDecoClientEntity", "TpLinkDecoDecoEntity", "TpLinkDecoEntityAdder"]
