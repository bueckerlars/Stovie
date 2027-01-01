import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import AiLimitDialog from './ai-limit-dialog.svelte';

beforeEach(() => {
  window.matchMedia ??= ((q: string) => ({
    matches: true,
    media: q,
    addEventListener() {},
    removeEventListener() {}
  })) as never;
});

const open = (value: number | null | undefined) => {
  const save = vi.fn().mockResolvedValue(undefined);
  render(AiLimitDialog, {
    open: true,
    title: 'KI-Limit',
    description: '',
    value,
    withDefault: true,
    save
  });
  return save;
};
const submit = () => userEvent.click(screen.getByRole('button', { name: 'Speichern' }));

describe('AiLimitDialog', () => {
  it('saves a number of uses', async () => {
    const save = open(5);
    await expectNoA11yViolations(document.body);
    const count = screen.getByRole('spinbutton', { name: 'Anfragen pro Monat' });
    await userEvent.clear(count);
    await userEvent.type(count, '12');
    await submit();
    expect(save).toHaveBeenCalledWith(12);
  });

  it.each(['', '0', '-5', '1.5'])('refuses "%s" instead of blocking', async (text) => {
    const save = open(5);
    const count = screen.getByRole('spinbutton', { name: 'Anfragen pro Monat' });
    await userEvent.clear(count);
    if (text) await userEvent.type(count, text);
    await submit();
    expect(save).not.toHaveBeenCalled();
    expect(screen.getByText('Gib eine ganze Zahl von 1 bis 1.000.000 ein.')).toBeTruthy();
  });

  it.each([
    ['default', undefined],
    ['unlimited', null],
    ['blocked', 0]
  ])('saves %s', async (mode, expected) => {
    const save = open(5);
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Limit' }), mode);
    await submit();
    expect(save).toHaveBeenCalledWith(expected);
  });
});
