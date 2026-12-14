import { render, screen } from '@testing-library/svelte';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, type ImportJobDetail, type ImportSource } from '$lib/api';
import SourcePanel from './source-panel.svelte';

const source = (s: Partial<ImportSource>) =>
  ({ id: s.kind, mime: null, page_no: null, url: '', ...s }) as ImportSource;

beforeEach(() => vi.restoreAllMocks());

describe('SourcePanel', () => {
  it('shows the pages, the kept text and the link of an import', async () => {
    const text = vi.spyOn(api.importing, 'sourceText').mockResolvedValue('200 g Mehl\nEier');
    const job = {
      sources: [
        source({ kind: 'url', url: 'https://example.org/r' }),
        source({ kind: 'text', url: '/api/v1/imports/sources/t' }),
        source({ kind: 'pdf', url: '/api/v1/imports/sources/p' }),
        source({ id: 'p1', kind: 'page', page_no: 1, url: '/api/v1/imports/sources/p1' })
      ]
    } as ImportJobDetail;
    render(SourcePanel, { job });
    expect(screen.getByRole('heading', { name: 'Original' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /example\.org/ })).toHaveAttribute(
      'href',
      'https://example.org/r'
    );
    expect(await screen.findByText(/200 g Mehl/)).toBeInTheDocument();
    expect(text).toHaveBeenCalledWith('/api/v1/imports/sources/t');
    expect(screen.getByRole('link', { name: 'PDF herunterladen' })).toBeInTheDocument();
    expect(screen.getByRole('img', { name: 'Seite 1' })).toHaveAttribute(
      'src',
      '/api/v1/imports/sources/p1'
    );
    await expectNoA11yViolations(document.body);
  });

  it('renders nothing without a job', () => {
    render(SourcePanel, {});
    expect(screen.queryByRole('heading')).toBeNull();
  });
});
