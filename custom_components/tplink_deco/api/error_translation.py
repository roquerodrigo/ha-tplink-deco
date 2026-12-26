"""Translation of the errors of the library."""

from tplink_deco_api import ApiError, AuthenticationError, DecoError, TransportError

from .exceptions import (
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
)


def translate_error(
    exception: DecoError | OSError | ValueError, timeout: float
) -> TpLinkDecoApiClientError:
    """Return the error of this integration for one of the library."""
    if isinstance(exception, AuthenticationError):
        return TpLinkDecoApiClientAuthenticationError(
            "Failed to authenticate with the router: invalid credentials"
        )
    if isinstance(exception, TimeoutError):
        return TpLinkDecoApiClientCommunicationError(
            f"Failed to reach the router: no response within {timeout:g}s"
        )
    if isinstance(exception, TransportError | ApiError | OSError):
        return TpLinkDecoApiClientCommunicationError(
            f"Failed to communicate with the router: {exception}"
        )
    return TpLinkDecoApiClientError(f"Failed to query the router: {exception}")
