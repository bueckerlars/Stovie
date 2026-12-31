import { render, screen, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import ChipInput from './chip-input.svelte';

const suggestions = ['Backen', 'Brot', 'Vegan'];
const options = () =>
  screen.queryAllByRole('option', { hidden: true }).map((o) => o.textContent?.trim());

describe('ChipInput', () => {
  it('suggests only while typing and takes a suggestion by keyboard or click', async () => {
    const user = userEvent.setup();
    render(ChipInput, { value: [], id: 'tags', suggestions });
    const input = screen.getByRole('combobox');
    await user.click(input);
    expect(options()).toEqual([]);

    await user.type(input, 'b');
    // The popover renders into a portal, a tick later.
    await waitFor(() => expect(options()).toEqual(['Backen', 'Brot']));
    await user.keyboard('{ArrowDown}{Enter}');
    expect(screen.getByRole('button', { name: 'Tag Backen entfernen' })).toBeInTheDocument();

    await user.type(input, 'veg');
    await user.click(await screen.findByText('Vegan', { selector: '[role=option]' }));
    expect(screen.getByRole('button', { name: 'Tag Vegan entfernen' })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Tag veg entfernen' })).toBeNull();

    await user.type(input, 'br');
    await screen.findByText('Brot', { selector: '[role=option]' });
    await user.keyboard('{Escape}');
    await waitFor(() => expect(options()).toEqual([]));
    await user.keyboard('{Enter}');
    expect(screen.getByRole('button', { name: 'Tag br entfernen' })).toBeInTheDocument();
  });

  it('splits a pasted list at commas and line breaks', async () => {
    const user = userEvent.setup();
    render(ChipInput, { value: [], id: 'pantry', itemLabel: 'Zutat' });
    await user.click(screen.getByRole('combobox'));
    await user.paste('Möhren, Lauch\nReis\r\nmöhren\n');
    expect(screen.getAllByRole('button').map((b) => b.getAttribute('aria-label'))).toEqual([
      'Zutat Möhren entfernen',
      'Zutat Lauch entfernen',
      'Zutat Reis entfernen'
    ]);
  });

  it('shows what the server suggests as it is, typos included', async () => {
    const user = userEvent.setup();
    render(ChipInput, { value: [], id: 'pantry', suggest: async () => ['Zucchini'] });
    await user.type(screen.getByRole('combobox'), 'zuchini');
    await waitFor(() => expect(options()).toEqual(['Zucchini']));
  });
});
