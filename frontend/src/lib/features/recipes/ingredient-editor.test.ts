import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { api } from '$lib/api';
import IngredientEditor from './ingredient-editor.svelte';

describe('IngredientEditor quick add', () => {
  it('keeps the cursor in the empty input after Enter so the next ingredient can be typed', async () => {
    let finish!: () => void;
    vi.spyOn(api.ingredients, 'parse').mockImplementation(
      () =>
        new Promise((resolve) => {
          finish = () => resolve({ items: [{ name: 'Mehl' }] } as never);
        })
    );
    render(IngredientEditor, { rows: [] });
    const user = userEvent.setup();
    const input = screen.getByLabelText('Zutat eingeben');
    await user.type(input, 'Mehl{Enter}');
    // Still parsing: the input must not lose focus (a disabled input would).
    expect(input).toHaveFocus();
    expect(input).toHaveValue('');
    finish();
    expect(await screen.findByLabelText('Zutat, Zeile 1')).toHaveValue('Mehl');
    expect(input).toHaveFocus();
    await user.type(input, 'Salz');
    expect(input).toHaveValue('Salz');
  });

  it('suggests catalogue names for a line', async () => {
    const suggest = vi.spyOn(api.ingredients, 'suggest').mockResolvedValue(['Zucchini']);
    vi.spyOn(api.ingredients, 'parse').mockResolvedValue({ items: [{ name: 'x' }] } as never);
    render(IngredientEditor, { rows: [] });
    const user = userEvent.setup();
    await user.type(screen.getByLabelText('Zutat eingeben'), 'x{Enter}');
    const name = await screen.findByLabelText('Zutat, Zeile 1');
    await user.clear(name);
    await user.type(name, 'zuchini');
    await user.click(await screen.findByText('Zucchini', { selector: '[role=option]' }));
    expect(name).toHaveValue('Zucchini');
    expect(suggest).toHaveBeenCalledWith('zuchini');
  });
});
