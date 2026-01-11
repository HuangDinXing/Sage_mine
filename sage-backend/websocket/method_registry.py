"""JSON-RPC method registry and invocation helpers."""

import asyncio
import inspect
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import wraps
from typing import Any

from pydantic import ValidationError

from utils.logging_config import get_logger

from .context import RPCContext
from .exceptions import InvalidJSONRPCError, JSONRPCError, MethodNotFoundError

logger = get_logger(__name__)


@dataclass
class RPCMethodInfo:
    """Minimal metadata for a registered RPC method."""

    name: str
    func: Callable[..., Any]
    signature: inspect.Signature = field(init=False)

    def __post_init__(self) -> None:
        self.signature = inspect.signature(self.func)

    @property
    def handler(self) -> Callable[..., Any]:
        """Alias for the callable handler."""
        return self.func


def _map_validation_error(
    full_name: str,
    e: ValidationError,
    kind: str,
) -> InvalidJSONRPCError:
    """Map a pydantic ValidationError into an InvalidJSONRPCError.

    `kind` is either "params" or "response" and is included in the
    `data` payload of the returned error for better diagnostics.
    """
    logger.warning(
        "rpc_validation_error", method=full_name, validation_kind=kind, error=str(e),
    )
    msg = f"{kind.capitalize()} validation failed: {e}"
    code = (
        JSONRPCError.INVALID_PARAMS if kind == "params" else JSONRPCError.INTERNAL_ERROR
    )
    return InvalidJSONRPCError(
        msg,
        code=code,
        data={"validation": kind, "errors": e.errors()},
    )


async def _run_callable(func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    """Run a callable; synchronous functions are executed in a thread."""
    if asyncio.iscoroutinefunction(func):
        return await func(*args, **kwargs)
    res = await asyncio.to_thread(func, *args, **kwargs)
    if asyncio.iscoroutine(res):
        return await res
    return res


def _accepts_kwargs(signature: inspect.Signature) -> bool:
    """Return True if signature accepts **kwargs."""
    return any(
        p.kind == inspect.Parameter.VAR_KEYWORD for p in signature.parameters.values()
    )


def _filter_kwargs(valid_names: set[str], kwargs: dict[str, Any]) -> dict[str, Any]:
    """Filter kwargs to only those accepted by the signature."""
    return {k: v for k, v in kwargs.items() if k in valid_names}


def _validate_direct_kwargs(
    valid_names: set[str],
    kwargs: dict[str, Any],
    func_name: str,
) -> None:
    """Raise TypeError for unexpected kwargs on direct calls when **kwargs not accepted."""
    extra = [k for k in kwargs if k not in valid_names]
    if extra:
        first = extra[0]
        msg = f"{func_name}() got an unexpected keyword argument '{first}'"
        raise TypeError(msg)


def _parse_params(
    params: list[Any] | dict[str, Any] | None,
) -> tuple[list[Any], dict[str, Any]]:
    """Parse params into (args, kwargs). Raises InvalidJSONRPCError on invalid shape."""
    if params is None:
        return [], {}
    if isinstance(params, list):
        return params, {}
    return [], params


def _maybe_inject_context(
    signature: inspect.Signature,
    kwargs: dict[str, Any],
    context: RPCContext,
) -> dict[str, Any]:
    """Inject `context` into kwargs when the signature expects it."""
    if context and "context" in signature.parameters:
        kwargs = {**kwargs, "context": context}
    return kwargs


async def _call_and_map_errors(
    method: Callable[..., Any],
    *args: Any,
    **kwargs: Any,
) -> Any:
    """Call method and map common exceptions into InvalidJSONRPCError.

    TypeError -> INVALID_PARAMS
    Other exceptions -> INTERNAL_ERROR
    """
    try:
        return await method(*args, **kwargs)
    except TypeError as e:
        msg = f"Invalid parameters: {e!s}"
        raise InvalidJSONRPCError(msg, code=JSONRPCError.INVALID_PARAMS) from e
    except InvalidJSONRPCError:
        raise
    except Exception as e:
        msg = f"Method execution failed: {e!s}"
        raise InvalidJSONRPCError(
            msg,
            code=JSONRPCError.INTERNAL_ERROR,
            data={"exception": str(e), "type": type(e).__name__},
        ) from e


class MethodRegistry:
    """Registry for RPC methods."""

    def __init__(self) -> None:
        self._handlers: dict[str, Callable[..., Any]] = {}
        self._meta: dict[str, RPCMethodInfo] = {}

    def register(
        self,
        name: str | None = None,
    ) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
        """Register a function as an RPC method."""

        def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
            method_name = name or func.__name__

            if method_name in self._handlers:
                msg = f"Method '{method_name}' is already registered"
                raise ValueError(msg)

            method_info = RPCMethodInfo(name=method_name, func=func)

            @wraps(func)
            async def _wrapper(*args: Any, **kwargs: Any) -> Any:
                """Handle RPC and direct calls; unexpected kwargs for direct calls raise."""
                rpc_call = kwargs.pop("_rpc_internal_call", False)

                accepts_kwargs = _accepts_kwargs(method_info.signature)
                param_names = set(method_info.signature.parameters.keys())

                if rpc_call:
                    call_params = _filter_kwargs(param_names, kwargs)
                else:
                    if not accepts_kwargs:
                        _validate_direct_kwargs(
                            param_names,
                            kwargs,
                            method_info.handler.__name__,
                        )
                    call_params = kwargs

                try:
                    result = await _run_callable(
                        method_info.handler,
                        *args,
                        **call_params,
                    )
                except ValidationError as e:
                    raise _map_validation_error(method_name, e, kind="params") from e

                return result

            self._handlers[method_name] = _wrapper
            self._meta[method_name] = method_info

            return _wrapper

        return decorator

    async def call_method(
        self,
        name: str,
        context: RPCContext,
        params: list[Any] | dict[str, Any] | None = None,
    ) -> Any:
        if name not in self._handlers:
            msg = f"Method '{name}' not found"
            raise MethodNotFoundError(
                msg,
                code=JSONRPCError.METHOD_NOT_FOUND,
            )

        args, kwargs = _parse_params(params)
        kwargs = _maybe_inject_context(
            self._meta[name].signature,
            kwargs,
            context,
        )

        kwargs["_rpc_internal_call"] = True

        return await _call_and_map_errors(self._handlers[name], *args, **kwargs)
