import { render, screen, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, type PantryHit } from '$lib/api';
import { capabilities } from '../capabilities.svelte';
import { takePantry } from '../contracts';
import CookFinder from './cook-finder.svelte';
import { savePantry } from './pantry';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));

import { goto } from '$app/navigation';

const hit = (title: string, have: number, missing: string[]): PantryHit => ({
  recipe: {
    id: title,
    title,
    prep_min: 10,
    cook_min: 20,
    cover_image_url: null,
    is_owner: true,
    created_by_name: null
  },
  have,
  need: have + missing.length,
  missing
});

describe('CookFinder', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    sessionStorage.clear();
    vi.spyOn(api.recipes, 'tags').mockResolvedValue({ items: [], next_cursor: null });
    vi.spyOn(api.ingredients, 'suggest').mockResolvedValue([]);
  });

  it('searches a pasted list once and shows what is missing', async () => {
    const search = vi
      .spyOn(api.discovery, 'search')
      .mockResolvedValue({ items: [hit('Suppe', 8, ['Sahne', 'Thymian'])], substitutes_id: null });
    const poll = vi.spyOn(api.discovery, 'substitutes');
    render(CookFinder);
    expect(screen.getByText('Was ist im Kühlschrank?')).toBeInTheDocument();
    const user = userEvent.setup();
    await user.click(screen.getByLabelText('Vorhandene Zutaten'));
    await user.paste('Möhren\nReis, Lauch');
    expect(await screen.findByRole('link', { name: 'Suppe' })).toBeInTheDocument();
    expect(search).toHaveBeenCalledTimes(1);
    expect(search.mock.calls[0][0].ingredients).toEqual(['Möhren', 'Reis', 'Lauch']);
    expect(screen.getByText('8/10')).toBeInTheDocument();
    expect(screen.getByText('fehlt: Sahne, Thymian')).toBeInTheDocument();
    expect(poll).not.toHaveBeenCalled();
    await expectNoA11yViolations(document.body);
  });

  it('adds substitutes when the worker has them and keeps the order', async () => {
    savePantry(undefined, ['Möhren']);
    vi.spyOn(api.discovery, 'search').mockResolvedValue({
      items: [hit('A', 1, ['Sahne']), hit('B', 1, ['Sahne'])],
      substitutes_id: 's1'
    });
    vi.spyOn(api.discovery, 'substitutes')
      .mockResolvedValueOnce({ status: 'running', items: [] })
      .mockResolvedValue({
        status: 'done',
        items: [{ recipe_id: 'B', missing: 'Sahne', substitute: 'Joghurt' }]
      });
    render(CookFinder);
    expect(await screen.findAllByText('fehlt: Sahne')).toHaveLength(2);
    await waitFor(
      () => expect(screen.getByText('fehlt: Sahne (Ersatz: Joghurt)')).toBeInTheDocument(),
      { timeout: 4000 }
    );
    expect(screen.getAllByRole('link').map((l) => l.textContent?.trim())).toEqual(['A', 'B']);
  });

  it('says so when nothing fits or the search fails', async () => {
    savePantry(undefined, ['Einhorn']);
    const search = vi
      .spyOn(api.discovery, 'search')
      .mockResolvedValue({ items: [], substitutes_id: null });
    const { unmount } = render(CookFinder);
    expect(await screen.findByText('Dazu passt noch kein Rezept')).toBeInTheDocument();
    unmount();
    search.mockRejectedValue(new Error('offline'));
    render(CookFinder);
    expect(await screen.findByRole('alert')).toBeInTheDocument();
  });

  it('hands the ingredients over to the model, if there is one', async () => {
    savePantry(undefined, ['Lauch']);
    vi.spyOn(api.discovery, 'search').mockResolvedValue({ items: [], substitutes_id: null });
    const { unmount } = render(CookFinder);
    expect(screen.queryByRole('button', { name: /Mit KI/ })).toBeNull();
    unmount();
    capabilities.current = { 'ai.generate': true };
    render(CookFinder);
    await userEvent.setup().click(screen.getByRole('button', { name: /Mit KI/ }));
    expect(goto).toHaveBeenCalledWith('/');
    expect(takePantry()).toEqual(['Lauch']);
    capabilities.current = {};
  });
});
