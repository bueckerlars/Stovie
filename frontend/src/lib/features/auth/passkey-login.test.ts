import { render, screen, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));

import { goto } from '$app/navigation';
import { ApiError, api } from '$lib/api';
import { session } from '../session.svelte';
import LoginForm from './login-form.svelte';

const credential = { toJSON: () => ({ id: 'cred' }) };
const get = vi.fn();

beforeEach(() => {
  vi.restoreAllMocks();
  vi.mocked(goto).mockClear();
  get.mockReset();
  session.passkeys = true;
  session.user = null;
  vi.stubGlobal('PublicKeyCredential', {
    parseRequestOptionsFromJSON: (o: unknown) => o,
    parseCreationOptionsFromJSON: (o: unknown) => o,
    isConditionalMediationAvailable: async () => false
  });
  Object.defineProperty(navigator, 'credentials', { value: { get }, configurable: true });
  vi.spyOn(api.auth, 'passkeyOptions').mockResolvedValue({ challenge: 'c' });
});
afterEach(() => {
  vi.unstubAllGlobals();
  session.passkeys = false;
});

const button = () => screen.getByRole('button', { name: 'Mit Passkey anmelden' });

it('signs in with the button and keeps "Angemeldet bleiben"', async () => {
  get.mockResolvedValue(credential);
  const signIn = vi.spyOn(api.auth, 'passkeyLogin').mockResolvedValue({ id: 'u' } as never);
  const user = userEvent.setup();
  render(LoginForm, { next: '/s/oma' });
  await user.click(screen.getByRole('checkbox', { name: 'Angemeldet bleiben' }));
  await user.click(button());
  await waitFor(() => expect(goto).toHaveBeenCalledWith('/s/oma'));
  expect(signIn).toHaveBeenCalledWith({ credential: { id: 'cred' }, remember_me: true });
});

it('stays quiet when cancelled and shows a rejection', async () => {
  get.mockRejectedValueOnce(new DOMException('', 'NotAllowedError'));
  const signIn = vi
    .spyOn(api.auth, 'passkeyLogin')
    .mockRejectedValue(new ApiError(401, { code: 'passkey_rejected' }));
  const user = userEvent.setup();
  render(LoginForm);
  await user.click(button());
  await waitFor(() => expect(button()).toBeEnabled());
  expect(screen.queryByRole('alert')).toBeNull();
  expect(signIn).not.toHaveBeenCalled();

  get.mockResolvedValue(credential);
  await user.click(button());
  expect(await screen.findByRole('alert')).toHaveTextContent('nicht akzeptiert');
  expect(goto).not.toHaveBeenCalled();
});

it('signs in from the suggestions of the email field', async () => {
  PublicKeyCredential.isConditionalMediationAvailable = async () => true;
  get.mockResolvedValue(credential);
  vi.spyOn(api.auth, 'passkeyLogin').mockResolvedValue({ id: 'u' } as never);
  render(LoginForm);
  expect(screen.getByLabelText('E-Mail')).toHaveAttribute('autocomplete', 'username webauthn');
  await waitFor(() => expect(goto).toHaveBeenCalledWith('/'));
  expect(get).toHaveBeenCalledTimes(1);
  expect(get.mock.calls[0][0].mediation).toBe('conditional');
});

it('hides the button when the instance or the browser cannot do passkeys', () => {
  session.passkeys = false;
  const { unmount } = render(LoginForm);
  expect(screen.queryByRole('button', { name: 'Mit Passkey anmelden' })).toBeNull();
  unmount();
  session.passkeys = true;
  vi.stubGlobal('PublicKeyCredential', undefined);
  render(LoginForm);
  expect(screen.queryByRole('button', { name: 'Mit Passkey anmelden' })).toBeNull();
});

it('replaces the error of an earlier password attempt', async () => {
  vi.spyOn(api.auth, 'login').mockRejectedValue(new ApiError(401, { code: 'invalid_credentials' }));
  vi.spyOn(api.auth, 'passkeyLogin').mockRejectedValue(
    new ApiError(401, { code: 'passkey_rejected' })
  );
  get.mockResolvedValue(credential);
  const user = userEvent.setup();
  render(LoginForm);
  await user.type(screen.getByLabelText('E-Mail'), 'a@example.org');
  await user.type(screen.getByLabelText('Passwort'), 'wrong');
  await user.click(screen.getByRole('button', { name: 'Anmelden' }));
  expect(await screen.findByRole('alert')).toHaveTextContent('E-Mail oder Passwort falsch');
  await user.click(button());
  await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('nicht akzeptiert'));
});

it('stops the request when the page is left and starts no new one', async () => {
  PublicKeyCredential.isConditionalMediationAvailable = async () => true;
  get.mockImplementation(
    ({ signal }: CredentialRequestOptions) =>
      new Promise((_, reject) => signal!.addEventListener('abort', () => reject(signal!.reason)))
  );
  const user = userEvent.setup();
  const { unmount } = render(LoginForm);
  await waitFor(() => expect(get).toHaveBeenCalledTimes(1));
  await user.click(button());
  await waitFor(() => expect(get).toHaveBeenCalledTimes(2));
  expect(get.mock.calls[0][0].signal.aborted).toBe(true);
  unmount();
  expect(get.mock.calls[1][0].signal.aborted).toBe(true);
  await new Promise((done) => setTimeout(done, 20));
  expect(get).toHaveBeenCalledTimes(2);
});
