import { render, screen, within } from '@testing-library/svelte';
import { createRawSnippet } from 'svelte';
import { describe, expect, it } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import AppShell from './app-shell.svelte';

const nav = [
  { label: 'Sammlung', icon: 'book-open', href: '/' },
  { label: 'Neues Rezept', shortLabel: 'Neu', icon: 'plus', href: '/recipes/new' },
  {
    label: 'Haushalt & Konto',
    shortLabel: 'Konto',
    icon: 'users',
    href: '/haushalt',
    section: 'footer'
  }
] as const;
const children = createRawSnippet(() => ({ render: () => '<h1>Inhalt</h1>' }));

describe('AppShell', () => {
  it('renders sidebar and bottom nav from the given items and marks the current page', async () => {
    const { container } = render(AppShell, {
      nav: [...nav],
      currentPath: '/recipes/new',
      user: { name: 'Lars', detail: 'Admin' },
      children
    });
    const navs = screen.getAllByRole('navigation', { name: 'Hauptnavigation' });
    expect(navs).toHaveLength(2);
    const [sidebar, bottom] = navs;
    expect(
      within(sidebar)
        .getAllByRole('link')
        .map((l) => l.textContent?.trim())
    ).toEqual(['Sammlung', 'Neues Rezept', 'Haushalt & Konto']);
    expect(within(bottom).getByRole('link', { name: 'Neu' })).toHaveAttribute(
      'aria-current',
      'page'
    );
    expect(within(sidebar).getByRole('link', { name: 'Sammlung' })).not.toHaveAttribute(
      'aria-current'
    );
    expect(within(sidebar).getByText('Lars')).toBeInTheDocument();
    expect(within(sidebar).getByText('Admin')).toBeInTheDocument();
    await expectNoA11yViolations(container);
  });
});
