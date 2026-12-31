import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { createRawSnippet } from 'svelte';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { api, type ImportJobDetail } from '$lib/api';
import ImportProgress from './import-progress.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));

import { goto } from '$app/navigation';

const job = (status: ImportJobDetail['status'], extra: Partial<ImportJobDetail> = {}) =>
  ({ id: 'j1', status, error: null, sources: [], draft: null, ...extra }) as ImportJobDetail;

const ready = createRawSnippet((job: () => ImportJobDetail) => ({
  render: () => `<p>Formular für ${job().id}</p>`
}));

beforeEach(() => {
  vi.restoreAllMocks();
  vi.mocked(goto).mockClear();
});
afterEach(() => vi.useRealTimers());

describe('ImportProgress', () => {
  it('polls every 1.5 s while the worker runs, then shows the form', async () => {
    vi.useFakeTimers();
    const poll = vi
      .spyOn(api.importing, 'job')
      .mockResolvedValueOnce(job('queued'))
      .mockResolvedValueOnce(job('extracting'))
      .mockResolvedValue(job('review'));
    render(ImportProgress, { id: 'j1', ready });
    expect(await screen.findByRole('status')).toHaveTextContent('Wartet auf den Import');
    await vi.advanceTimersByTimeAsync(1500);
    expect(screen.getByRole('status')).toHaveTextContent('Rezept wird gelesen');
    await vi.advanceTimersByTimeAsync(1500);
    expect(screen.getByText('Formular für j1')).toBeInTheDocument();
    await vi.advanceTimersByTimeAsync(4500);
    expect(poll).toHaveBeenCalledTimes(3); // no polling once in review
  });

  it('shows why a job failed and can retry or discard it', async () => {
    const failed = job('failed', {
      error: { code: 'no_recipe_found', detail: 'In diesem Text wurde kein Rezept erkannt.' }
    });
    vi.spyOn(api.importing, 'job').mockResolvedValueOnce(failed).mockResolvedValue(job('queued'));
    const retry = vi.spyOn(api.importing, 'retry').mockResolvedValue(job('queued'));
    const discard = vi.spyOn(api.importing, 'discard').mockResolvedValue();
    const user = userEvent.setup();
    render(ImportProgress, { id: 'j1', ready });
    expect(
      await screen.findByText('In diesem Text wurde kein Rezept erkannt.')
    ).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Erneut versuchen' }));
    expect(retry).toHaveBeenCalledWith('j1');
    expect(await screen.findByRole('status')).toHaveTextContent('Wartet auf den Import');

    vi.spyOn(api.importing, 'job').mockResolvedValue(failed);
    render(ImportProgress, { id: 'j1', ready });
    await user.click((await screen.findAllByRole('button', { name: 'Verwerfen' }))[0]);
    expect(discard).toHaveBeenCalledWith('j1');
    await vi.waitFor(() => expect(goto).toHaveBeenCalledWith('/'));
  });

  it('says why a retry was refused and leads back to the replaced draft', async () => {
    vi.spyOn(api.importing, 'job').mockResolvedValue(job('failed', { replaces: 'j0' }));
    vi.spyOn(api.importing, 'retry').mockRejectedValue(new Error('x'));
    render(ImportProgress, { id: 'j1', ready });
    expect(await screen.findByRole('link', { name: 'Zurück zum Entwurf' })).toHaveAttribute(
      'href',
      '/recipes/new?import=j0'
    );
    const before = screen.getAllByRole('alert').length;
    await userEvent.setup().click(screen.getByRole('button', { name: 'Erneut versuchen' }));
    await vi.waitFor(() => expect(screen.getAllByRole('alert')).toHaveLength(before + 1));
  });
});
