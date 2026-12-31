import { fireEvent, render } from '@testing-library/svelte';
import { beforeEach, describe, expect, it } from 'vitest';
import { capabilities } from '../capabilities.svelte';
import CaptureListener from './capture-listener.svelte';
import { imageImportDialog, pdfImportDialog } from './import-state.svelte';

const shot = new File(['x'], 'image.png', { type: 'image/png' });
const pdf = new File(['%PDF-'], 'rezept.pdf', { type: 'application/pdf' });

beforeEach(() => {
  capabilities.current = { 'ai.import_image': true, 'ai.import_pdf': true };
  imageImportDialog.open = pdfImportDialog.open = false;
  imageImportDialog.files = pdfImportDialog.files = [];
});

describe('CaptureListener', () => {
  it('opens the photo dialog with a pasted screenshot', async () => {
    render(CaptureListener);
    await fireEvent.paste(document.body, { clipboardData: { files: [shot] } });
    expect(imageImportDialog.open).toBe(true);
    expect(imageImportDialog.files).toEqual([shot]);
  });

  it('leaves a paste into a text field alone', async () => {
    render(CaptureListener);
    const field = document.body.appendChild(document.createElement('textarea'));
    await fireEvent.paste(field, { clipboardData: { files: [shot] } });
    expect(imageImportDialog.open).toBe(false);
    field.remove();
  });

  it('opens the PDF dialog with a dropped PDF', async () => {
    render(CaptureListener);
    await fireEvent.drop(window, { dataTransfer: { types: ['Files'], files: [pdf, shot] } });
    expect(pdfImportDialog.open).toBe(true);
    expect(pdfImportDialog.files).toEqual([pdf]);
    expect(imageImportDialog.open).toBe(false);
  });

  it('ignores files no model can read', async () => {
    capabilities.current = {};
    render(CaptureListener);
    await fireEvent.drop(window, { dataTransfer: { types: ['Files'], files: [shot] } });
    await fireEvent.paste(document.body, { clipboardData: { files: [shot] } });
    expect(imageImportDialog.open).toBe(false);
  });

  it('leaves files alone while another dialog is open', async () => {
    render(CaptureListener);
    const other = document.body.appendChild(document.createElement('div'));
    other.setAttribute('role', 'dialog');
    await fireEvent.paste(document.body, { clipboardData: { files: [shot] } });
    expect(imageImportDialog.open).toBe(false);
    expect(imageImportDialog.files).toEqual([]);
    other.remove();
  });
});
