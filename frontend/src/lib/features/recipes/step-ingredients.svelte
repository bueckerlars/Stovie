<script lang="ts">
  import { SvelteSet } from 'svelte/reactivity';
  import { Button } from '$lib/components/ui/button';
  import { Checkbox } from '$lib/components/ui/checkbox';
  import { Icon } from '$lib/components/ui/icon';
  import { Label } from '$lib/components/ui/label';
  import { Stack } from '$lib/components/ui/stack';
  import { ResponsiveDialog } from '$lib/components/patterns';
  import type { Row, StepRow } from './form-model';

  type Props = {
    step: StepRow;
    number: number;
    rows: Row[];
    /** Ids of the rows the text matches, shown ticked until something is picked. */
    auto: string[];
  };

  let { step = $bindable(), number, rows, auto }: Props = $props();
  let open = $state(false);

  type Line = { id: string; label: string };
  type Group = { id?: string; title: string; lines: Line[] };

  const groups = $derived.by(() => {
    const out: Group[] = [{ title: '', lines: [] }];
    for (const row of rows) {
      if (row.kind === 'group') {
        // A heading left empty ends the group before it.
        out.push({ id: row.title.trim() ? row.id : undefined, title: row.title, lines: [] });
      } else if (row.name.trim()) {
        const label = [row.quantity, row.unit, row.name].filter(Boolean).join(' ');
        out.at(-1)!.lines.push({ id: row.id, label });
      }
    }
    return out.filter((g) => g.lines.length);
  });

  const chosen = $derived(new SvelteSet(step.uses ?? auto));
  const whole = (g: Group) =>
    (!!g.id && chosen.has(g.id)) || g.lines.every((l) => chosen.has(l.id));
  const ticked = (g: Group, l: Line) => chosen.has(l.id) || (!!g.id && chosen.has(g.id));

  /** A fully ticked group is kept as the group, so lines added later belong to it. */
  function set(group: Group, ids: Set<string>) {
    step.uses = groups.flatMap((g) => {
      const on = g.lines.filter((l) => (g === group ? ids.has(l.id) : ticked(g, l)));
      return g.id && on.length === g.lines.length ? [g.id] : on.map((l) => l.id);
    });
  }
  const toggle = (g: Group, line: Line) => {
    const ids = new SvelteSet(g.lines.filter((l) => ticked(g, l)).map((l) => l.id));
    if (!ids.delete(line.id)) ids.add(line.id);
    set(g, ids);
  };
  const toggleAll = (g: Group) => set(g, new SvelteSet(whole(g) ? [] : g.lines.map((l) => l.id)));

  const summary = $derived(
    groups
      .flatMap((g) =>
        g.id && step.uses?.includes(g.id)
          ? [g.title]
          : g.lines.filter((l) => step.uses?.includes(l.id)).map((l) => l.label)
      )
      .join(', ') || 'automatisch'
  );
</script>

<Button
  variant="ghost"
  size="sm"
  class="max-w-full justify-start self-start text-muted-foreground"
  aria-label={`Zutaten für Schritt ${number}: ${summary}`}
  onclick={() => (open = true)}
>
  <Icon name="list" size="sm" /><span class="truncate">Zutaten: {summary}</span>
</Button>

{#if open}
  <ResponsiveDialog bind:open title={`Zutaten für Schritt ${number}`}>
    <Stack gap={3} class="max-h-[60dvh] overflow-y-auto px-1 py-1">
      {#each groups as group, gi (gi)}
        <Stack gap={0}>
          {#if group.id}
            <div class="flex min-h-11 items-center gap-3">
              <Checkbox
                id={`use-${step.id}-${group.id}`}
                checked={whole(group)}
                onCheckedChange={() => toggleAll(group)}
              />
              <Label for={`use-${step.id}-${group.id}`}>{group.title}</Label>
            </div>
          {/if}
          {#each group.lines as line (line.id)}
            <div class="flex min-h-11 items-center gap-3 {group.id ? 'pl-8' : ''}">
              <Checkbox
                id={`use-${step.id}-${line.id}`}
                checked={ticked(group, line)}
                onCheckedChange={() => toggle(group, line)}
              />
              <Label for={`use-${step.id}-${line.id}`} class="font-normal">{line.label}</Label>
            </div>
          {/each}
        </Stack>
      {/each}
    </Stack>
    {#snippet footer()}
      <Button variant="ghost" disabled={!step.uses} onclick={() => (step.uses = undefined)}>
        Zurück zu automatisch
      </Button>
      <Button onclick={() => (open = false)}>Fertig</Button>
    {/snippet}
  </ResponsiveDialog>
{/if}
