import { render, screen, within } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, type Recipe, type RecipeVersion, type RecipeVersionContent } from '$lib/api';
import { capabilities } from '../capabilities.svelte';
import { goto } from '$app/navigation';
import { collectionFilters } from './collection-state.svelte';
import RecipeDetail from './recipe-detail.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));

const recipe = (over: Partial<Recipe> = {}): Recipe =>
  ({
    id: 'r1',
    title: 'Gulasch',
    description: null,
    servings: 4,
    prep_min: null,
    cook_min: null,
    ingredients: [],
    scaled_ingredients: null,
    steps: [],
    tags: [],
    source_url: null,
    source_text: null,
    note: null,
    origin: 'manual',
    is_favorite: false,
    created_at: '2026-01-01T00:00:00Z',
    last_viewed_at: null,
    version_id: 'v2',
    version_no: 2,
    images: [],
    visibility: 'private',
    is_owner: true,
    created_by_name: 'Anna',
    ...over
  }) as Recipe;

const version = (no: number, over: Partial<RecipeVersion> = {}): RecipeVersion => ({
  id: `v${no}`,
  version_no: no,
  title: 'Gulasch',
  created_at: '2026-01-01T00:00:00Z',
  editor_name: 'Anna',
  change_summary: null,
  is_current: false,
  ...over
});

const content = (v: RecipeVersion, over: Partial<RecipeVersionContent> = {}) =>
  ({
    ...v,
    description: null,
    servings: 4,
    prep_min: null,
    cook_min: null,
    ingredients: [],
    steps: [],
    tags: [],
    source_url: null,
    source_text: null,
    created_by_name: 'Anna',
    ...over
  }) as RecipeVersionContent;

beforeEach(() => {
  vi.restoreAllMocks();
  capabilities.current = { 'recipes.share': true };
  Element.prototype.scrollIntoView = vi.fn();
  window.matchMedia ??= ((q: string) => ({
    matches: true,
    media: q,
    addEventListener() {},
    removeEventListener() {}
  })) as never;
});

const open = async (r: Recipe) => {
  vi.spyOn(api.recipes, 'get').mockResolvedValue(r);
  render(RecipeDetail, { id: r.id });
  await screen.findByRole('heading', { name: r.title });
  return userEvent.setup();
};

// Bits opens on pointerdown; the keyboard path is the reliable one in jsdom (which has no layout,
// so menus stay visibility:hidden).
const openMenu = async (user: ReturnType<typeof userEvent.setup>, trigger: string) => {
  screen.getByRole('button', { name: trigger }).focus();
  await user.keyboard('{Enter}');
};

const itemsOf = async (user: ReturnType<typeof userEvent.setup>, trigger: string) => {
  await openMenu(user, trigger);
  return within(await screen.findByRole('menu', { hidden: true }))
    .getAllByRole('menuitem', { hidden: true })
    .map((i) => i.textContent?.trim());
};

describe('recipe detail actions', () => {
  it('owner: share menu has link and exports, more menu has edit to delete', async () => {
    const user = await open(recipe());
    expect(await itemsOf(user, 'Teilen')).toEqual([
      'Link teilen …',
      'Als JSON-LD exportieren',
      'Als Markdown exportieren'
    ]);
    await user.keyboard('{Escape}');
    expect(await itemsOf(user, 'Weitere Aktionen')).toEqual([
      'Bearbeiten',
      'Duplizieren',
      'Verlauf',
      'Löschen'
    ]);
    await expectNoA11yViolations(document.body);
  });

  it('owner without the share capability: no link item', async () => {
    capabilities.current = {};
    const user = await open(recipe());
    expect(await itemsOf(user, 'Teilen')).toEqual([
      'Als JSON-LD exportieren',
      'Als Markdown exportieren'
    ]);
  });

  it('marks a generated recipe', async () => {
    await open(recipe({ origin: 'ai_generated' }));
    expect(screen.getByText(/KI-generiert am/)).toBeInTheDocument();
  });

  it('non-owner: only exports and duplicate', async () => {
    const user = await open(recipe({ is_owner: false }));
    expect(await itemsOf(user, 'Teilen')).toEqual([
      'Als JSON-LD exportieren',
      'Als Markdown exportieren'
    ]);
    await user.keyboard('{Escape}');
    expect(await itemsOf(user, 'Weitere Aktionen')).toEqual(['Duplizieren']);
  });

  it('Link teilen opens the share dialog', async () => {
    vi.spyOn(api.shares, 'list').mockResolvedValue({ items: [] });
    const user = await open(recipe());
    await openMenu(user, 'Teilen');
    await user.click(await screen.findByText(/Link teilen/));
    expect(await screen.findByRole('dialog', { name: 'Rezept teilen' })).toBeInTheDocument();
  });
});

describe('history dialog', () => {
  it('shows a diff against the current version and restores after confirming', async () => {
    const v1 = version(1);
    const v2 = version(2, { is_current: true, title: 'Gulasch pur' });
    vi.spyOn(api.recipes, 'versions').mockResolvedValue({ items: [v2, v1], next_cursor: null });
    vi.spyOn(api.recipes, 'version').mockImplementation(async (_id, vid) =>
      vid === 'v1'
        ? content(v1, { steps: ['Anbraten'] })
        : content(v2, { steps: ['Anbraten', 'Ablöschen'] })
    );
    const restore = vi
      .spyOn(api.recipes, 'restore')
      .mockResolvedValue(recipe({ title: 'Gulasch' }));
    const user = await open(recipe());

    await openMenu(user, 'Weitere Aktionen');
    await user.click(await screen.findByText('Verlauf'));
    const dialog = await screen.findByRole('dialog', { name: 'Verlauf' });
    expect(within(dialog).getByText('Aktuell')).toBeInTheDocument();

    await user.click(within(dialog).getByRole('button', { name: /Fassung 1 .* vergleichen/ }));
    const steps = await within(dialog).findByRole('list', { name: 'Zubereitung im Vergleich' });
    expect(
      within(steps)
        .getAllByRole('listitem')
        .map((l) => l.textContent?.replace(/\s+/g, ' ').trim())
    ).toEqual(['Anbraten', '+ Neu: Ablöschen']);
    expect(within(dialog).getByText('Titel:')).toBeInTheDocument();
    await expectNoA11yViolations(dialog);

    await user.click(
      within(dialog).getByRole('button', { name: 'Diese Fassung wiederherstellen' })
    );
    expect(restore).not.toHaveBeenCalled();
    await user.click(within(dialog).getByRole('button', { name: 'Jetzt wiederherstellen' }));
    expect(restore).toHaveBeenCalledWith('r1', 'v1');
    await vi.waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
  });
});

describe('recipe detail header', () => {
  it('actions cluster: primary start link and three named icon buttons', async () => {
    await open(recipe());
    expect(screen.getByRole('link', { name: 'Kochen starten' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Als Favorit markieren' })).toHaveAttribute(
      'aria-pressed',
      'false'
    );
    expect(screen.getByRole('button', { name: 'Teilen' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Weitere Aktionen' })).toBeInTheDocument();
    await expectNoA11yViolations(document.body);
  });

  it('owner sees visibility and source host; non-owner sees author and no owner items', async () => {
    await open(recipe({ source_url: 'https://www.chefkoch.de/rezepte/1' }));
    expect(screen.getByText('Privat')).toBeInTheDocument();
    expect(screen.getAllByRole('link', { name: /chefkoch\.de/ })[0]).toHaveAttribute(
      'rel',
      'noopener noreferrer'
    );
  });

  it('non-owner: von <name>, no visibility', async () => {
    await open(recipe({ is_owner: false }));
    expect(screen.getByText('von Anna')).toBeInTheDocument();
    expect(screen.queryByText('Privat')).not.toBeInTheDocument();
  });

  it('shows only the facts that have a value', async () => {
    await open(recipe({ prep_min: 10, cook_min: null, servings: 2 }));
    const terms = screen.getAllByRole('term').map((t) => t.textContent);
    expect(terms).toEqual(['Gesamt', 'Vorbereitung', 'Portionen']);
  });

  it('no facts strip and no lead toggle without data', async () => {
    await open(recipe({ prep_min: null, cook_min: null, servings: null as never }));
    expect(screen.queryAllByRole('term')).toHaveLength(0);
    expect(screen.queryByRole('button', { name: 'Mehr anzeigen' })).not.toBeInTheDocument();
  });

  it('tags collapse after 5, expand with +N, and filter the collection', async () => {
    const tags = ['a', 'b', 'c', 'd', 'e', 'f', 'g'];
    const user = await open(recipe({ tags }));
    expect(screen.queryByRole('button', { name: /Tag f filtern/ })).not.toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: '2 weitere Tags anzeigen' }));
    await user.click(screen.getByRole('button', { name: 'Sammlung nach Tag f filtern' }));
    expect(collectionFilters.tags).toEqual(['f']);
    expect(goto).toHaveBeenCalledWith('/');
  });
});
