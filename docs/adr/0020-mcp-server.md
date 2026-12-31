# ADR-0020: MCP server with scoped API tokens

- Status: accepted
- Date: 2026-12-03

## Decision

- Release 0.2.0 is an MCP server, ahead of the AI release. It calls no LLM.
- Streamable HTTP, stateless, at `/mcp` in the API process, built on the official `mcp` Python SDK.
- Authentication is a personal API token as bearer header. No OAuth for now.
- Permissions are scopes on the token, capped by a per-user ceiling the admin sets. The effective set is read on every request; tools outside it are neither listed nor callable.
- Tokens belong to `identity` (tables `api_tokens`, `mcp_limits`) and are not accepted by the REST API. The tools live in the module `mcp_server`, which uses other modules only through their `api.py`.

## Context and consequences

- Static headers work with Claude Code, Cursor and bridges. Web connectors (claude.ai, ChatGPT) need OAuth 2.1 and stay unsupported.
- Authorization over recipes is unchanged: tools call the same use cases as the routers.
- Package `mcp_server` instead of `mcp`, to avoid confusion with the SDK. Its module name is `mcp` (`STOVIE_MODULES__DISABLED=mcp` turns it off).
- `recipes.api` now exposes its services; `importing` got an `api.py`.
- The token table is reused by the phone sharing of 0.3.0 with its own scope.
- Amendment 2026-12-14 ([ADR-0024](0024-capture-from-phone-and-browser.md)): tokens with the scope `imports:create` are accepted by `POST /api/v1/imports`, the only REST route that opts in. The ceiling covers only `mcp:*` scopes.
