import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api } from '$lib/api';
import MappingSettings from './mapping-settings.svelte';

describe('MappingSettings', () => {
  it('filters the names and changes a mapping', async () => {
    vi.spyOn(api.ingredients, 'suggest').mockResolvedValue([]);
    vi.spyOn(api.discovery, 'mappings').mockResolvedValue([
      { name: 'Krams', count: 1, catalog_name: null, source: 'model' },
      { name: 'Möhren', count: 3, catalog_name: 'Möhre', source: 'catalog' }
    ]);
    const correct = vi.spyOn(api.discovery, 'correct').mockImplementation(async (name, food) => ({
      name,
      count: 1,
      catalog_name: food,
      source: 'user'
    }));
    render(MappingSettings);
    const user = userEvent.setup();
    expect(await screen.findByText('Möhre · Katalog · 3-mal verwendet')).toBeInTheDocument();
    await expectNoA11yViolations(document.body);
    await user.selectOptions(screen.getByLabelText('Zuordnungen anzeigen'), 'unmapped');
    expect(screen.queryByText('Möhren')).toBeNull();

    await user.click(screen.getByRole('button', { name: 'Zuordnung für Krams ändern' }));
    await user.type(screen.getByLabelText('Katalogeintrag für Krams'), 'Lauch');
    await user.click(screen.getByRole('button', { name: 'Speichern' }));
    expect(correct).toHaveBeenCalledWith('Krams', 'Lauch');
    await user.selectOptions(screen.getByLabelText('Zuordnungen anzeigen'), 'user');
    expect(await screen.findByText('Lauch · Eigene · 1-mal verwendet')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Zuordnung für Krams ändern' }));
    await user.click(screen.getByRole('button', { name: 'Keine Zuordnung' }));
    expect(correct).toHaveBeenLastCalledWith('Krams', null);
  });
});
