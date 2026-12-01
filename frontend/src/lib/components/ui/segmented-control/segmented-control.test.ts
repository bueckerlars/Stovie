import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { expectNoA11yViolations } from '../../../../test-utils/a11y';
import SegmentedControl from './segmented-control.svelte';

const options = [
  { value: 'grid', label: 'Raster', icon: 'layout-grid', iconOnly: true },
  { value: 'list', label: 'Liste', icon: 'list', iconOnly: true }
] as const;

describe('SegmentedControl', () => {
  it('renders a labelled radiogroup with the selected option checked', async () => {
    const { container } = render(SegmentedControl, { value: 'grid', options, label: 'Ansicht' });
    expect(screen.getByRole('radiogroup', { name: 'Ansicht' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'Raster' })).toHaveAttribute('aria-checked', 'true');
    expect(screen.getByRole('radio', { name: 'Liste' })).toHaveAttribute('aria-checked', 'false');
    await expectNoA11yViolations(container);
  });

  it('shows text options and moves the selection with arrow keys', async () => {
    render(SegmentedControl, {
      value: 'all',
      label: 'Rezepte anzeigen',
      options: [
        { value: 'all', label: 'Alle' },
        { value: 'mine', label: 'Meine' }
      ]
    });
    screen.getByRole('radio', { name: 'Alle' }).focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(screen.getByRole('radio', { name: 'Meine' })).toHaveAttribute('aria-checked', 'true');
    await userEvent.keyboard('{ArrowLeft}');
    expect(screen.getByRole('radio', { name: 'Alle' })).toHaveAttribute('aria-checked', 'true');
  });
});
