import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError, api } from '$lib/api';
import RecipeForm from './recipe-form.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(api.recipes, 'tags').mockResolvedValue({ items: [] } as never);
  Element.prototype.scrollIntoView = vi.fn();
});

const save = () => screen.getAllByRole('button', { name: 'Speichern' })[0];

describe('RecipeForm save errors', () => {
  it('flags a missing title before sending and focuses it', async () => {
    const create = vi.spyOn(api.recipes, 'create');
    render(RecipeForm, { mode: 'create' });
    await userEvent.click(save());
    expect(await screen.findByRole('alert')).toHaveTextContent('Gib dem Rezept einen Titel.');
    const title = screen.getByLabelText('Titel');
    expect(title).toHaveAttribute('aria-invalid', 'true');
    expect(title).toHaveAccessibleDescription('Gib dem Rezept einen Titel.');
    expect(title).toHaveFocus();
    expect(create).not.toHaveBeenCalled();
  });

  it('shows server field problems inline and focuses the first one', async () => {
    vi.spyOn(api.recipes, 'create').mockRejectedValue(
      new ApiError(422, { code: 'invalid_source_url', status: 422 })
    );
    render(RecipeForm, { mode: 'create' });
    const user = userEvent.setup();
    await user.type(screen.getByLabelText('Titel'), 'Suppe');
    await user.click(save());
    const url = screen.getByLabelText('Quelle (Link)');
    expect(await screen.findByRole('alert')).toHaveTextContent('http:// oder https://');
    expect(url).toHaveAttribute('aria-invalid', 'true');
    expect(url).toHaveFocus();
  });
});
