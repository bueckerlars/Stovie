# MCP server

AI programs can work with your recipes through the [Model Context Protocol](https://modelcontextprotocol.io).

1. In Stovie open **Haushalt & Konto → Mein Konto → MCP-Zugriff** and create a token. Pick only the permissions the program needs. The token is shown once.
2. Add the server to the client. The page shows the ready command for Claude Code:

```bash
claude mcp add --transport http stovie https://stovie.example.com/mcp --header "Authorization: Bearer stv_..."
```

Other clients need the URL `<APP_BASE_URL>/mcp` and the same header. Clients that require OAuth (claude.ai and ChatGPT web connectors) are not supported.

Admins limit a member's permissions with the **MCP** button in the member list; removing all of them blocks MCP for that person. To switch the server off for the whole instance, set `STOVIE_MODULES__DISABLED=mcp`.

Permissions and tools: [spec 3.8](SPEC.md). The token grants access to your recipes, so treat it like a password and use HTTPS.
