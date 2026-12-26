"""Translation of the errors of the library."""

from urllib.error import URLError

from tplink_deco_api import ApiError, AuthenticationError, DecoError, TransportError

from .exceptions import (
    TpLinkDecoApiClientAuthenticationError,
    TpLinkDecoApiClientCommunicationError,
    TpLinkDecoApiClientError,
    TpLinkDecoApiClientResponseError,
)


def translate_error(
    exception: DecoError | OSError | ValueError, timeout: float
) -> TpLinkDecoApiClientError:
    """
    Return the error of this integration for one of the library.

    The library quotes the address of the request, which carries the token of the
    session. So its messages are never repeated: the ones here are built from the
    kind of the failure and the status. Whoever raises the result does it
    ``from None``, or the traceback would print the original.
    """
    if isinstance(exception, AuthenticationError):
        return TpLinkDecoApiClientAuthenticationError(
            "Failed to authenticate with the router: invalid credentials"
        )
    if isinstance(exception, ApiError):
        return TpLinkDecoApiClientResponseError(
            f"Failed to query the router: error code {exception.error_code}"
        )
    if isinstance(exception, TransportError) and exception.status_code is not None:
        return TpLinkDecoApiClientResponseError(
            f"Failed to query the router: HTTP {exception.status_code}"
        )
    if isinstance(exception, TransportError | OSError):
        return TpLinkDecoApiClientCommunicationError(
            f"Failed to reach the router: {_describe_cause(exception, timeout)}"
        )
    return TpLinkDecoApiClientError(
        f"Failed to read the answer of the router: {type(exception).__name__}"
    )


def _describe_cause(exception: TransportError | OSError, timeout: float) -> str:
    cause = exception.__cause__ or exception
    reason = cause.reason if isinstance(cause, URLError) else cause
    if isinstance(reason, TimeoutError):
        return f"no response within {timeout:g} s"
    if isinstance(reason, OSError) and reason.strerror:
        return reason.strerror
    return type(reason).__name__
