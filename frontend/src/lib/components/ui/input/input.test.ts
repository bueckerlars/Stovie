import { render, screen, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import Input from './input.svelte';

const options = () =>
  screen.queryAllByRole('option', { hidden: true }).map((o) => o.textContent?.trim());

describe('Input with suggestions', () => {
  it('asks once after a pause and takes a suggestion by keyboard or click', async () => {
    const user = userEvent.setup();
    const suggest = vi.fn(async () => ['Zucchini', 'Zucker']);
    render(Input, { 'aria-label': 'Zutat', suggest });
    const input = screen.getByRole('combobox');
    await user.type(input, 'zuc');
    await waitFor(() => expect(options()).toEqual(['Zucchini', 'Zucker']));
    expect(suggest.mock.calls).toEqual([['zuc']]);
    await user.keyboard('{ArrowDown}{Enter}');
    expect(input).toHaveValue('Zucchini');
    await waitFor(() => expect(options()).toEqual([]));

    await user.type(input, 'x');
    await user.click(await screen.findByText('Zucker', { selector: '[role=option]' }));
    expect(input).toHaveValue('Zucker');
    expect(input).toHaveFocus();
  });

  it('keeps the typed text on Enter and survives a failing request', async () => {
    const user = userEvent.setup();
    const suggest = vi
      .fn()
      .mockResolvedValueOnce(['Zucker'])
      .mockRejectedValue(new Error('offline'));
    render(Input, { 'aria-label': 'Zutat', suggest });
    const input = screen.getByRole('combobox');
    await user.type(input, 'zuck');
    await screen.findByText('Zucker', { selector: '[role=option]' });
    await user.keyboard('{Enter}');
    expect(input).toHaveValue('zuck');
    await user.type(input, 'x');
    await waitFor(() => expect(suggest).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(options()).toEqual([]));
  });

  it('is a plain text box without them', () => {
    render(Input, { 'aria-label': 'Titel' });
    expect(screen.getByRole('textbox')).not.toHaveAttribute('aria-expanded');
  });
});
