import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import type { RecipeListItem } from '$lib/api';
import RecipeCard from './recipe-card.svelte';
import IngredientList from '$lib/components/patterns/ingredient-list.svelte';
import { displayLines } from '$lib/utils/display';

const recipe: RecipeListItem = {
  id: 'r1',
  title: 'Shakshuka mit Feta',
  description: null,
  servings: 2,
  prep_min: 10,
  cook_min: 25,
  tags: ['Frühstück', 'Vegetarisch', 'Schnell'],
  is_favorite: false,
  created_at: '2026-11-01T10:00:00Z',
  cover_image_url: null,
  visibility: 'public',
  is_owner: true,
  created_by_name: 'Lars'
};

describe('RecipeCard', () => {
  it('links to the recipe, shows the total time and two tags, and has no a11y violations', async () => {
    const { container } = render(RecipeCard, { recipe, onfavorite: vi.fn() });
    expect(screen.getByRole('link', { name: 'Shakshuka mit Feta' })).toHaveAttribute(
      'href',
      '/recipes/r1'
    );
    expect(screen.getByText('35 min')).toBeInTheDocument();
    expect(screen.getByText('Frühstück')).toBeInTheDocument();
    expect(screen.queryByText('Schnell')).not.toBeInTheDocument();
    await expectNoA11yViolations(container);
  });

  it("names the author of other people's recipes", async () => {
    const { container } = render(RecipeCard, {
      recipe: { ...recipe, is_owner: false },
      onfavorite: vi.fn()
    });
    expect(screen.getByText('von Lars')).toBeInTheDocument();
    expect(screen.queryByText('Privat')).not.toBeInTheDocument();
    await expectNoA11yViolations(container);
  });

  it('marks own private recipes', () => {
    render(RecipeCard, { recipe: { ...recipe, visibility: 'private' }, onfavorite: vi.fn() });
    expect(screen.getByText('Privat')).toBeInTheDocument();
    expect(screen.queryByText('von Lars')).not.toBeInTheDocument();
  });

  it('toggles the favourite', async () => {
    const onfavorite = vi.fn();
    render(RecipeCard, { recipe, onfavorite, view: 'list' });
    await userEvent.setup().click(screen.getByRole('button', { name: 'Als Favorit markieren' }));
    expect(onfavorite).toHaveBeenCalledWith(recipe, true);
  });
});

describe('IngredientList', () => {
  it('shows scaled quantities and ticks lines off', async () => {
    const lines = displayLines({
      ingredients: [],
      scaled_ingredients: [
        { display: '8 Eier', quantity: '8', unit: null, name: 'Eier', note: null, group: 'Soße' },
        {
          display: '160 g Feta',
          quantity: '160',
          unit: 'g',
          name: 'Feta',
          note: 'zerbröselt',
          group: 'Soße'
        }
      ]
    });
    const ontoggle = vi.fn();
    const { container } = render(IngredientList, { lines, checkable: true, ontoggle });
    expect(screen.getByText('Soße')).toBeInTheDocument();
    expect(screen.getByText('160 g')).toBeInTheDocument();
    await userEvent.setup().click(screen.getByRole('checkbox', { name: /Eier/ }));
    expect(ontoggle).toHaveBeenCalled();
    await expectNoA11yViolations(container);
  });
});
