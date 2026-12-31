import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, type ImportJobDetail } from '$lib/api';
import { handOverPantry, takePantry } from '../contracts';
import { generateDialog } from './import-state.svelte';
import GenerateDialog from './generate-dialog.svelte';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));

import { goto } from '$app/navigation';

beforeEach(() => {
  vi.restoreAllMocks();
  vi.spyOn(api.ingredients, 'suggest').mockResolvedValue([]);
  window.matchMedia ??= ((q: string) => ({
    matches: true,
    media: q,
    addEventListener() {},
    removeEventListener() {}
  })) as never;
});

describe('GenerateDialog', () => {
  it('asks for an ingredient first, then sends the request and opens the waiting form', async () => {
    generateDialog.open = true;
    const generate = vi
      .spyOn(api.importing, 'generate')
      .mockResolvedValue({ id: 'j1' } as ImportJobDetail);
    const user = userEvent.setup();
    render(GenerateDialog);
    await expectNoA11yViolations(document.body);
    await user.click(screen.getByRole('button', { name: 'Erfinden' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('mindestens eine Zutat');
    expect(generate).not.toHaveBeenCalled();
    await user.type(screen.getByLabelText('Vorhandene Zutaten'), 'Möhren, Reis');
    await user.click(screen.getByRole('radio', { name: 'Bis zu 2 Zukäufe' }));
    await user.selectOptions(screen.getByLabelText('Ernährung'), 'vegan');
    await user.selectOptions(screen.getByLabelText('Gesamtzeit'), '30');
    await user.click(screen.getByRole('button', { name: 'Erfinden' }));
    expect(generate).toHaveBeenCalledWith({
      ingredients: ['Möhren', 'Reis'],
      cuisine: '',
      max_minutes: 30,
      servings: null,
      diet: 'vegan',
      extra_items: 2,
      avoid_titles: []
    });
    await vi.waitFor(() => expect(goto).toHaveBeenCalledWith('/recipes/new?import=j1'));
    expect(generateDialog.open).toBe(false);
  });

  it('opens with the ingredients another page handed over, once', async () => {
    handOverPantry(['Lauch', 'Sahne']);
    render(GenerateDialog);
    expect(await screen.findByRole('button', { name: 'Zutat Lauch entfernen' })).toBeVisible();
    expect(takePantry()).toBeNull();
  });
});
