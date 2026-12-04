import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { beforeNavigate } from '$app/navigation';
import CookView from './cook-view.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn(), beforeNavigate: vi.fn() }));

const recipe = {
  title: 'Suppe',
  servings: null,
  steps: ['Schneiden.', 'Kochen.', 'Essen.'],
  ingredients: [],
  scaled_ingredients: null
};

describe('CookView back navigation', () => {
  it('asks only when there is something to lose', async () => {
    render(CookView, { load: async () => recipe, backHref: '/' });
    const next = await screen.findByRole('button', { name: 'Weiter' });
    const guard = vi.mocked(beforeNavigate).mock.calls[0][0];
    const back = () => {
      const cancel = vi.fn();
      guard({ type: 'popstate', cancel } as never);
      return cancel;
    };
    expect(back()).not.toHaveBeenCalled();
    await userEvent.click(next);
    expect(back()).toHaveBeenCalled();
    expect(await screen.findByText('Kochansicht verlassen?')).toBeInTheDocument();
  });
});
