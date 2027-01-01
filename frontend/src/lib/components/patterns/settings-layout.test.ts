import { render, screen } from '@testing-library/svelte';
import { createRawSnippet } from 'svelte';
import { expect, it } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import SettingsLayout from './settings-layout.svelte';

it('lists the sections, marks the open one and shows only its content', async () => {
  const { container } = render(SettingsLayout, {
    title: 'Einstellungen',
    href: '/settings',
    profile: { href: '/settings/profile', label: 'Profil', name: 'Lars' },
    groups: [
      {
        title: 'Rezepte',
        items: [
          { href: '/settings/import', label: 'Import', icon: 'smartphone', tone: 'herb' },
          { href: '/settings/export', label: 'Export', icon: 'download', tone: 'plum' }
        ]
      }
    ],
    current: '/settings/export',
    heading: 'Export',
    open: true,
    children: createRawSnippet(() => ({ render: () => '<p>Inhalt</p>' }))
  });
  expect(screen.getByRole('link', { name: 'Export' })).toHaveAttribute('aria-current', 'page');
  expect(screen.getByRole('link', { name: 'Import' })).not.toHaveAttribute('aria-current');
  expect(screen.getByRole('region', { name: 'Export' })).toHaveTextContent('Inhalt');
  await expectNoA11yViolations(container);
});
