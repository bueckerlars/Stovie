import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, type ImportJobDetail } from '$lib/api';
import { imageImportDialog } from './import-state.svelte';
import ImportImageDialog from './import-image-dialog.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));
vi.mock('$lib/utils/image-resize', () => ({ downscale: async (file: File) => file }));

import { goto } from '$app/navigation';

const job = { id: 'j1', status: 'queued' } as ImportJobDetail;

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
  it('collects pages, queues them and opens the form that waits for them', async () => {
    const submit = vi.spyOn(api.importing, 'submit').mockResolvedValue(job);
    const user = userEvent.setup();
    render(ImportImageDialog);
    await expectNoA11yViolations(document.body);
    await user.click(screen.getByRole('button', { name: 'Laden' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Wähle zuerst ein Bild aus.');
    expect(submit).not.toHaveBeenCalled();

    const pages = ['a.png', 'b.png', 'c.png'].map((n) => new File(['x'], n, { type: 'image/png' }));
    await user.upload(screen.getByLabelText('Foto aufnehmen oder Bild auswählen'), pages);
    await user.click(screen.getByRole('button', { name: 'b.png entfernen' }));
    await user.click(screen.getByRole('button', { name: 'Laden' }));
    expect(submit).toHaveBeenCalledWith({ files: [pages[0], pages[2]] });
    await vi.waitFor(() => expect(goto).toHaveBeenCalledWith('/recipes/new?import=j1'));
  });

  it('offers the camera on phones and takes handed-over files', async () => {
    const shot = new File(['x'], 'image.png', { type: 'image/png' });
    imageImportDialog.open = false;
    imageImportDialog.files = [shot];
    render(ImportImageDialog);
    imageImportDialog.open = true;
    expect(await screen.findByText('Seite 1: image.png')).toBeInTheDocument();
    expect(screen.getByLabelText('Seite fotografieren')).toHaveAttribute('capture', 'environment');
    expect(imageImportDialog.files).toEqual([]);
  });

  it('adds a page pasted while it is open', async () => {
    const page = (name: string) => new File(['x'], name, { type: 'image/png' });
    imageImportDialog.open = false;
    render(ImportImageDialog);
    imageImportDialog.files = [page('1.png')];
    imageImportDialog.open = true;
    expect(await screen.findByText('Seite 1: 1.png')).toBeInTheDocument();
    imageImportDialog.files = [page('2.png')];
    expect(await screen.findByText('Seite 2: 2.png')).toBeInTheDocument();
    expect(screen.getByText('Seite 1: 1.png')).toBeInTheDocument();
    expect(imageImportDialog.files).toEqual([]);
  });

  it('does not list a page pasted while the others are being sent', async () => {
    vi.spyOn(api.importing, 'submit').mockReturnValue(new Promise(() => {}));
    imageImportDialog.open = false;
    render(ImportImageDialog);
    imageImportDialog.files = [new File(['x'], '1.png', { type: 'image/png' })];
    imageImportDialog.open = true;
    await userEvent.setup().click(await screen.findByRole('button', { name: 'Laden' }));
    expect(await screen.findByRole('button', { name: 'Wird gesendet …' })).toBeDisabled();
    imageImportDialog.files = [new File(['x'], '2.png', { type: 'image/png' })];
    await vi.waitFor(() => expect(imageImportDialog.files).toEqual([]));
    expect(screen.queryByText(/2\.png/)).toBeNull();
  });
});
