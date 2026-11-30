import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { ApiError, api, type ImportResult } from '$lib/api';
import ImportUrlCard from './import-url-card.svelte';

const result: ImportResult = {
  draft: {
    title: 'Carbonara',
    description: null,
    servings: 4,
    prep_min: 10,
    cook_min: 15,
    ingredients: [{ name: 'Spaghetti' }, { name: 'Ei' }],
    steps: ['Kochen'],
    tags: [],
    source_url: 'https://example.org/c',
    source_text: null,
    note: null,
    origin: 'import_url'
  },
  image_url: 'https://example.org/c.jpg',
  duplicate_of: null
};

beforeEach(() => vi.restoreAllMocks());

async function submit(url = 'https://example.org/c') {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText('Rezept-URL'), url);
  await user.click(screen.getByRole('button', { name: 'Übernehmen' }));
}

describe('ImportUrlCard', () => {
  it('prefills the form and reports what was taken over', async () => {
    vi.spyOn(api.importing, 'fromUrl').mockResolvedValue(result);
    const onprefill = vi.fn();
    const { container } = render(ImportUrlCard, { onprefill });
    await submit();
    expect(await screen.findByRole('status')).toHaveTextContent(
      'Rezept erkannt. Titel, 2 Zutaten, 1 Schritte und das Bild wurden übernommen.'
    );
    expect(onprefill).toHaveBeenCalledWith(result.draft, 'https://example.org/c.jpg');
    await expectNoA11yViolations(container);
  });

  it('hints at an existing recipe with a link', async () => {
    vi.spyOn(api.importing, 'fromUrl').mockResolvedValue({ ...result, duplicate_of: 'abc' });
    render(ImportUrlCard, { onprefill: vi.fn() });
    await submit();
    expect(await screen.findByText(/schon in der Sammlung/)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Zum bestehenden Rezept' })).toHaveAttribute(
      'href',
      '/recipes/abc'
    );
  });

  it('shows the no recipe message and does not prefill', async () => {
    vi.spyOn(api.importing, 'fromUrl').mockRejectedValue(
      new ApiError(422, { code: 'no_recipe_found', status: 422 })
    );
    const onprefill = vi.fn();
    render(ImportUrlCard, { onprefill });
    await submit();
    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Auf dieser Seite wurde kein Rezept erkannt. Du kannst es manuell anlegen.'
    );
    expect(onprefill).not.toHaveBeenCalled();
  });

  it('asks for a link first', async () => {
    const fromUrl = vi.spyOn(api.importing, 'fromUrl');
    render(ImportUrlCard, { onprefill: vi.fn() });
    await userEvent.setup().click(screen.getByRole('button', { name: 'Übernehmen' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('Füge zuerst einen Link ein.');
    expect(fromUrl).not.toHaveBeenCalled();
  });
});
