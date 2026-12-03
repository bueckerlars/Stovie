import { render, screen, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';

vi.mock('$app/navigation', () => ({ goto: vi.fn(), replaceState: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));

import { goto } from '$app/navigation';
import { ApiError, api, type SharedView } from '$lib/api';
import { session } from '../session.svelte';
import SharedRecipe from './shared-recipe.svelte';

const view = (over: Partial<SharedView> = {}, id: string | null = null): SharedView => ({
  kind: 'public',
  logged_in: false,
  recipe: {
    id,
    title: 'Omas Apfelkuchen',
    description: 'Saftig.',
    servings: 4,
    prep_min: 20,
    cook_min: 45,
    ingredients: [
      {
        raw_text: '3 Äpfel',
        quantity: 3,
        quantity_max: null,
        unit: null,
        name: 'Äpfel',
        note: null,
        group: null
      }
    ],
    scaled_ingredients: null,
    steps: ['Äpfel schneiden.', 'Backen.'],
    tags: ['Backen'],
    source_url: null,
    source_text: 'Oma',
    note: null,
    images: [],
    step_images: [null, null]
  },
  ...over
});

beforeEach(() => {
  vi.restoreAllMocks();
  vi.mocked(goto).mockClear();
  session.user = null;
});

describe('SharedRecipe', () => {
  it('offers cook mode to guests', async () => {
    vi.spyOn(api.shares, 'view').mockResolvedValue(view());
    render(SharedRecipe, { slug: 'oma' });
    expect(await screen.findByRole('link', { name: 'Kochen starten' })).toHaveAttribute(
      'href',
      '/s/oma/cook'
    );
  });

  it('shows a calm read-only page to guests, with noindex and no edit or open button', async () => {
    vi.spyOn(api.shares, 'view').mockResolvedValue(view());
    const { container } = render(SharedRecipe, { slug: 'oma' });
    expect(await screen.findByRole('heading', { name: 'Omas Apfelkuchen' })).toBeInTheDocument();
    expect(screen.getByText('Mit Stovie geteilt')).toBeInTheDocument();
    expect(screen.getByText('Äpfel schneiden.')).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: 'Im Rezept öffnen' })).toBeNull();
    expect(document.head.querySelector('meta[name="robots"]')).toHaveAttribute(
      'content',
      'noindex'
    );
    await expectNoA11yViolations(container);
  });

  it('offers members the recipe itself', async () => {
    session.user = { id: 'u' } as never;
    vi.spyOn(api.shares, 'view').mockResolvedValue(view({ logged_in: true }, 'r1'));
    render(SharedRecipe, { slug: 'oma' });
    expect(await screen.findByRole('link', { name: 'Im Rezept öffnen' })).toHaveAttribute(
      'href',
      '/recipes/r1'
    );
    expect(screen.queryByRole('link', { name: /Mitarbeiten/ })).toBeNull();
  });

  it('asks the server to scale when the portions change', async () => {
    const get = vi.spyOn(api.shares, 'view').mockResolvedValue(view());
    render(SharedRecipe, { slug: 'oma' });
    await userEvent.click(await screen.findByRole('button', { name: 'Mehr Portionen' }));
    await waitFor(() => expect(get).toHaveBeenLastCalledWith('oma', 5));
  });

  it('redirects to the login on login_required', async () => {
    vi.spyOn(api.shares, 'view').mockRejectedValue(
      new ApiError(401, { code: 'login_required', status: 401 })
    );
    render(SharedRecipe, { slug: 'intern' });
    await waitFor(() => expect(goto).toHaveBeenCalledWith('/login?next=%2Fs%2Fintern'));
  });

  it('explains an unknown or expired link', async () => {
    vi.spyOn(api.shares, 'view').mockRejectedValue(
      new ApiError(404, { code: 'not_found', status: 404 })
    );
    const { container } = render(SharedRecipe, { slug: 'weg' });
    expect(
      await screen.findByRole('heading', { name: 'Dieser Link ist ungültig oder abgelaufen.' })
    ).toBeInTheDocument();
    await expectNoA11yViolations(container);
  });
});
