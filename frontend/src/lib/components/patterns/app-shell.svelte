<script lang="ts" module>
  import type { IconName } from '../ui/icon';

  export type ShellNavItem = {
    label: string;
    shortLabel?: string;
    icon: IconName;
    href: string;
    /** `account`: user menu on desktop; `phone`: bottom nav only (not in the sidebar). */
    section?: 'main' | 'account' | 'phone';
  };
</script>

<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Avatar } from '../ui/avatar';
  import {
    DropdownMenu,
    DropdownMenuContent,
    DropdownMenuItem,
    DropdownMenuTrigger
  } from '../ui/dropdown-menu';
  import { Icon } from '../ui/icon';
  import { Link } from '../ui/link';
  import { cn } from '$lib/utils';
  import { createGlide } from '$lib/utils/glide';

  type Props = {
    nav: ShellNavItem[];
    /** Current pathname, used for aria-current. */
    currentPath: string;
    /** Signed-in person, shown at the bottom of the sidebar. */
    user?: { name: string; detail: string; picture?: string | null };
    /** Render point for the `nav.primary` slot. */
    navExtra?: Snippet;
    /** Called by the "Abmelden" entry of the user menu. */
    onlogout?: () => void;
    children: Snippet;
  };

  let { nav, currentPath, user, navExtra, onlogout, children }: Props = $props();

  const mainItems = $derived(nav.filter((item) => (item.section ?? 'main') === 'main'));
  const accountItems = $derived(nav.filter((item) => item.section === 'account'));

  const isCurrent = (href: string) =>
    href === '/' ? currentPath === '/' : currentPath === href || currentPath.startsWith(`${href}/`);

  const glide = createGlide();
</script>

{#snippet sidebarLink(item: ShellNavItem)}
  <Link
    variant="plain"
    href={item.href}
    aria-current={isCurrent(item.href) ? 'page' : undefined}
    class={cn(
      'relative flex h-11 items-center gap-3 rounded-md px-3 text-body-sm font-semibold text-foreground',
      !isCurrent(item.href) && 'hover:bg-muted/50'
    )}
  >
    {#if isCurrent(item.href)}
      <span use:glide class="absolute inset-0 -z-10 rounded-md bg-muted" aria-hidden="true"></span>
    {/if}
    <Icon name={item.icon} class="text-muted-foreground" />
    {item.label}
  </Link>
{/snippet}

<div class="min-h-dvh bg-background lg:grid lg:grid-cols-[16.25rem_1fr]">
  <!-- Desktop: sidebar -->
  <nav
    aria-label="Hauptnavigation"
    class="sticky top-0 isolate hidden h-dvh flex-col gap-2 border-r border-border bg-card p-4 lg:flex"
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
      {#if user}
        <DropdownMenu>
          <DropdownMenuTrigger
            class="flex items-center gap-3 rounded-md border-t border-border px-2 py-3 text-left hover:bg-accent data-[state=open]:bg-accent"
          >
            <Avatar name={user.name} src={user.picture} />
            <span class="flex min-w-0 flex-1 flex-col">
              <span class="truncate text-body-sm font-semibold text-foreground">{user.name}</span>
              <span class="text-body-sm text-muted-foreground">{user.detail}</span>
            </span>
            <Icon name="chevron-down" size="sm" class="text-muted-foreground" />
          </DropdownMenuTrigger>
          <DropdownMenuContent
            side="top"
            align="start"
            class="w-(--bits-dropdown-menu-anchor-width)"
          >
            {#each accountItems as item (item.href)}
              <DropdownMenuItem>
                {#snippet child({ props })}
                  <Link variant="plain" href={item.href} {...props}>
                    <Icon name={item.icon} class="text-muted-foreground" />{item.label}
                  </Link>
                {/snippet}
              </DropdownMenuItem>
            {/each}
            <DropdownMenuItem onSelect={() => onlogout?.()}>
              <Icon name="log-out" class="text-muted-foreground" />Abmelden
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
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
