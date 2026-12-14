import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { ApiError, api, type ImportJobDetail } from '$lib/api';
import { importDialog } from './import-state.svelte';
import ImportUrlDialog from './import-url-dialog.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));

import { goto } from '$app/navigation';

const job = { id: 'j1', status: 'queued' } as ImportJobDetail;

beforeEach(() => {
  vi.restoreAllMocks();
  vi.mocked(goto).mockClear();
  importDialog.open = true;
  window.matchMedia ??= ((q: string) => ({
    matches: true,
    media: q,
    addEventListener() {},
    removeEventListener() {}
  })) as never;
});

async function submit(url = 'https://example.org/c') {
  const user = userEvent.setup();
  if (url) await user.type(screen.getByLabelText('Rezept-URL'), url);
  await user.click(screen.getByRole('button', { name: 'Laden' }));
}

describe('ImportUrlDialog', () => {
  it('asks for a link first, without calling the api', async () => {
    const submitted = vi.spyOn(api.importing, 'submit');
    render(ImportUrlDialog);
    await expectNoA11yViolations(document.body);
    await submit('');
    expect(await screen.findByRole('alert')).toHaveTextContent('Füge zuerst einen Link ein.');
    expect(submitted).not.toHaveBeenCalled();
  });

  it('queues the link and opens the form that waits for it', async () => {
    const submitted = vi.spyOn(api.importing, 'submit').mockResolvedValue(job);
    render(ImportUrlDialog);
    await submit();
    expect(submitted).toHaveBeenCalledWith({ url: 'https://example.org/c' });
    await vi.waitFor(() => expect(goto).toHaveBeenCalledWith('/recipes/new?import=j1'));
    expect(importDialog.open).toBe(false);
  });

  it('shows a refused link and stays', async () => {
    vi.spyOn(api.importing, 'submit').mockRejectedValue(
      new ApiError(429, { code: 'rate_limited', status: 429 })
    );
    render(ImportUrlDialog);
    await submit();
    expect(await screen.findByRole('alert')).toHaveTextContent('Zu viele Versuche.');
    expect(goto).not.toHaveBeenCalled();
  });
});
