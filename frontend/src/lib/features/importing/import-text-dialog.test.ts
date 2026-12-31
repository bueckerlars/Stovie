import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, type ImportJobDetail } from '$lib/api';
import { textImportDialog } from './import-state.svelte';
import ImportTextDialog from './import-text-dialog.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));

import { goto } from '$app/navigation';

const job = { id: 'j1', status: 'queued' } as ImportJobDetail;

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
  it('asks for text first, then queues it and opens the form that waits for it', async () => {
    const submit = vi.spyOn(api.importing, 'submit').mockResolvedValue(job);
    const user = userEvent.setup();
    render(ImportTextDialog);
    await expectNoA11yViolations(document.body);
    await user.click(screen.getByRole('button', { name: 'Laden' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Füge zuerst einen Text ein.');
    expect(submit).not.toHaveBeenCalled();

    await user.type(screen.getByLabelText('Rezepttext'), '200 g Mehl');
    await user.click(screen.getByRole('button', { name: 'Laden' }));
    expect(submit).toHaveBeenCalledWith({ text: '200 g Mehl' });
    await vi.waitFor(() => expect(goto).toHaveBeenCalledWith('/recipes/new?import=j1'));
    expect(textImportDialog.open).toBe(false);
  });
});
