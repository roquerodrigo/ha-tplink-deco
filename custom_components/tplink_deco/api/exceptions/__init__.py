"""Exception classes for the tplink_deco API client."""

from .api_client_authentication_error import TpLinkDecoApiClientAuthenticationError
from .api_client_communication_error import TpLinkDecoApiClientCommunicationError
from .api_client_error import TpLinkDecoApiClientError
from .api_client_response_error import TpLinkDecoApiClientResponseError

__all__ = [
    "TpLinkDecoApiClientAuthenticationError",
    "TpLinkDecoApiClientCommunicationError",
    "TpLinkDecoApiClientError",
    "TpLinkDecoApiClientResponseError",
]
