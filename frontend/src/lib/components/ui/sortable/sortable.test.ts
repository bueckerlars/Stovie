import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { createRawSnippet } from 'svelte';
import { describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../../test-utils/a11y';
import Sortable from './sortable.svelte';

const row = createRawSnippet((item: () => string) => ({
  render: () => `<span>${item()}</span>`
}));

describe('Sortable', () => {
  it('moves a row with the arrow keys and has no a11y violations', async () => {
    const onmove = vi.fn();
    const { container } = render(
      Sortable as never,
      {
        items: ['a', 'b', 'c'],
        key: (i: string) => i,
        itemLabel: 'Zutat',
        onmove,
        row
      } as never
    );
    const user = userEvent.setup();
    screen.getByRole('button', { name: /Zutat 2 verschieben/ }).focus();
    await user.keyboard('{ArrowDown}');
    expect(onmove).toHaveBeenCalledWith(1, 2);
    await user.keyboard('{ArrowUp}{ArrowUp}');
    expect(onmove).toHaveBeenLastCalledWith(1, 0);
    await expectNoA11yViolations(container);
  });
});
