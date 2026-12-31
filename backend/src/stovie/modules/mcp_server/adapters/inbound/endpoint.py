"""Streamable HTTP endpoint (stateless): bearer token -> server with exactly the tools it may use."""

from __future__ import annotations

import json
from typing import Any

import anyio.to_thread
import structlog
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.streamable_http_manager import StreamableHTTPSessionManager
from pydantic import ValidationError
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import Receive, Scope, Send

from stovie.modules.identity.api import ClientInfo, McpAuth, McpTokens
from stovie.modules.importing.api import ImportService
from stovie.modules.mcp_server.adapters.inbound.tools import TOOLS, Services, Tool
from stovie.modules.recipes.api import RecipeService, ShareService
from stovie.platform.kernel.container import Container
from stovie.platform.kernel.errors import StovieError

log = structlog.get_logger()
MAX_BODY = 1024 * 1024


def _error(text: str) -> types.CallToolResult:
    return types.CallToolResult(content=[types.TextContent(type="text", text=text)], isError=True)


def _definition(t: Tool) -> types.Tool:
    return types.Tool(
        name=t.name,
        description=t.description,
        inputSchema=t.input.model_json_schema(),
        annotations=types.ToolAnnotations(readOnlyHint=not t.writes, destructiveHint=t.destructive),
    )


class McpEndpoint:
    """ASGI app. Services are looked up per request, so module registration order does not matter."""

    def __init__(self, container: Container) -> None:
        self._c = container

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        request = Request(scope)
        kind, _, raw = request.headers.get("authorization", "").partition(" ")
        tokens = self._c.get(McpTokens)
        auth = None
        if kind.lower() == "bearer" and raw:
            auth = await anyio.to_thread.run_sync(tokens.authenticate, raw.strip())
        if auth is None or not any(s.startswith("mcp:") for s in auth.scopes):
            await Response(status_code=401, headers={"WWW-Authenticate": "Bearer"})(scope, receive, send)
            return
        if request.method != "POST":  # stateless: no server-initiated stream, no session to delete
            await Response(status_code=405, headers={"Allow": "POST"})(scope, receive, send)
            return
        client = ClientInfo(
            ip=request.client.host if request.client else "unknown",
            user_agent=request.headers.get("user-agent", "")[:256],
        )
        # One manager per request: nothing is shared between tokens, and no lifespan wiring is needed.
        manager = StreamableHTTPSessionManager(
            self._server(auth, client), json_response=True, stateless=True, max_request_body_size=MAX_BODY
        )
        async with manager.run():
            await manager.handle_request(scope, receive, send)

    def _server(self, auth: McpAuth, client: ClientInfo) -> Server[Any, Any]:
        server: Server[Any, Any] = Server("stovie")
        allowed = {name: t for name, t in TOOLS.items() if t.scope in auth.scopes}

        @server.list_tools()  # type: ignore[no-untyped-call,untyped-decorator]
        async def list_tools() -> list[types.Tool]:
            return [_definition(t) for t in allowed.values()]

        @server.call_tool(validate_input=False)  # type: ignore[untyped-decorator]  # pydantic validates
        async def call_tool(name: str, arguments: dict[str, Any]) -> types.CallToolResult:
            tool = allowed.get(name)
            if tool is None:
                return _error(f"Unbekanntes oder nicht erlaubtes Tool: {name}")
            return await anyio.to_thread.run_sync(self._run, tool, arguments, auth, client)

        return server

    def _run(
        self, tool: Tool, arguments: dict[str, Any], auth: McpAuth, client: ClientInfo
    ) -> types.CallToolResult:
        try:
            args = tool.input.model_validate(arguments)
            services = Services(
                self._c.get(RecipeService), self._c.get(ShareService), self._c.get(ImportService)
            )
            result, target = tool.run(services, auth.actor, args)
            if tool.writes:
                self._c.get(McpTokens).record_call(auth, tool.name, target, client)
        except ValidationError as e:
            fields = "; ".join(f"{'.'.join(map(str, x['loc']))}: {x['msg']}" for x in e.errors())
            return _error(f"Ungültige Eingabe: {fields}")
        except StovieError as e:
            return _error(f"{e.code}: {e.detail or e.title}")
        except Exception as e:  # never leak internals to the client
            log.error("mcp_tool_failed", tool=tool.name, exc_info=e)
            return _error("internal_error")
        text = json.dumps(result, ensure_ascii=False)
        return types.CallToolResult(content=[types.TextContent(type="text", text=text)])
