import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, type ImportResult } from '$lib/api';
import { takeImport } from '../contracts';
import { textImportDialog } from './import-state.svelte';
import ImportTextDialog from './import-text-dialog.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));

import { goto } from '$app/navigation';

const result = {
  draft: { title: 'Pfannkuchen', origin: 'import_text' },
  image_url: null,
  duplicate_of: null
} as unknown as ImportResult;

beforeEach(() => {
  textImportDialog.open = true;
  window.matchMedia ??= ((q: string) => ({
    matches: true,
    media: q,
    addEventListener() {},
    removeEventListener() {}
  })) as never;
});

describe('ImportTextDialog', () => {
  it('asks for text first, then hands the result to the recipe form', async () => {
    const fromText = vi.spyOn(api.importing, 'fromText').mockResolvedValue(result);
    const user = userEvent.setup();
    render(ImportTextDialog);
    await expectNoA11yViolations(document.body);
    await user.click(screen.getByRole('button', { name: 'Laden' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Füge zuerst einen Text ein.');
    expect(fromText).not.toHaveBeenCalled();

    await user.type(screen.getByLabelText('Rezepttext'), '200 g Mehl');
    await user.click(screen.getByRole('button', { name: 'Laden' }));
    expect(fromText).toHaveBeenCalledWith('200 g Mehl');
    await vi.waitFor(() => expect(goto).toHaveBeenCalledWith('/recipes/new'));
    expect(takeImport()).toBe(result);
  });
});
