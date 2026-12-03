<script lang="ts">
  import { fly } from 'svelte/transition';
  import { motion } from '$lib/utils/motion';
  import { Heading, Text } from '$lib/components/ui/typography';
  import { Stack } from '$lib/components/ui/stack';
  import { Checkbox } from '$lib/components/ui/checkbox';
  import { groupLines, type DisplayLine } from '$lib/utils/display';

  type Props = {
    lines: DisplayLine[];
    /** Cook view: every line gets a checkbox to tick it off. */
    checkable?: boolean;
    checked?: Set<string>;
    ontoggle?: (key: string) => void;
    size?: 'default' | 'large';
    /** Show only these lines (by index). Keys stay those of the full list, so ticks survive. */
    only?: boolean[];
  };

  let {
    lines,
    checkable = false,
    checked = new Set(),
    ontoggle,
    size = 'default',
    only
  }: Props = $props();

  const groups = $derived(groupLines(lines));
  const keyOf = (line: DisplayLine, i: number) => `${i}:${line.name}`;
  const amount = (line: DisplayLine) => [line.quantity, line.unit].filter(Boolean).join(' ');
  const offset = (gi: number) => groups.slice(0, gi).reduce((n, g) => n + g.lines.length, 0);
</script>

<Stack gap={4}>
  {#each groups as group, gi (gi)}
    <Stack
      gap={2}
      class={group.lines.some((_, li) => only?.[offset(gi) + li] ?? true) ? '' : 'hidden'}
    >
      {#if group.title}<Heading variant="h3" level={3}>{group.title}</Heading>{/if}
      <Stack as="ul" gap={0}>
        {#each group.lines as line, li (li)}
          {@const key = keyOf(line, offset(gi) + li)}
          <li
            class="items-center gap-3 border-t border-border py-2.5 first:border-t-0 {(only?.[
              offset(gi) + li
            ] ?? true)
              ? 'flex'
              : 'hidden'}"
          >
            {#if checkable}
              <Checkbox
                id={`ing-${key}`}
                checked={checked.has(key)}
                onCheckedChange={() => ontoggle?.(key)}
                class="size-7"
              />
            {/if}
            <svelte:element
              this={checkable ? 'label' : 'div'}
              for={checkable ? `ing-${key}` : undefined}
              class="grid min-w-0 flex-1 gap-x-3 {checkable
                ? 'grid-cols-[minmax(3.5rem,max-content)_minmax(0,1fr)]'
                : 'grid-cols-[6rem_minmax(0,1fr)]'} {size === 'large'
                ? 'text-body-lg'
                : 'text-body'} {checked.has(key) ? 'text-muted-foreground line-through' : ''}"
            >
              <span class="text-right font-semibold tabular-nums">
                {#key amount(line)}
                  <span class="inline-block" in:fly={{ y: 8, duration: motion(220) }}>
                    {amount(line)}
                  </span>
                {/key}
              </span>
              <span class="wrap-break-word hyphens-auto">
                {line.name}{#if line.note}<Text as="span" variant="sm" tone="muted">
                    , {line.note}
                  </Text>{/if}
              </span>
            </svelte:element>
          </li>
        {/each}
      </Stack>
    </Stack>
  {/each}
</Stack>
