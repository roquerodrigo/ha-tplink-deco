"""Communication error raised by the API client."""

from .api_client_error import TpLinkDecoApiClientError


class TpLinkDecoApiClientCommunicationError(TpLinkDecoApiClientError):
    """Exception to indicate that the router was not reached."""
