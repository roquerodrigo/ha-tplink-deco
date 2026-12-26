"""Response error raised by the API client."""

from .api_client_error import TpLinkDecoApiClientError


class TpLinkDecoApiClientResponseError(TpLinkDecoApiClientError):
    """Exception to indicate that the router answered with an error."""
