import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../../test-utils/a11y';
import Harness from './split-button.test-harness.svelte';

describe('SplitButton', () => {
  it('links with the main part and has no a11y violations', async () => {
    const { container } = render(Harness);
    expect(screen.getByRole('link', { name: 'Neues Rezept' })).toHaveAttribute(
      'href',
      '/recipes/new'
    );
    await expectNoA11yViolations(container);
  });

  it('opens the menu from the chevron part, also by keyboard', async () => {
    render(Harness);
    const user = userEvent.setup();
    const chevron = screen.getByRole('button', { name: 'Weitere Möglichkeiten' });
    await user.click(chevron);
    expect(await screen.findByText('Von Link importieren …')).toBeInTheDocument();
    await user.keyboard('{Escape}');
    await vi.waitFor(() => expect(screen.queryByText('Von Link importieren …')).toBeNull());
    chevron.focus();
    await user.keyboard('{Enter}');
    expect(await screen.findByText('Von Link importieren …')).toBeInTheDocument();
  });
});
