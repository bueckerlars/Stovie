import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../../test-utils/a11y';
import Slider from './slider.svelte';

describe('Slider', () => {
  it('renders a labelled slider with its value and has no a11y violations', async () => {
    const { container } = render(Slider, { label: 'Maximale Zeit', value: 45, min: 5, max: 180 });
    const thumb = screen.getByRole('slider', { name: 'Maximale Zeit' });
    expect(thumb).toHaveAttribute('aria-valuenow', '45');
    expect(thumb).toHaveAttribute('aria-valuemin', '5');
    expect(thumb).toHaveAttribute('aria-valuemax', '180');
    await expectNoA11yViolations(container);
  });

  it('changes the value in steps with the keyboard', async () => {
    const onValueChange = vi.fn();
    render(Slider, { label: 'Zeit', value: 45, min: 5, max: 180, step: 5, onValueChange });
    screen.getByRole('slider').focus();
    await userEvent.keyboard('{ArrowRight}');
    expect(onValueChange).toHaveBeenLastCalledWith(50);
    await userEvent.keyboard('{ArrowLeft}{ArrowLeft}');
    expect(onValueChange).toHaveBeenLastCalledWith(40);
    await userEvent.keyboard('{End}');
    expect(onValueChange).toHaveBeenLastCalledWith(180);
  });
});
