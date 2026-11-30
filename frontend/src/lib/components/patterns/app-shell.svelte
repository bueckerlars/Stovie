<script lang="ts" module>
  import type { IconName } from '../ui/icon';

  export type ShellNavItem = {
    label: string;
    shortLabel?: string;
    icon: IconName;
    href: string;
    section?: 'main' | 'footer';
  };
</script>

<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Avatar } from '../ui/avatar';
  import { Icon } from '../ui/icon';
  import { Link } from '../ui/link';
  import { cn } from '$lib/utils';

  type Props = {
    nav: ShellNavItem[];
    /** Current pathname, used for aria-current. */
    currentPath: string;
    /** Signed-in person, shown at the bottom of the sidebar. */
    user?: { name: string; detail: string };
    /** Render point for the `nav.primary` slot. */
    navExtra?: Snippet;
    children: Snippet;
  };

  let { nav, currentPath, user, navExtra, children }: Props = $props();

  const mainItems = $derived(nav.filter((item) => item.section !== 'footer'));
  const footerItems = $derived(nav.filter((item) => item.section === 'footer'));

  const isCurrent = (href: string) =>
    href === '/' ? currentPath === '/' : currentPath === href || currentPath.startsWith(`${href}/`);
</script>

{#snippet sidebarLink(item: ShellNavItem)}
  <Link
    variant="plain"
    href={item.href}
    aria-current={isCurrent(item.href) ? 'page' : undefined}
    class={cn(
      'flex h-11 items-center gap-3 rounded-md px-3 text-body-sm font-semibold text-foreground hover:bg-muted',
      isCurrent(item.href) && 'bg-muted'
    )}
  >
    <Icon name={item.icon} class="text-muted-foreground" />
    {item.label}
  </Link>
{/snippet}

<div class="min-h-dvh bg-background lg:grid lg:grid-cols-[16.25rem_1fr]">
  <!-- Desktop: sidebar -->
  <nav
    aria-label="Hauptnavigation"
    class="sticky top-0 hidden h-dvh flex-col gap-2 border-r border-border bg-card p-4 lg:flex"
  >
    <div class="flex items-center gap-3 px-2 pt-2 pb-6">
      <span
        class="flex size-8 items-center justify-center rounded-md bg-primary text-primary-foreground"
      >
        <Icon name="book-open" size="sm" />
      </span>
      <span class="text-xl font-serif font-semibold text-foreground">Stovie</span>
    </div>
    {#each mainItems as item (item.href)}{@render sidebarLink(item)}{/each}
    {#if navExtra}{@render navExtra()}{/if}
    <div class="mt-auto flex flex-col gap-2">
      {#each footerItems as item (item.href)}{@render sidebarLink(item)}{/each}
      {#if user}
        <div class="flex items-center gap-3 border-t border-border px-2 pt-4">
          <Avatar name={user.name} />
          <div class="flex min-w-0 flex-col">
            <span class="truncate text-body-sm font-semibold text-foreground">{user.name}</span>
            <span class="text-body-sm text-muted-foreground">{user.detail}</span>
          </div>
        </div>
      {/if}
    </div>
  </nav>

  <main class="min-w-0 pb-24 lg:pb-12">
    {@render children()}
  </main>

  <!-- Phone and tablet: bottom nav (touch targets >= 44 px) -->
  <nav
    aria-label="Hauptnavigation"
    class="fixed inset-x-0 bottom-0 z-40 flex h-[4.5rem] border-t border-border bg-card lg:hidden"
  >
    {#each nav as item (item.href)}
      <Link
        variant="plain"
        href={item.href}
        aria-current={isCurrent(item.href) ? 'page' : undefined}
        class={cn(
          'flex flex-1 flex-col items-center justify-center gap-1 rounded-none text-caption text-muted-foreground',
          isCurrent(item.href) && 'text-primary'
        )}
      >
        <Icon name={item.icon} />
        {item.shortLabel ?? item.label}
      </Link>
    {/each}
  </nav>
</div>
