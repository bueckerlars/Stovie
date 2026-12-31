import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ApiError, api } from '$lib/api';
import { carryDraft, takeCarried } from './draft-carry';
import { emptyValues } from './form-model';
import RecipeForm from './recipe-form.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));

import { goto } from '$app/navigation';

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(api.recipes, 'tags').mockResolvedValue({ items: [] } as never);
  vi.mocked(goto).mockClear();
  Element.prototype.scrollIntoView = vi.fn();
});

const save = () => screen.getAllByRole('button', { name: 'Speichern' })[0];

describe('RecipeForm save errors', () => {
  it('flags a missing title before sending and focuses it', async () => {
    const create = vi.spyOn(api.recipes, 'create');
    render(RecipeForm, { mode: 'create' });
    await userEvent.click(save());
    expect(await screen.findByRole('alert')).toHaveTextContent('Gib dem Rezept einen Titel.');
    const title = screen.getByLabelText('Titel');
    expect(title).toHaveAttribute('aria-invalid', 'true');
    expect(title).toHaveAccessibleDescription('Gib dem Rezept einen Titel.');
    expect(title).toHaveFocus();
    expect(create).not.toHaveBeenCalled();
  });

  it('shows server field problems inline and focuses the first one', async () => {
    vi.spyOn(api.recipes, 'create').mockRejectedValue(
      new ApiError(422, { code: 'invalid_source_url', status: 422 })
    );
    render(RecipeForm, { mode: 'create' });
    const user = userEvent.setup();
    await user.type(screen.getByLabelText('Titel'), 'Suppe');
    await user.click(save());
    const url = screen.getByLabelText('Quelle (Link)');
    expect(await screen.findByRole('alert')).toHaveTextContent('http:// oder https://');
    expect(url).toHaveAttribute('aria-invalid', 'true');
    expect(url).toHaveFocus();
  });
});

describe('RecipeForm visibility', () => {
  const stored = (over = {}) =>
    ({
      id: 'r1',
      title: 'Suppe',
      description: null,
      servings: null,
      prep_min: null,
      cook_min: null,
      ingredients: [],
      steps: [],
      tags: [],
      source_url: null,
      source_text: null,
      images: [],
      visibility: 'private',
      is_owner: true,
      ...over
    }) as never;

  it('creates private by default and public when chosen', async () => {
    const create = vi.spyOn(api.recipes, 'create').mockResolvedValue({ id: 'n' } as never);
    render(RecipeForm, { mode: 'create' });
    const user = userEvent.setup();
    expect(screen.getByRole('radio', { name: 'Privat' })).toBeChecked();
    await user.type(screen.getByLabelText('Titel'), 'Suppe');
    await user.click(screen.getByRole('radio', { name: 'Öffentlich' }));
    await user.click(save());
    expect(create).toHaveBeenCalledWith(expect.objectContaining({ visibility: 'public' }));
  });

  it('calls setVisibility after saving an edit only when it changed', async () => {
    vi.spyOn(api.recipes, 'get').mockResolvedValue(stored());
    const update = vi.spyOn(api.recipes, 'update').mockResolvedValue(stored());
    const setVisibility = vi.spyOn(api.recipes, 'setVisibility').mockResolvedValue(stored());
    render(RecipeForm, { mode: 'edit', id: 'r1' });
    const user = userEvent.setup();
    await user.click(await screen.findByRole('radio', { name: 'Öffentlich' }));
    await user.click(save());
    expect(update).toHaveBeenCalled();
    expect(update.mock.calls[0][1]).not.toHaveProperty('visibility');
    expect(setVisibility).toHaveBeenCalledWith('r1', 'public');
  });

  it('does not touch visibility when unchanged', async () => {
    vi.spyOn(api.recipes, 'get').mockResolvedValue(stored({ visibility: 'public' }));
    vi.spyOn(api.recipes, 'update').mockResolvedValue(stored());
    const setVisibility = vi.spyOn(api.recipes, 'setVisibility');
    render(RecipeForm, { mode: 'edit', id: 'r1' });
    await screen.findByRole('radio', { name: 'Öffentlich' });
    await userEvent.click(save());
    expect(setVisibility).not.toHaveBeenCalled();
  });

  it('redirects non-owners to the detail page', async () => {
    vi.spyOn(api.recipes, 'get').mockResolvedValue(stored({ is_owner: false }));
    render(RecipeForm, { mode: 'edit', id: 'r1' });
    await vi.waitFor(() =>
      expect(goto).toHaveBeenCalledWith('/recipes/[id]', { replaceState: true })
    );
  });
});

describe('RecipeForm link import', () => {
  it('prefills from the import job, saves by confirming it and says where it came from', async () => {
    const importJob = {
      id: 'j1',
      sources: [],
      draft: {
        title: 'Carbonara',
        description: null,
        servings: 4,
        prep_min: null,
        cook_min: null,
        ingredients: [{ name: 'Ei' }],
        steps: ['Kochen'],
        tags: [],
        source_url: 'https://example.org/c',
        source_text: null,
        note: null,
        origin: 'import_url'
      },
      image_url: 'https://example.org/c.jpg',
      duplicate_of: null
    } as never;
    const confirm = vi.spyOn(api.importing, 'confirm').mockResolvedValue({ id: 'r1' });
    const user = userEvent.setup();
    render(RecipeForm, { mode: 'create', importJob });
    expect(screen.getByLabelText('Titel')).toHaveValue('Carbonara');
    expect(screen.getByText(/Rezept erkannt auf example\.org/)).toHaveTextContent(
      'Bitte prüfen und speichern.'
    );
    await user.click(screen.getByRole('button', { name: 'Nicht übernehmen' }));
    await user.click(save());
    await vi.waitFor(() => expect(confirm).toHaveBeenCalled());
    expect(confirm.mock.calls[0][0]).toBe('j1');
    expect(confirm.mock.calls[0][1]).toMatchObject({ title: 'Carbonara' });
    expect(confirm.mock.calls[0][2]).toBe(false);
  });

  it('says that a generated recipe is invented', () => {
    const importJob = {
      id: 'j1',
      source_type: 'generate',
      sources: [],
      draft: { title: 'Curry', ingredients: [], steps: [], tags: [], origin: 'ai_generated' },
      image_url: null,
      duplicate_of: null
    } as never;
    render(RecipeForm, { mode: 'create', importJob });
    expect(screen.getByText(/Die KI hat dieses Rezept erfunden/)).toBeInTheDocument();
    expect(screen.queryByText(/Rezept erkannt/)).toBeNull();
  });

  it('starts empty without an import', () => {
    render(RecipeForm, { mode: 'create' });
    expect(screen.getByLabelText('Titel')).toHaveValue('');
    expect(screen.queryByText(/Rezept erkannt/)).toBeNull();
  });
});

describe('RecipeForm with an import', () => {
  const importJob = (id = 'j1', title = 'Curry') =>
    ({
      id,
      source_type: 'generate',
      sources: [],
      draft: { title, ingredients: [], steps: [], tags: [], origin: 'ai_generated' },
      image_url: null,
      duplicate_of: null
    }) as never;

  it('continues in the editor when only the visibility failed', async () => {
    const confirm = vi.spyOn(api.importing, 'confirm').mockResolvedValue({ id: 'r1' });
    vi.spyOn(api.recipes, 'setVisibility').mockRejectedValue(new Error('offline'));
    const user = userEvent.setup();
    vi.spyOn(api.recipes, 'addImage').mockRejectedValue(new Error('offline'));
    carryDraft({
      from: 'j0',
      to: 'j1',
      refined: true,
      values: emptyValues(),
      pending: [{ id: 'new-1', url: 'blob:x', blob: new Blob() }],
      visibility: 'private'
    });
    const { unmount } = render(RecipeForm, { mode: 'create', importJob: importJob() });
    await user.click(screen.getByRole('radio', { name: /Öffentlich/ }));
    await user.click(save());
    await vi.waitFor(() =>
      expect(goto).toHaveBeenCalledWith(expect.stringMatching(/recipes\/.*\/edit/))
    );
    expect(confirm).toHaveBeenCalledTimes(1);
    unmount();
    vi.spyOn(api.recipes, 'get').mockResolvedValue({
      title: 'Curry',
      is_owner: true,
      visibility: 'private',
      ingredients: [],
      steps: [],
      tags: [],
      images: []
    } as never);
    render(RecipeForm, { mode: 'edit', id: 'r1' });
    expect(await screen.findByRole('alert')).toHaveTextContent(/noch privat.*Nicht alle Bilder/);
  });

  it('shows the form again when saving finds a problem', async () => {
    const user = userEvent.setup();
    render(RecipeForm, { mode: 'create', importJob: importJob() });
    await user.clear(screen.getByLabelText('Titel'));
    await user.click(screen.getByRole('radio', { name: 'Vorgaben' }));
    await user.click(save());
    await vi.waitFor(() => expect(screen.getByRole('radio', { name: 'Rezept' })).toBeChecked());
  });

  it('gets the edited draft back when the model failed, and only the photos when it did not', () => {
    const draft = (refined: boolean) => ({
      from: 'j1',
      to: 'j2',
      refined,
      values: { ...emptyValues(), title: 'Mein Curry' },
      pending: [{ id: 'new-1', url: 'blob:x', blob: new Blob() }],
      visibility: 'public' as const
    });
    carryDraft(draft(true));
    expect(takeCarried('j9')).toBeNull(); // another import opened meanwhile
    const old = render(RecipeForm, { mode: 'create', importJob: importJob() });
    expect(screen.getByLabelText('Titel')).toHaveValue('Mein Curry');
    old.unmount();
    carryDraft(draft(true));
    render(RecipeForm, { mode: 'create', importJob: importJob('j2', 'Scharfes Curry') });
    expect(screen.getByLabelText('Titel')).toHaveValue('Scharfes Curry');
    expect(document.querySelector('img[src="blob:x"]')).not.toBeNull();
    expect(screen.getByRole('radio', { name: /Öffentlich/ })).toBeChecked();
    expect(takeCarried('j2')).toBeNull();
  });
});
