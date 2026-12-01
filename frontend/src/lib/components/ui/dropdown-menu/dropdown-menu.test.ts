import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import Harness from './dropdown-menu.test-harness.svelte';

describe('DropdownMenu', () => {
  it('aligns to the trigger start and renders label, destructive item and radio state', async () => {
    render(Harness);
    await userEvent.click(screen.getByRole('button', { name: 'Menü' }));
    const menu = await screen.findByRole('menu', { hidden: true });
    expect(menu).toHaveAttribute('data-align', 'start');
    expect(menu).toHaveClass('bg-popover');
    expect(screen.getByText('Ansicht', { exact: true })).toBeInTheDocument();
    const del = screen.getByText('Löschen');
    expect(del).toHaveAttribute('data-variant', 'destructive');
    expect(screen.getByText('Raster').closest('[role=menuitemradio]')).toHaveAttribute(
      'aria-checked',
      'true'
    );
  });
});
