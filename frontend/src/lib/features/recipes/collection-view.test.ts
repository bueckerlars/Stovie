import { render, screen } from '@testing-library/svelte';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { api } from '$lib/api';
import { capabilities } from '../capabilities.svelte';
import CollectionView from './collection-view.svelte';

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(api.recipes, 'tags').mockResolvedValue({ items: [] } as never);
  vi.spyOn(api.recipes, 'list').mockResolvedValue({ items: [], next_cursor: null } as never);
  window.matchMedia ??= ((q: string) => ({
    matches: true,
    media: q,
    addEventListener() {},
    removeEventListener() {}
  })) as never;
});

const chevron = () => screen.queryByRole('button', { name: /Weitere Möglichkeiten/ });

describe('CollectionView create button', () => {
  it('is a plain link without import capability', () => {
    capabilities.current = {};
    render(CollectionView);
    expect(screen.getAllByRole('link', { name: 'Neues Rezept' })[0]).toHaveAttribute(
      'href',
      '/recipes/new'
    );
    expect(chevron()).toBeNull();
  });

  it('gets the chevron menu when a feature contributes an entry', () => {
    capabilities.current = { 'recipes.import_url': true };
    render(CollectionView);
    expect(chevron()).toBeInTheDocument();
  });
});
