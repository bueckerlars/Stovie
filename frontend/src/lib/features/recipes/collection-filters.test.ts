import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import CollectionFilters from './collection-filters.svelte';
import { collectionFilters as filters, sortParam } from './collection-state.svelte';

// jsdom has no layout, so floating-ui leaves menus visibility:hidden: query hidden nodes by text.
const item = async (role: string, text: string) =>
  (await screen.findAllByRole(role, { hidden: true })).find((e) => e.textContent?.trim() === text)!;

beforeEach(() => {
  filters.scope = 'all';
  filters.tags = [];
  filters.maxTime = undefined;
  filters.sortField = 'created';
  filters.sortDir = 'desc';
});

describe('CollectionFilters', () => {
  it('sets the scope with the segmented control', async () => {
    const { container } = render(CollectionFilters, { tagNames: ['vegan'] });
    expect(screen.getByRole('radio', { name: 'Alle' })).toHaveAttribute('aria-checked', 'true');
    await userEvent.click(screen.getByRole('radio', { name: 'Meine' }));
    expect(filters.scope).toBe('mine');
    expect(screen.getByRole('radio', { name: 'Meine' })).toHaveAttribute('aria-checked', 'true');
    await expectNoA11yViolations(container);
  });

  it('switches the view and exposes it as aria-checked', async () => {
    render(CollectionFilters, { tagNames: [] });
    expect(screen.getByRole('radiogroup', { name: 'Ansicht' })).toBeInTheDocument();
    expect(screen.getByRole('radio', { name: 'Raster' })).toHaveAttribute('aria-checked', 'true');
    await userEvent.click(screen.getByRole('radio', { name: 'Liste' }));
    expect(filters.view).toBe('list');
    expect(screen.getByRole('radio', { name: 'Liste' })).toHaveAttribute('aria-checked', 'true');
    filters.view = 'grid';
  });

  it('multi-selects tags, shows the value on the pill and clears it with the x', async () => {
    const { container } = render(CollectionFilters, { tagNames: ['vegan', 'schnell'] });
    screen.getByRole('button', { name: 'Tags' }).focus();
    await userEvent.keyboard('{Enter}');
    await userEvent.click(await item('menuitemcheckbox', 'vegan'));
    expect(screen.getByRole('button', { name: 'Tags: vegan' })).toBeInTheDocument();
    await userEvent.click(await item('menuitemcheckbox', 'schnell'));
    expect(filters.tags).toEqual(['vegan', 'schnell']);
    expect(screen.getByRole('button', { name: 'Tags: vegan +1' })).toBeInTheDocument();
    await expectNoA11yViolations(container);
    // The open menu locks body pointer events in jsdom; the x is a sibling of the trigger, not inside it.
    await userEvent
      .setup({ pointerEventsCheck: 0 })
      .click(screen.getByRole('button', { name: 'Tags-Filter entfernen' }));
    expect(filters.tags).toEqual([]);
    expect(screen.getByRole('button', { name: 'Tags' })).toBeInTheDocument();
  });

  it('sets and clears the max time with the slider popover and the x', async () => {
    render(CollectionFilters, { tagNames: [] });
    screen.getByRole('button', { name: 'Zeit' }).focus();
    await userEvent.keyboard('{Enter}');
    (await screen.findByRole('slider', { hidden: true })).focus();
    await userEvent.keyboard('{ArrowLeft}');
    expect(filters.maxTime).toBe(175);
    await userEvent.keyboard('{Home}');
    expect(filters.maxTime).toBe(5);
    expect(screen.getByRole('button', { name: 'Zeit: ≤ 5 min' })).toBeInTheDocument();
    const reset = await screen.findAllByRole('button', { name: 'Zurücksetzen', hidden: true });
    await userEvent.click(reset[reset.length - 1]); // the popover's, rendered after the toolbar's
    expect(filters.maxTime).toBeUndefined();
    filters.maxTime = 40;
    expect(await screen.findByRole('button', { name: 'Zeit: ≤ 40 min' })).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: 'Zeit-Filter entfernen' }));
    expect(filters.maxTime).toBeUndefined();
  });

  it('shows Zurücksetzen only while a filter is active and resets all', async () => {
    render(CollectionFilters, { tagNames: ['vegan'] });
    expect(screen.queryByRole('button', { name: 'Zurücksetzen' })).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole('radio', { name: 'Meine' }));
    filters.maxTime = 30;
    await userEvent.click(await screen.findByRole('button', { name: 'Zurücksetzen' }));
    expect(filters.scope).toBe('all');
    expect(filters.maxTime).toBeUndefined();
    expect(screen.queryByRole('button', { name: 'Zurücksetzen' })).not.toBeInTheDocument();
  });

  it('labels the sort button with field and direction', () => {
    render(CollectionFilters, { tagNames: [] });
    expect(
      screen.getByRole('button', { name: 'Sortieren: Hinzugefügt, Neueste zuerst' })
    ).toBeInTheDocument();
    expect(screen.getByText('Hinzugefügt · Neueste')).toBeInTheDocument();
  });

  const openSort = async () => {
    screen.getByRole('button', { name: /^Sortieren: / }).focus();
    await userEvent.keyboard('{Enter}');
  };

  it('sets the direction with the Reihenfolge radios and updates the API value', async () => {
    const { container } = render(CollectionFilters, { tagNames: [] });
    await openSort();
    await userEvent.click(await item('menuitemradio', 'Älteste zuerst'));
    expect(filters.sortDir).toBe('asc');
    expect(sortParam(filters.sortField, filters.sortDir)).toBe('created_asc');
    expect(
      await screen.findByRole('button', { name: 'Sortieren: Hinzugefügt, Älteste zuerst' })
    ).toBeInTheDocument();
    await openSort();
    await expectNoA11yViolations(container);
  });

  it('flips the direction when the active field is chosen again', async () => {
    render(CollectionFilters, { tagNames: [] });
    await openSort();
    await userEvent.click(await item('menuitemradio', 'Hinzugefügt'));
    expect(filters.sortField).toBe('created');
    expect(filters.sortDir).toBe('asc');
  });

  it('applies the default direction of another field', async () => {
    filters.sortField = 'created';
    filters.sortDir = 'asc'; // viewed defaults to desc
    render(CollectionFilters, { tagNames: [] });
    await openSort();
    await userEvent.click(await item('menuitemradio', 'Angesehen'));
    expect(filters.sortField).toBe('viewed');
    expect(filters.sortDir).toBe('desc'); // viewed's default, not the carried-over asc
    expect(sortParam(filters.sortField, filters.sortDir)).toBe('viewed_desc');
  });
});
