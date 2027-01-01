<script lang="ts">
  import { page } from '$app/state';
  import { Container } from '$lib/components/ui/container';
  import { SettingsLayout } from '$lib/components/patterns';
  import { capabilities, features, session, SETTINGS_GROUPS, settingsEntries } from '$lib/features';
  import { ProfileSettings } from '$lib/features/account';

  const entries = $derived(
    settingsEntries(features, capabilities.current, session.user?.role === 'admin')
  );
  const groups = $derived(
    SETTINGS_GROUPS.map((group) => ({
      title: 'title' in group ? group.title : undefined,
      items: entries
        .filter((entry) => entry.group === group.id)
        .map(({ slug, label, icon, tone }) => ({ href: `/settings/${slug}`, label, icon, tone }))
    })).filter((group) => group.items.length)
  );
  const entry = $derived(entries.find(({ slug }) => slug === page.params.section));
  const heading = $derived(entry?.label ?? 'Profil');
</script>

<svelte:head><title>{heading} · Einstellungen · Stovie</title></svelte:head>

<Container padded>
  <SettingsLayout
    title="Einstellungen"
    href="/settings"
    profile={{
      href: '/settings/profile',
      label: 'Profil',
      name: session.user?.display_name ?? '',
      picture: session.user?.avatar_thumb_url
    }}
    {groups}
    current={entry ? `/settings/${entry.slug}` : '/settings/profile'}
    {heading}
    open={!!page.params.section}
  >
    {#if entry}<entry.component />{:else}<ProfileSettings />{/if}
  </SettingsLayout>
</Container>
