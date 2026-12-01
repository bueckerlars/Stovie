import { render, screen, within } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { ApiError, api, type Share } from '$lib/api';
import ShareDialog from './share-dialog.svelte';

const share = (over: Partial<Share> = {}): Share => ({
  id: 's1',
  recipe_id: 'r1',
  slug: 'abc123',
  kind: 'internal',
  label: 'Oma',
  url: '/s/abc123',
  created_at: '2026-01-01T00:00:00Z',
  created_by_name: 'Lars',
  expires_at: null,
  revoked_at: null,
  ...over
});

beforeEach(() => {
  vi.restoreAllMocks();
  Element.prototype.scrollIntoView = vi.fn();
  window.matchMedia ??= ((q: string) => ({
    matches: true,
    media: q,
    addEventListener() {},
    removeEventListener() {}
  })) as never;
});

const open = (items: Share[] = []) => {
  vi.spyOn(api.shares, 'list').mockResolvedValue({ items });
  return render(ShareDialog, { open: true, recipeId: 'r1', recipeTitle: 'Apfelkuchen' });
};

describe('ShareDialog', () => {
  it('lists links with kind, label and copy field, and has no a11y violations', async () => {
    open([
      share(),
      share({ id: 's2', slug: 'alt', label: null, revoked_at: '2026-02-01T00:00:00Z' })
    ]);
    const dialog = await screen.findByRole('dialog');
    expect(await within(dialog).findByLabelText('Link Oma')).toHaveValue(
      `${location.origin}/s/abc123`
    );
    expect(
      within(within(dialog).getByRole('list', { name: 'Aktive Links' })).getByText('Intern')
    ).toBeInTheDocument();
    expect(
      within(dialog).getByRole('button', { name: /Widerrufen oder abgelaufen \(1\)/ })
    ).toHaveAttribute('aria-expanded', 'false');
    await expectNoA11yViolations(dialog);
  });

  it('blocks an invalid own name before sending and focuses it', async () => {
    const create = vi.spyOn(api.shares, 'create');
    open();
    const user = userEvent.setup();
    await user.click(await screen.findByRole('radio', { name: 'Eigener Name' }));
    await user.type(screen.getByLabelText('Name im Link'), 'Ab');
    await user.click(screen.getByRole('button', { name: 'Link erstellen' }));
    const name = screen.getByLabelText('Name im Link');
    expect(name).toHaveAttribute('aria-invalid', 'true');
    expect(name).toHaveFocus();
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Der Link wurde noch nicht erstellt'
    );
    expect(create).not.toHaveBeenCalled();
  });

  it('shows the live preview and the public hints', async () => {
    open();
    const user = userEvent.setup();
    await user.click(await screen.findByRole('radio', { name: /Öffentlich/ }));
    await user.click(screen.getByRole('radio', { name: 'Eigener Name' }));
    await user.type(screen.getByLabelText('Name im Link'), 'mein-kuchen');
    expect(screen.getByText(`${location.origin}/s/mein-kuchen`)).toBeInTheDocument();
    expect(screen.getByText(/Jeder mit dem Link kann das Rezept sehen/)).toBeInTheDocument();
    expect(screen.getByText(/Eigene Namen sind leichter zu erraten/)).toBeInTheDocument();
  });

  it('creates a link with the defaults and lists it', async () => {
    const create = vi.spyOn(api.shares, 'create').mockResolvedValue(share({ label: 'Neu' }));
    open();
    await userEvent.click(await screen.findByRole('button', { name: 'Link erstellen' }));
    expect(create).toHaveBeenCalledWith('r1', {
      kind: 'internal',
      slug: null,
      label: null,
      expires_at: null
    });
    expect(await screen.findByLabelText('Link Neu')).toBeInTheDocument();
  });

  it('maps slug_taken to the name field', async () => {
    vi.spyOn(api.shares, 'create').mockRejectedValue(
      new ApiError(409, { code: 'slug_taken', status: 409 })
    );
    open();
    const user = userEvent.setup();
    await user.click(await screen.findByRole('radio', { name: 'Eigener Name' }));
    await user.type(screen.getByLabelText('Name im Link'), 'kuchen');
    await user.click(screen.getByRole('button', { name: 'Link erstellen' }));
    const name = await screen.findByLabelText('Name im Link');
    expect(name).toHaveAccessibleDescription(/gibt es schon/);
    expect(name).toHaveAttribute('aria-invalid', 'true');
  });

  it('revokes only after confirmation', async () => {
    const revoke = vi.spyOn(api.shares, 'revoke').mockResolvedValue(undefined);
    open([share()]);
    const user = userEvent.setup();
    await user.click(await screen.findByRole('button', { name: 'Widerrufen' }));
    expect(revoke).not.toHaveBeenCalled();
    await user.click(await screen.findByRole('button', { name: 'Link widerrufen' }));
    expect(revoke).toHaveBeenCalledWith('r1', 's1');
  });
});
