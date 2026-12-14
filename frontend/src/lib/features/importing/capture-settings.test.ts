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
});
