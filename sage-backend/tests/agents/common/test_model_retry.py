import httpx
from google.genai.errors import ClientError, ServerError

from agents.common.model_retry import is_transient_provider_error

_DEADLINE_JSON = {"error": {"message": "Deadline expired", "status": "DEADLINE_EXCEEDED"}}
_RATE_LIMIT_JSON = {"error": {"message": "Quota exceeded", "status": "RESOURCE_EXHAUSTED"}}
_BAD_KEY_JSON = {"error": {"message": "API key not valid", "status": "INVALID_ARGUMENT"}}

_HTTP_GATEWAY_TIMEOUT = 504
_HTTP_RATE_LIMIT = 429
_HTTP_BAD_REQUEST = 400


class TestIsTransientProviderError:
    def test_server_5xx_is_transient(self) -> None:
        exc = ServerError(_HTTP_GATEWAY_TIMEOUT, _DEADLINE_JSON)

        assert is_transient_provider_error(exc)

    def test_rate_limit_429_is_transient(self) -> None:
        exc = ClientError(_HTTP_RATE_LIMIT, _RATE_LIMIT_JSON)

        assert is_transient_provider_error(exc)

    def test_client_4xx_is_not_transient(self) -> None:
        exc = ClientError(_HTTP_BAD_REQUEST, _BAD_KEY_JSON)

        assert not is_transient_provider_error(exc)

    def test_transport_error_is_transient(self) -> None:
        assert is_transient_provider_error(httpx.ConnectError("connection refused"))

    def test_wrapped_server_error_is_detected_via_cause(self) -> None:
        wrapper = RuntimeError("model call failed")
        wrapper.__cause__ = ServerError(_HTTP_GATEWAY_TIMEOUT, _DEADLINE_JSON)

        assert is_transient_provider_error(wrapper)

    def test_plain_exception_is_not_transient(self) -> None:
        assert not is_transient_provider_error(ValueError("bad input"))
