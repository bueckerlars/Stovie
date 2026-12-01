import { render, screen, within } from '@testing-library/svelte';
import { createRawSnippet } from 'svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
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
    section: 'account'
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
    ).toEqual(['Sammlung', 'Neues Rezept']);
    expect(within(bottom).getByRole('link', { name: 'Konto' })).toHaveAttribute(
      'href',
      '/haushalt'
    );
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

  it('opens the user menu with the account link and logout from the keyboard', async () => {
    const onlogout = vi.fn();
    render(AppShell, {
      nav: [...nav],
      currentPath: '/',
      user: { name: 'Lars', detail: 'Admin' },
      onlogout,
      children
    });
    const user = userEvent.setup();
    const trigger = screen.getByRole('button', { name: /Lars/ });
    trigger.focus();
    await user.keyboard('{Enter}');
    // jsdom has no layout, so floating-ui leaves the menu visibility:hidden.
    const [account] = await screen.findAllByRole('menuitem', { hidden: true });
    expect(account).toHaveTextContent('Haushalt & Konto');
    expect(account).toHaveAttribute('href', '/haushalt');
    await user.keyboard('{ArrowDown}{Enter}');
    expect(onlogout).toHaveBeenCalled();
  });

  it('shows phone-only items in the bottom nav but not in the sidebar', () => {
    render(AppShell, {
      nav: [
        { label: 'Sammlung', icon: 'book-open', href: '/' },
        {
          label: 'Neues Rezept',
          shortLabel: 'Neu',
          icon: 'plus',
          href: '/recipes/new',
          section: 'phone'
        }
      ],
      currentPath: '/',
      user: { name: 'Lars', detail: 'Admin' },
      children
    });
    const [sidebar, bottom] = screen.getAllByRole('navigation', { name: 'Hauptnavigation' });
    expect(within(sidebar).queryByRole('link', { name: /Neues Rezept/ })).not.toBeInTheDocument();
    expect(within(bottom).getByRole('link', { name: /Neu/ })).toHaveAttribute(
      'href',
      '/recipes/new'
    );
  });
});
