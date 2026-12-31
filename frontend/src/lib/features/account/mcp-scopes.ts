import type { McpScope } from '$lib/api';

export const MCP_SCOPES: { value: McpScope; label: string; help: string }[] = [
  { value: 'mcp:read', label: 'Lesen', help: 'Rezepte und Tags ansehen, Favoriten setzen' },
  { value: 'mcp:create', label: 'Anlegen', help: 'Neue private Rezepte' },
  { value: 'mcp:update', label: 'Bearbeiten', help: 'Eigene Rezepte ändern' },
  { value: 'mcp:delete', label: 'Löschen', help: 'Eigene Rezepte löschen' },
  { value: 'mcp:share', label: 'Teilen', help: 'Sichtbarkeit und Share-Links' },
  { value: 'mcp:import', label: 'Importieren', help: 'Rezepte per Link speichern' }
];

export const scopeLabels = (scopes: McpScope[]) =>
  [...MCP_SCOPES, { value: 'imports:create', label: 'Import vom Handy' }]
    .filter((s) => scopes.includes(s.value as McpScope))
    .map((s) => s.label)
    .join(', ');
