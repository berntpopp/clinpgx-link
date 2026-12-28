"""Preflight tool names and keep argument failures inside fleet envelopes."""

from __future__ import annotations

import time
import uuid
from collections.abc import Callable
from typing import Any

from fastmcp import FastMCP
from fastmcp.exceptions import ValidationError as FastMCPValidationError
from fastmcp.server.middleware import CallNext, Middleware, MiddlewareContext
from fastmcp.tools.base import ToolResult
from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError as JSONSchemaValidationError
from mcp.shared.exceptions import MCPError
from mcp_types import METHOD_NOT_FOUND
from pydantic import ValidationError

from clinpgx_link.exceptions import (
    ClinPGxError,
    InvalidInputError,
    NotFoundError,
    UpstreamUnavailableError,
)
from clinpgx_link.mcp.admission import Admission, route_pool
from clinpgx_link.mcp.envelope import REQUEST_ID, error_result, wire_result
from clinpgx_link.mcp.result_shaping import Shape


class BoundaryGuard(Middleware):
    """Unknown names never reach FastMCP's name-reflecting dispatch path."""

    def __init__(
        self,
        server: FastMCP,
        *,
        source_access_allowed: bool = True,
        runtime_data_available: Callable[[], bool] | None = None,
        admission: Admission | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.server = server
        self.source_access_allowed = source_access_allowed
        self.runtime_data_available = runtime_data_available or (lambda: True)
        self.validators: dict[str, Draft202012Validator] = {}
        self.admission = admission or Admission()
        self.clock = clock

    @staticmethod
    def _validation_field(error: JSONSchemaValidationError, properties: dict[str, Any]) -> str:
        """Return only a developer-owned top-level property name."""
        path = iter(error.absolute_path)
        field = next(path, None)
        return field if isinstance(field, str) and field in properties else "arguments"

    async def on_call_tool(
        self,
        context: MiddlewareContext[Any],
        call_next: CallNext[Any, ToolResult],
    ) -> ToolResult:
        began = self.clock()
        token = REQUEST_ID.set(REQUEST_ID.get() or str(uuid.uuid4()))
        try:
            result = await self._call(context, call_next)
            try:
                return self._timed(result, began)
            except ClinPGxError as exc:
                return self._timed(error_result(exc), began)
            except Exception:
                return self._timed(error_result(ClinPGxError("Invalid boundary result.")), began)
        finally:
            REQUEST_ID.reset(token)

    def _timed(self, result: ToolResult, began: float) -> ToolResult:
        payload = result.structured_content
        assert isinstance(payload, dict)
        payload["_meta"].update(
            elapsed_ms=round((self.clock() - began) * 1000, 3), timing_scope="tool_boundary"
        )
        payload["_meta"].pop("timing_unavailable_reason", None)
        return wire_result(payload, is_error=result.is_error)

    @staticmethod
    def _data_tool(tool_name: str) -> bool:
        return tool_name not in {"get_server_capabilities", "get_diagnostics", "get_api_schema"}

    async def _call(
        self, context: MiddlewareContext[Any], call_next: CallNext[Any, ToolResult]
    ) -> ToolResult:
        try:
            tool = await self.server.get_tool(context.message.name)
            if tool is None:
                return error_result(NotFoundError("Tool unavailable."))
            if not self.source_access_allowed and self._data_tool(tool.name):
                return error_result(
                    UpstreamUnavailableError(
                        "Production snapshot is not ready.", subtype="snapshot_not_ready"
                    )
                )
            if not self.runtime_data_available() and self._data_tool(tool.name):
                return error_result(
                    UpstreamUnavailableError(
                        "Production snapshot is not ready.", subtype="runtime_identity_changed"
                    )
                )
            arguments = context.message.arguments
            if arguments is None:
                arguments = {}
            properties = tool.parameters.get("properties", {})
            if not isinstance(properties, dict):
                return error_result(InvalidInputError("Invalid tool schema.", field="arguments"))
            if not isinstance(arguments, dict) or set(arguments) - set(properties):
                return error_result(InvalidInputError("Unknown tool argument.", field="arguments"))
            validator = self.validators.setdefault(tool.name, Draft202012Validator(tool.parameters))
            validation_error = next(validator.iter_errors(arguments), None)
            if validation_error is not None:
                field = self._validation_field(validation_error, properties)
                return error_result(
                    InvalidInputError(
                        "Invalid tool arguments.",
                        field=field,
                        subtype="shape_invalid" if field == "shape" else None,
                    )
                )
            if "shape" in properties and arguments.get("shape") is not None:
                try:
                    Shape.model_validate(arguments["shape"])
                except ValidationError:
                    return error_result(
                        InvalidInputError(
                            "Invalid tool arguments.",
                            field="shape",
                            subtype="shape_invalid",
                        )
                    )
            try:
                result = await self.admission.run(
                    route_pool(tool.name, arguments), lambda: call_next(context)
                )
                if self._data_tool(tool.name) and not self.runtime_data_available():
                    return error_result(
                        UpstreamUnavailableError(
                            "Production snapshot is not ready.", subtype="runtime_identity_changed"
                        )
                    )
                return result
            except ValidationError, FastMCPValidationError:
                return error_result(InvalidInputError("Invalid tool arguments.", field="arguments"))
            except ClinPGxError as exc:
                return error_result(exc)
        except ClinPGxError as exc:
            return error_result(exc)
        except Exception:
            return error_result(ClinPGxError("Boundary execution failed."))


def install_method_not_found_guard(server: FastMCP) -> None:
    """Strip the unknown method name SDK 2 echoes in METHOD_NOT_FOUND ``data`` (both eras)."""

    async def _strip_method_not_found_data(ctx: Any, call_next: Any) -> Any:
        try:
            return await call_next(ctx)
        except MCPError as exc:
            if exc.error.code == METHOD_NOT_FOUND and exc.error.data is not None:
                raise MCPError(code=METHOD_NOT_FOUND, message="Method not found") from None
            raise

    server._mcp_server.middleware.insert(0, _strip_method_not_found_data)
