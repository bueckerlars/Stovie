import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, type ImportJobDetail } from '$lib/api';
import { capabilities } from '../capabilities.svelte';
import CaptureLanding from './capture-landing.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));
vi.mock('$lib/utils/image-resize', () => ({ downscale: async (file: File) => file }));

import { goto } from '$app/navigation';

const job = { id: 'j1', status: 'queued' } as ImportJobDetail;
const removed = vi.fn(async () => true);

function share(fields: Record<string, string>, files: File[] = []) {
  const form = new FormData();
  Object.entries(fields).forEach(([k, v]) => form.append(k, v));
  files.forEach((f) => form.append('files', f));
  globalThis.caches = {
    open: async () => ({ match: async () => ({ formData: async () => form }) }),
    delete: removed
  } as never;
}

beforeEach(() => {
  vi.restoreAllMocks();
  vi.mocked(goto).mockClear();
  removed.mockClear();
  capabilities.current = { 'recipes.import_url': true };
});

describe('CaptureLanding', () => {
  it('starts a bookmarked link only after the tap', async () => {
    const submit = vi.spyOn(api.importing, 'submit').mockResolvedValue(job);
    render(CaptureLanding, {
      query: new URLSearchParams('url=https%3A%2F%2Fkoch.example%2Fr%2F1')
    });
    expect(await screen.findByText('https://koch.example/r/1')).toBeInTheDocument();
    await expectNoA11yViolations(document.body);
    expect(submit).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole('button', { name: 'Importieren' }));
    expect(submit).toHaveBeenCalledWith({ url: 'https://koch.example/r/1' });
    await vi.waitFor(() => expect(goto).toHaveBeenCalledWith('/recipes/new?import=j1'));
    expect(removed).not.toHaveBeenCalled(); // nothing was cached
  });

  it('imports shared photos and forgets the share', async () => {
    capabilities.current = { 'recipes.import_url': true, 'ai.import_image': true };
    const photos = ['a.jpg', 'b.jpg'].map((n) => new File(['x'], n, { type: 'image/jpeg' }));
    share({ text: 'Rezept' }, photos);
    const submit = vi.spyOn(api.importing, 'submit').mockResolvedValue(job);
    render(CaptureLanding, { query: new URLSearchParams('share=1') });
    expect(await screen.findByText('2 Dateien')).toBeInTheDocument();
    // The address, and with it `share`, changes on navigating.
    vi.mocked(goto).mockImplementationOnce(async () => expect(removed).toHaveBeenCalled());
    await userEvent.click(screen.getByRole('button', { name: 'Importieren' }));
    await vi.waitFor(() => expect(submit).toHaveBeenCalledWith({ files: photos }));
    await vi.waitFor(() => expect(goto).toHaveBeenCalled());
    expect(removed).toHaveBeenCalledWith('share');
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it('says why shared text needs a model', async () => {
    share({ text: 'Pfannkuchen mit 200 g Mehl' });
    const submit = vi.spyOn(api.importing, 'submit');
    render(CaptureLanding, { query: new URLSearchParams('share=1') });
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Für Fotos und Text ist ein KI-Modell nötig.'
    );
    expect(screen.getByRole('button', { name: 'Importieren' })).toBeDisabled();
    await userEvent.click(screen.getByRole('button', { name: 'Abbrechen' }));
    expect(removed).toHaveBeenCalledWith('share');
    expect(goto).toHaveBeenCalledWith('/');
    expect(submit).not.toHaveBeenCalled();
  });
});
