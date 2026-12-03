import { fireEvent, render, screen } from '@testing-library/svelte';
import { describe, expect, it, vi } from 'vitest';
import StepText from './step-text.svelte';

describe('StepText', () => {
  it('starts a timer from a time mention, with the chosen bound of a range', async () => {
    const onstart = vi.fn();
    render(StepText, { text: '10 - 15 Minuten gehen lassen', onstart });
    await fireEvent.click(screen.getByRole('button', { name: '10 - 15 Minuten' }));
    await fireEvent.click(await screen.findByRole('button', { name: '15:00' }));
    await fireEvent.click(screen.getByRole('button', { name: '1 Minute mehr' }));
    await fireEvent.click(screen.getByRole('button', { name: 'Timer starten' }));
    expect(onstart).toHaveBeenCalledWith(
      '10 - 15 Minuten',
      960,
      expect.any(HTMLElement),
      expect.any(Function)
    );
  });

  it('only highlights without a handler', () => {
    render(StepText, { text: '10 Minuten' });
    expect(screen.queryByRole('button')).toBeNull();
  });
});
