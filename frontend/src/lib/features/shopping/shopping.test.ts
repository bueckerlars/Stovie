import { render, screen, within } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, ApiError } from '$lib/api';
import BringSettings from './bring-settings.svelte';
import ShoppingDialog from './shopping-dialog.svelte';

const HOME = { id: 'l1', name: 'Zuhause' };
const OFF = { connected: false, email: null, list: null };
const ON = { connected: true, email: 'a@b.c', list: HOME };
const line = (quantity: string, unit: string | null, name: string) => ({
  quantity,
  unit,
  name,
  note: null,
  group: null
});
const LINES = [line('500', 'g', 'Mehl'), line('2', 'EL', 'Mehl'), line('', null, 'Salz')];
const ITEMS = [
  { article: 'Mehl', specification: '500 g + 2 EL', staple: false, lines: [0, 1] },
  { article: 'Salz', specification: '', staple: true, lines: [2] }
];

beforeEach(() => {
  vi.restoreAllMocks();
  Element.prototype.scrollIntoView = vi.fn();
  window.matchMedia ??= ((q: string) => ({
    matches: true,
    media: q,
    addEventListener() {},
    removeEventListener() {}
  })) as never;
  vi.spyOn(api.shopping, 'preview').mockResolvedValue(ITEMS);
  vi.spyOn(api.shopping, 'connection').mockResolvedValue(ON);
});

describe('ShoppingDialog', () => {
  const open = () => render(ShoppingDialog, { open: true, lines: LINES });

  it('passes the note on: it may hold the flour type', async () => {
    const flour = { ...line('450', 'g', 'Weizenmehl'), note: 'Type 550' };
    render(ShoppingDialog, { open: true, lines: [flour] });
    await screen.findByRole('checkbox', { name: /Mehl/ });
    expect(api.shopping.preview).toHaveBeenCalledWith([
      { quantity: '450', unit: 'g', name: 'Weizenmehl', note: 'Type 550' }
    ]);
  });

  it('sends the selected articles once, staples are deselected', async () => {
    const send = vi.spyOn(api.shopping, 'send').mockResolvedValue(HOME);
    const user = userEvent.setup();
    open();
    const dialog = within(await screen.findByRole('dialog'));
    expect(await dialog.findByRole('checkbox', { name: /Mehl/ })).toBeChecked();
    expect(dialog.getByRole('checkbox', { name: 'Salz' })).not.toBeChecked();
    await expectNoA11yViolations(document.body);
    await user.click(dialog.getByRole('button', { name: 'An „Zuhause“ senden' }));
    expect(send).toHaveBeenCalledWith([{ article: 'Mehl', specification: '500 g + 2 EL' }]);
    expect(await dialog.findByText('1 Artikel an „Zuhause“ gesendet.')).toBeInTheDocument();
    expect(dialog.queryByRole('button', { name: /senden/ })).toBeNull();
  });

  it('copies the recipe lines of the selection, also without a connection', async () => {
    vi.spyOn(api.shopping, 'connection').mockResolvedValue(OFF);
    const user = userEvent.setup();
    const write = vi.spyOn(navigator.clipboard, 'writeText').mockResolvedValue();
    open();
    expect(await screen.findByRole('link', { name: 'Jetzt einrichten' })).toHaveAttribute(
      'href',
      '/haushalt#bring'
    );
    expect(screen.queryByRole('button', { name: /senden/ })).toBeNull();
    await user.click(screen.getByRole('checkbox', { name: 'Salz' }));
    await user.click(screen.getByRole('button', { name: 'Als Text kopieren' }));
    expect(write).toHaveBeenCalledWith('500 g Mehl\n2 EL Mehl\nSalz');
  });

  it('shows the text where the clipboard is blocked, all lines if the preview failed', async () => {
    vi.spyOn(api.shopping, 'preview').mockRejectedValue(new TypeError('offline'));
    const user = userEvent.setup();
    vi.spyOn(navigator.clipboard, 'writeText').mockRejectedValue(new Error('denied'));
    open();
    expect(await screen.findByText(/Keine Verbindung zum Server/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Als Text kopieren' }));
    expect(await screen.findByLabelText('Zutaten als Text')).toHaveValue(
      '500 g Mehl\n2 EL Mehl\nSalz'
    );
  });

  it('explains a failed send and keeps the selection', async () => {
    vi.spyOn(api.shopping, 'send').mockRejectedValue(
      new ApiError(409, { code: 'bring_send_unconfirmed' })
    );
    const user = userEvent.setup();
    open();
    await user.click(await screen.findByRole('button', { name: 'An „Zuhause“ senden' }));
    expect(await screen.findByText(/nicht bestätigt/)).toBeInTheDocument();
    expect(screen.getByRole('checkbox', { name: /Mehl/ })).toBeChecked();
  });
});

describe('BringSettings', () => {
  it('connects after a login, changes the list and disconnects', async () => {
    vi.spyOn(api.shopping, 'connection').mockResolvedValue(OFF);
    const lists = [HOME, { id: 'l2', name: 'Test' }];
    const test = vi
      .spyOn(api.shopping, 'test')
      .mockRejectedValueOnce(new ApiError(422, { code: 'bring_login_failed' }))
      .mockResolvedValue(lists);
    vi.spyOn(api.shopping, 'lists').mockResolvedValue(lists);
    const connect = vi
      .spyOn(api.shopping, 'connect')
      .mockImplementation(async (id) => ({ ...ON, list: lists.find((l) => l.id === id)! }));
    const disconnect = vi.spyOn(api.shopping, 'disconnect').mockResolvedValue();
    const user = userEvent.setup();
    render(BringSettings);

    await user.type(await screen.findByLabelText('E-Mail bei Bring!'), 'a@b.c');
    await user.type(screen.getByLabelText('Passwort bei Bring!'), 'pw');
    await expectNoA11yViolations(document.body);
    await user.click(screen.getByRole('button', { name: 'Verbindung testen' }));
    expect(await screen.findByText(/Anmeldung abgelehnt/)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: 'Verbindung testen' }));
    expect(test).toHaveBeenLastCalledWith({ email: 'a@b.c', password: 'pw' });
    await user.selectOptions(await screen.findByLabelText('Einkaufsliste'), 'Test');
    await user.click(screen.getByRole('button', { name: 'Speichern' }));
    expect(connect).toHaveBeenLastCalledWith('l2', { email: 'a@b.c', password: 'pw' });
    expect(await screen.findByText(/Zutaten gehen an „Test“/)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Andere Liste wählen' }));
    expect(await screen.findByLabelText('Einkaufsliste')).toHaveValue('l2');
    await user.selectOptions(screen.getByLabelText('Einkaufsliste'), 'Zuhause');
    await user.click(screen.getByRole('button', { name: 'Speichern' }));
    expect(connect).toHaveBeenLastCalledWith('l1', undefined);

    await user.click(await screen.findByRole('button', { name: 'Trennen' }));
    const dialog = within(await screen.findByRole('dialog'));
    await user.click(dialog.getByRole('button', { name: 'Trennen' }));
    expect(disconnect).toHaveBeenCalled();
    expect(await screen.findByLabelText('E-Mail bei Bring!')).toBeInTheDocument();
  });
});
