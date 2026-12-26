"""Authentication error raised by the API client."""

from .api_client_error import TpLinkDecoApiClientError


class TpLinkDecoApiClientAuthenticationError(TpLinkDecoApiClientError):
    """Exception to indicate an authentication error."""
