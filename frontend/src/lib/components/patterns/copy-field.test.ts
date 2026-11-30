import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import CopyField from './copy-field.svelte';

const link = 'https://stovie.home.lan/register?invite=abc';

afterEach(() => vi.unstubAllGlobals());

describe('CopyField', () => {
  it('copies the invite link and confirms', async () => {
    const user = userEvent.setup();
    const writeText = vi.spyOn(navigator.clipboard, 'writeText');
    const { container } = render(CopyField, { label: 'Einladungslink', value: link });
    await user.click(screen.getByRole('button', { name: 'Kopieren' }));
    expect(writeText).toHaveBeenCalledWith(link);
    expect(await screen.findByRole('button', { name: 'Kopiert' })).toBeInTheDocument();
    expect(screen.getByLabelText('Einladungslink')).toHaveValue(link);
    expect(screen.queryByRole('button', { name: 'Teilen' })).toBeNull();
    await expectNoA11yViolations(container);
  });

  it('offers Teilen only when the Web Share API exists', async () => {
    const share = vi.fn().mockResolvedValue(undefined);
    vi.stubGlobal('navigator', Object.assign(Object.create(navigator), { share }));
    render(CopyField, { label: 'Einladungslink', value: link, shareTitle: 'Einladung' });
    await userEvent.click(screen.getByRole('button', { name: 'Teilen' }));
    expect(share).toHaveBeenCalledWith({ title: 'Einladung', url: link });
  });
});
