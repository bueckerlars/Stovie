<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import {
    DropdownMenu,
    DropdownMenuCheckboxItem,
    DropdownMenuContent,
    DropdownMenuLabel,
    DropdownMenuRadioGroup,
    DropdownMenuRadioItem,
    DropdownMenuSeparator,
    DropdownMenuTrigger
  } from '$lib/components/ui/dropdown-menu';
  import { Icon } from '$lib/components/ui/icon';
  import { Popover, PopoverContent, PopoverTrigger } from '$lib/components/ui/popover';
  import { Slider } from '$lib/components/ui/slider';
  import { SegmentedControl } from '$lib/components/ui/segmented-control';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import Slot from '../slot.svelte';
  import FilterPill from './filter-pill.svelte';
  import { morphCards } from './page-transition';
  import {
    collectionFilters as filters,
    SORT_FIELDS,
    type SortDir,
    type SortField
  } from './collection-state.svelte';

  type Props = { tagNames: string[] };

  let { tagNames }: Props = $props();

  const MIN = 5;
  const MAX = 180;
  const tagsValue = $derived(
    filters.tags.length > 1 ? `${filters.tags[0]} +${filters.tags.length - 1}` : filters.tags[0]
  );
  const timeValue = $derived(filters.maxTime ? `≤ ${filters.maxTime} min` : undefined);
  const anyActive = $derived(
    filters.scope === 'mine' || filters.tags.length > 0 || filters.maxTime !== undefined
  );
  const fields = Object.keys(SORT_FIELDS) as SortField[];
  const scopes = [
    { value: 'all', label: 'Alle' },
    { value: 'mine', label: 'Meine' }
  ];
  const views = [
    { value: 'grid', label: 'Raster', icon: 'layout-grid', iconOnly: true },
    { value: 'list', label: 'Liste', icon: 'list', iconOnly: true }
  ] as const;
  const sortDef = $derived(SORT_FIELDS[filters.sortField]);
  /** The field's default direction first: A–Z above Z–A, newest above oldest. */
  const dirs = $derived<SortDir[]>(sortDef.default === 'asc' ? ['asc', 'desc'] : ['desc', 'asc']);
  const sortShort = $derived(`${sortDef.label} · ${sortDef.short[filters.sortDir]}`);

  function pickField(field: SortField) {
    // Same field again flips the direction (Finder / iOS Files); another field starts at its default.
    filters.sortDir =
      field === filters.sortField
        ? filters.sortDir === 'asc'
          ? 'desc'
          : 'asc'
        : SORT_FIELDS[field].default;
    filters.sortField = field;
  }

  function reset() {
    filters.scope = 'all';
    filters.tags = [];
    filters.maxTime = undefined;
  }
</script>

<!-- Below lg: grid (scope, sort, view / pills). lg+: one flex row. -->
<div
  class="grid grid-cols-[minmax(0,1fr)_auto_auto] items-center gap-x-2 gap-y-2 lg:flex lg:gap-x-3"
>
  <SegmentedControl
    class="col-start-1 row-start-1 w-fit justify-self-start"
    label="Rezepte anzeigen"
    options={scopes}
    bind:value={() => filters.scope, (v) => (filters.scope = v === 'mine' ? 'mine' : 'all')}
  />

  <div
    role="group"
    aria-label="Filter"
    class="col-span-3 row-start-2 -m-1 flex min-w-0 [scrollbar-width:none] items-center gap-2 overflow-x-auto p-1 lg:m-0 lg:overflow-visible lg:p-0 [&::-webkit-scrollbar]:hidden"
  >
    {#if tagNames.length > 0 || filters.tags.length > 0}
      <FilterPill
        active={filters.tags.length > 0}
        clearLabel="Tags-Filter entfernen"
        onclear={() => (filters.tags = [])}
      >
        {#snippet trigger(cls)}
          <DropdownMenu>
            <DropdownMenuTrigger>
              {#snippet child({ props })}
                <Button
                  {...props}
                  variant="ghost"
                  class={cls}
                  aria-label={tagsValue ? `Tags: ${tagsValue}` : undefined}
                >
                  {tagsValue ?? 'Tags'}<Icon name="chevron-down" size="sm" />
                </Button>
              {/snippet}
            </DropdownMenuTrigger>
            <DropdownMenuContent class="max-h-80">
              {#each tagNames as tag (tag)}
                <DropdownMenuCheckboxItem
                  checked={filters.tags.includes(tag)}
                  onCheckedChange={(on) =>
                    (filters.tags = on
                      ? [...filters.tags, tag]
                      : filters.tags.filter((t) => t !== tag))}
                >
                  {tag}
                </DropdownMenuCheckboxItem>
              {/each}
            </DropdownMenuContent>
          </DropdownMenu>
        {/snippet}
      </FilterPill>
    {/if}

    <FilterPill
      active={filters.maxTime !== undefined}
      clearLabel="Zeit-Filter entfernen"
      onclear={() => (filters.maxTime = undefined)}
    >
      {#snippet trigger(cls)}
        <Popover>
          <PopoverTrigger>
            {#snippet child({ props })}
              <Button
                {...props}
                variant="ghost"
                class={cls}
                aria-label={timeValue ? `Zeit: ${timeValue}` : undefined}
              >
                {timeValue ?? 'Zeit'}<Icon name="chevron-down" size="sm" />
              </Button>
            {/snippet}
          </PopoverTrigger>
          <PopoverContent>
            <Stack gap={3}>
              <div class="flex items-baseline justify-between gap-2">
                <Text variant="label">Gesamtzeit</Text>
                <Text variant="sm" class="text-muted-foreground">{timeValue ?? 'egal'}</Text>
              </div>
              <Slider
                label="Maximale Gesamtzeit in Minuten"
                min={MIN}
                max={MAX}
                step={5}
                valueText={(v) => `${v} Minuten`}
                unset={filters.maxTime === undefined}
                bind:value={() => filters.maxTime ?? MAX, (v) => (filters.maxTime = v)}
              />
              <div class="flex justify-end">
                <Button
                  size="sm"
                  variant="ghost"
                  class="h-8 px-2 text-muted-foreground"
                  disabled={filters.maxTime === undefined}
                  onclick={() => (filters.maxTime = undefined)}
                >
                  Zurücksetzen
                </Button>
              </div>
            </Stack>
          </PopoverContent>
        </Popover>
      {/snippet}
    </FilterPill>

    <Slot id="collection.filters" />

    {#if anyActive}
      <Button
        variant="ghost"
        size="sm"
        class="shrink-0 rounded-full text-muted-foreground hover:text-foreground"
        onclick={reset}
      >
        Zurücksetzen
      </Button>
    {/if}
  </div>

  <div class="col-start-2 row-start-1 lg:ml-auto">
    <DropdownMenu>
      <DropdownMenuTrigger>
        {#snippet child({ props })}
          <Button
            {...props}
            variant="ghost"
            class="h-9 gap-1.5 rounded-full bg-accent px-3.5 text-body-sm font-semibold text-muted-foreground hover:text-foreground max-xl:w-9 max-xl:px-0"
            aria-label={`Sortieren: ${sortDef.label}, ${sortDef.dirs[filters.sortDir]}`}
          >
            <Icon name={filters.sortDir === 'desc' ? 'sort-desc' : 'sort-asc'} size="sm" /><span
              class="max-xl:sr-only"
            >
              {sortShort}
            </span><Icon name="chevron-down" size="sm" class="max-xl:hidden" />
          </Button>
        {/snippet}
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuLabel>Sortieren nach</DropdownMenuLabel>
        <DropdownMenuRadioGroup value={filters.sortField}>
          {#each fields as f (f)}
            <DropdownMenuRadioItem value={f} onSelect={() => pickField(f)}>
              {SORT_FIELDS[f].label}
            </DropdownMenuRadioItem>
          {/each}
        </DropdownMenuRadioGroup>
        <DropdownMenuSeparator />
        <DropdownMenuLabel>Reihenfolge</DropdownMenuLabel>
        <DropdownMenuRadioGroup
          value={filters.sortDir}
          onValueChange={(v) => (filters.sortDir = v === 'asc' ? 'asc' : 'desc')}
        >
          {#each dirs as d (d)}
            <DropdownMenuRadioItem value={d}>{sortDef.dirs[d]}</DropdownMenuRadioItem>
          {/each}
        </DropdownMenuRadioGroup>
      </DropdownMenuContent>
    </DropdownMenu>
  </div>

  <SegmentedControl
    class="col-start-3 row-start-1 justify-self-end"
    label="Ansicht"
    options={views}
    bind:value={
      () => filters.view,
      (v) => {
        const view = v === 'list' ? 'list' : 'grid';
        morphCards(view, () => (filters.view = view));
      }
    }
  />
</div>
