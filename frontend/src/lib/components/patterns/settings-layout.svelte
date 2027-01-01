<script lang="ts" module>
  import type { IconName, IconTone } from '../ui/icon';

  export type SettingsItem = { href: string; label: string; icon: IconName; tone: IconTone };
</script>

<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Avatar } from '../ui/avatar';
  import { Icon, IconTile } from '../ui/icon';
  import { Link } from '../ui/link';
  import { Heading } from '../ui/typography';
  import { cn } from '$lib/utils';

  type Props = {
    title: string;
    /** Address of the list, for the way back on phones. */
    href: string;
    /** The person, above the groups. */
    profile: { href: string; label: string; name: string; picture?: string | null };
    groups: { title?: string; items: SettingsItem[] }[];
    /** `href` of the section shown. */
    current: string;
    heading: string;
    /** Phones show either the list or the section: whether a section was picked. */
    open: boolean;
    children: Snippet;
  };

  let { title, href, profile, groups, current, heading, open, children }: Props = $props();

  const ariaCurrent = (target: string) => (target === current ? 'page' : undefined);
</script>

<!-- A list of sections with the open one next to it. Without the space for both, the list comes first. -->
<div class="grid grid-cols-[minmax(0,1fr)] gap-8 lg:grid-cols-[15rem_minmax(0,1fr)]">
  <div class={cn(open && 'max-lg:hidden')}>
    <Heading variant="h1" class="mb-6">{title}</Heading>
    <nav aria-label={title} class="flex flex-col gap-5">
      <Link
        variant="plain"
        href={profile.href}
        aria-current={ariaCurrent(profile.href)}
        class={cn(
          'flex items-center gap-3 rounded-lg border border-border bg-card p-3 lg:rounded-md lg:border-transparent lg:bg-transparent lg:p-2 lg:hover:bg-muted/50',
          profile.href === current && 'lg:bg-muted lg:hover:bg-muted'
        )}
      >
        <Avatar name={profile.name} src={profile.picture} />
        <span class="flex min-w-0 flex-1 flex-col">
          <span class="truncate text-body-sm font-semibold text-foreground">{profile.name}</span>
          <span class="text-body-sm text-muted-foreground">{profile.label}</span>
        </span>
        <Icon name="chevron-right" size="sm" class="text-muted-foreground lg:hidden" />
      </Link>
      {#each groups as group (group.title)}
        <div>
          {#if group.title}
            <h2 class="mb-2 px-3 text-body-sm font-semibold text-muted-foreground lg:px-2">
              {group.title}
            </h2>
          {/if}
          <div
            class="divide-y divide-border overflow-hidden rounded-lg border border-border bg-card lg:flex lg:flex-col lg:gap-1 lg:divide-y-0 lg:overflow-visible lg:rounded-none lg:border-0 lg:bg-transparent"
          >
            {#each group.items as item (item.href)}
              <Link
                variant="plain"
                href={item.href}
                aria-current={ariaCurrent(item.href)}
                class={cn(
                  'flex min-h-12 items-center gap-3 rounded-none px-3 text-body-sm font-semibold text-foreground lg:min-h-11 lg:rounded-md lg:px-2 lg:hover:bg-muted/50',
                  item.href === current && 'lg:bg-muted lg:hover:bg-muted'
                )}
              >
                <IconTile name={item.icon} tone={item.tone} />
                <span class="min-w-0 flex-1 truncate">{item.label}</span>
                <Icon name="chevron-right" size="sm" class="text-muted-foreground lg:hidden" />
              </Link>
            {/each}
          </div>
        </div>
      {/each}
    </nav>
  </div>

  <section aria-label={heading} class={cn('max-w-2xl min-w-0', !open && 'max-lg:hidden')}>
    <Link {href} class="mb-2 inline-flex min-h-11 items-center gap-1 lg:hidden">
      <Icon name="chevron-left" size="sm" />{title}
    </Link>
    <Heading variant="h2" class="mb-6">{heading}</Heading>
    {@render children()}
  </section>
</div>
