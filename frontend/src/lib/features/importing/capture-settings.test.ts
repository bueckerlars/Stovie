import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, type ApiToken } from '$lib/api';
import CaptureSettings from './capture-settings.svelte';

describe('CaptureSettings', () => {
  it('offers a bookmarklet that sends the open page to /import', async () => {
    render(CaptureSettings);
    await expectNoA11yViolations(document.body);
    const href = screen.getByRole('link', { name: 'Zu Stovie' }).getAttribute('href') ?? '';
    expect(href).toBe(
      `javascript:void(open('${location.origin}/import?url='+encodeURIComponent(location.href)))`
    );
  });

  it('creates an iPhone token that may only import, valid for a year', async () => {
    const create = vi
      .spyOn(api.tokens, 'create')
      .mockResolvedValue({ id: 't1', token: 'stv_secret' } as ApiToken & { token: string });
    render(CaptureSettings);
    await userEvent.click(screen.getByRole('button', { name: 'Token erstellen' }));
    expect(create).toHaveBeenCalledWith({
      name: 'iPhone',
      scopes: ['imports:create'],
      expires_in_days: 365
    });
    expect(await screen.findByLabelText('Token für den Kurzbefehl')).toHaveValue('stv_secret');
  });

  it('lists the import tokens and revokes them, without the MCP module', async () => {
    const token = (id: string, name: string, scope: string) =>
      ({ id, name, scopes: [scope], last_used_at: null }) as unknown as ApiToken;
    vi.spyOn(api.tokens, 'list').mockResolvedValue({
      items: [token('t1', 'Altes iPhone', 'imports:create'), token('t2', 'Claude', 'mcp:read')],
      allowed_scopes: [],
      endpoint: ''
    });
    const revoke = vi.spyOn(api.tokens, 'revoke').mockResolvedValue(undefined);
    render(CaptureSettings);
    await userEvent.click(
      await screen.findByRole('button', { name: 'Import-Token Altes iPhone widerrufen' })
    );
    expect(screen.queryByText(/Claude/)).toBeNull();
    await userEvent.click(await screen.findByRole('button', { name: 'Widerrufen' }));
    expect(revoke).toHaveBeenCalledWith('t1');
    await vi.waitFor(() => expect(screen.queryByText(/Altes iPhone ·/)).toBeNull());
  });

  it('keeps the new token on screen when an old one is revoked', async () => {
    const old = { id: 't1', name: 'Alt', scopes: ['imports:create'], last_used_at: null };
    vi.spyOn(api.tokens, 'list').mockResolvedValue({
      items: [old as unknown as ApiToken],
      allowed_scopes: [],
      endpoint: ''
    });
    vi.spyOn(api.tokens, 'revoke').mockResolvedValue(undefined);
    vi.spyOn(api.tokens, 'create').mockResolvedValue({
      ...old,
      id: 't2',
      name: 'Neu',
      token: 'stv_new'
    } as unknown as ApiToken & { token: string });
    render(CaptureSettings);
    await userEvent.click(screen.getByRole('button', { name: 'Token erstellen' }));
    await userEvent.click(
      await screen.findByRole('button', { name: 'Import-Token Alt widerrufen' })
    );
    await userEvent.click(await screen.findByRole('button', { name: 'Widerrufen' }));
    await vi.waitFor(() => expect(screen.queryByText(/Alt ·/)).toBeNull());
    expect(screen.getByLabelText('Token für den Kurzbefehl')).toHaveValue('stv_new');
  });
});
