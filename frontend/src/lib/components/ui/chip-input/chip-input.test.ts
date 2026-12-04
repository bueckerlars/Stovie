import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import ChipInput from './chip-input.svelte';

const suggestions = ['Backen', 'Brot', 'Vegan'];
const options = () => screen.queryAllByRole('option').map((o) => o.textContent?.trim());

describe('ChipInput', () => {
  it('suggests only while typing and takes a suggestion by keyboard or click', async () => {
    const user = userEvent.setup();
    render(ChipInput, { value: [], id: 'tags', suggestions });
    const input = screen.getByRole('combobox');
    await user.click(input);
    expect(options()).toEqual([]);

    await user.type(input, 'b');
    expect(options()).toEqual(['Backen', 'Brot']);
    await user.keyboard('{ArrowDown}{Enter}');
    expect(screen.getByRole('button', { name: 'Tag Backen entfernen' })).toBeInTheDocument();

    await user.type(input, 'veg');
    await user.click(screen.getByRole('option', { name: 'Vegan' }));
    expect(screen.getByRole('button', { name: 'Tag Vegan entfernen' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Tag veg entfernen' })).toBeNull();

    await user.type(input, 'br{Escape}');
    expect(options()).toEqual([]);
    await user.keyboard('{Enter}');
    expect(screen.getByRole('button', { name: 'Tag br entfernen' })).toBeInTheDocument();
  });
});
