<script lang="ts">
  import type { McpScope } from '$lib/api';
  import { Checkbox } from '$lib/components/ui/checkbox';
  import { Label } from '$lib/components/ui/label';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { MCP_SCOPES } from './mcp-scopes';

  type Props = {
    /** Prefix for the control ids, unique on the page. */
    id: string;
    selected: McpScope[];
    /** Scopes outside this list are blocked by the admin. */
    allowed?: McpScope[];
  };

  let { id, selected = $bindable(), allowed }: Props = $props();

  function toggle(scope: McpScope, on: boolean) {
    selected = on ? [...selected, scope] : selected.filter((s) => s !== scope);
  }
</script>

<Stack gap={3}>
  {#each MCP_SCOPES as scope (scope.value)}
    {@const blocked = allowed !== undefined && !allowed.includes(scope.value)}
    <Stack direction="row" gap={3} align="center">
      <Checkbox
        id={`${id}-${scope.value}`}
        checked={selected.includes(scope.value) && !blocked}
        disabled={blocked}
        onCheckedChange={(on) => toggle(scope.value, on === true)}
      />
      <Stack gap={0}>
        <Label for={`${id}-${scope.value}`}>{scope.label}</Label>
        <Text variant="sm" tone="muted">
          {blocked ? 'Vom Admin gesperrt' : scope.help}
        </Text>
      </Stack>
    </Stack>
  {/each}
</Stack>
