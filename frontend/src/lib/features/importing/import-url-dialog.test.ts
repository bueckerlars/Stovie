import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { ApiError, api, type ImportResult } from '$lib/api';
import { takeImport } from '../contracts';
import { importDialog } from './import-state.svelte';
import ImportUrlDialog from './import-url-dialog.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));

import { goto } from '$app/navigation';

const result = {
  draft: { title: 'Carbonara', ingredients: [], steps: [] },
  image_url: null,
  duplicate_of: null
} as unknown as ImportResult;

beforeEach(() => {
  vi.restoreAllMocks();
  vi.mocked(goto).mockClear();
  takeImport();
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
    const fromUrl = vi.spyOn(api.importing, 'fromUrl');
    render(ImportUrlDialog);
    await expectNoA11yViolations(document.body);
    await submit('');
    expect(await screen.findByRole('alert')).toHaveTextContent('Füge zuerst einen Link ein.');
    expect(fromUrl).not.toHaveBeenCalled();
  });

  it('hands the result over and opens the new recipe form', async () => {
    const fromUrl = vi.spyOn(api.importing, 'fromUrl').mockResolvedValue(result);
    render(ImportUrlDialog);
    await submit();
    expect(fromUrl).toHaveBeenCalledWith('https://example.org/c');
    await vi.waitFor(() => expect(goto).toHaveBeenCalledWith('/recipes/new'));
    expect(takeImport()).toBe(result);
  });

  it('shows the no recipe message and stays', async () => {
    vi.spyOn(api.importing, 'fromUrl').mockRejectedValue(
      new ApiError(422, { code: 'no_recipe_found', status: 422 })
    );
    render(ImportUrlDialog);
    await submit();
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Auf dieser Seite wurde kein Rezept erkannt. Du kannst es manuell anlegen.'
    );
    expect(goto).not.toHaveBeenCalled();
    expect(takeImport()).toBeNull();
  });
});
