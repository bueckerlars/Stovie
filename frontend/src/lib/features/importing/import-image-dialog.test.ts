import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, type ImportResult } from '$lib/api';
import { takeImport } from '../contracts';
import { imageImportDialog } from './import-state.svelte';
import ImportImageDialog from './import-image-dialog.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));
vi.mock('$lib/utils/image-resize', () => ({ downscale: async (file: File) => file }));

import { goto } from '$app/navigation';

const result = {
  draft: { title: 'Pfannkuchen', origin: 'import_image' },
  image_url: null,
  duplicate_of: null
} as unknown as ImportResult;

beforeEach(() => {
  imageImportDialog.open = true;
  window.matchMedia ??= ((q: string) => ({
    matches: true,
    media: q,
    addEventListener() {},
    removeEventListener() {}
  })) as never;
});

describe('ImportImageDialog', () => {
  it('collects pages and hands the result to the recipe form', async () => {
    const fromImages = vi.spyOn(api.importing, 'fromImages').mockResolvedValue(result);
    const user = userEvent.setup();
    render(ImportImageDialog);
    await expectNoA11yViolations(document.body);
    await user.click(screen.getByRole('button', { name: 'Laden' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Wähle zuerst ein Bild aus.');
    expect(fromImages).not.toHaveBeenCalled();

    const pages = ['a.png', 'b.png', 'c.png'].map((n) => new File(['x'], n, { type: 'image/png' }));
    await user.upload(screen.getByLabelText('Foto aufnehmen oder Bild auswählen'), pages);
    await user.click(screen.getByRole('button', { name: 'b.png entfernen' }));
    await user.click(screen.getByRole('button', { name: 'Laden' }));
    expect(fromImages).toHaveBeenCalledWith([pages[0], pages[2]]);
    await vi.waitFor(() => expect(goto).toHaveBeenCalledWith('/recipes/new'));
    expect(takeImport()).toBe(result);
  });
});
