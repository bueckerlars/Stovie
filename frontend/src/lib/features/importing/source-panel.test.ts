import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, type ImportJobDetail, type ImportSource, type RecipeInput } from '$lib/api';
import SourcePanel from './source-panel.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));

import { goto } from '$app/navigation';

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

  it('shows what a generated recipe was asked for and asks again', async () => {
    const request = {
      ingredients: ['Möhren', 'Reis'],
      cuisine: 'indisch',
      max_minutes: 30,
      servings: 2,
      diet: 'vegan' as const,
      extra_items: 0,
      avoid_titles: ['a', 'b', 'c', 'd', 'e']
    };
    const job = { id: 'j1', status: 'review', title: 'Curry', sources: [], request };
    const edited = { title: 'Mein Curry' } as RecipeInput;
    const refine = vi
      .spyOn(api.importing, 'refine')
      .mockResolvedValue({ id: 'j2' } as ImportJobDetail);
    const generate = vi
      .spyOn(api.importing, 'generate')
      .mockResolvedValue({ id: 'j3' } as ImportJobDetail);
    const user = userEvent.setup();
    render(SourcePanel, { job: job as unknown as ImportJobDetail, draft: () => edited });
    expect(screen.getByText('Möhren, Reis')).toBeInTheDocument();
    expect(screen.getByText(/Küche: indisch · vegan · .* · nur Vorhandenes/)).toBeInTheDocument();
    await expectNoA11yViolations(document.body);

    await user.click(screen.getByRole('button', { name: 'Verfeinern' }));
    expect(screen.getByRole('alert')).toBeInTheDocument();
    expect(refine).not.toHaveBeenCalled();
    await user.type(screen.getByLabelText('Was soll anders sein?'), 'schärfer{Enter}');
    expect(refine).toHaveBeenCalledWith('j1', edited, 'schärfer');
    await vi.waitFor(() =>
      expect(goto).toHaveBeenCalledWith('/recipes/new?import=j2', { replaceState: true })
    );

    await user.click(screen.getByRole('button', { name: 'Anderer Vorschlag' }));
    expect(generate).toHaveBeenCalledWith({
      ...request,
      avoid_titles: ['b', 'c', 'd', 'e', 'Curry'],
      replaces: 'j1'
    });
  });

  it('downloads a PDF without leaving the page', async () => {
    const blob = vi.spyOn(api.importing, 'sourceBlob').mockRejectedValue(new Error('offline'));
    const job = { sources: [source({ kind: 'pdf', url: '/api/v1/imports/sources/p' })] };
    render(SourcePanel, { job: job as ImportJobDetail });
    const link = screen.getByRole('link', { name: 'PDF herunterladen' });
    const click = new MouseEvent('click', { bubbles: true, cancelable: true });
    link.dispatchEvent(click);
    expect(click.defaultPrevented).toBe(true);
    expect(blob).toHaveBeenCalledWith('/api/v1/imports/sources/p');
    expect(await screen.findByRole('alert')).toBeInTheDocument();
  });
});
