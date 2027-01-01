import { render, screen, waitFor } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';

vi.mock('$app/navigation', () => ({ goto: vi.fn() }));
vi.mock('$app/paths', () => ({ resolve: (path: string) => path }));

import { goto } from '$app/navigation';
import { ApiError, api } from '$lib/api';
import LoginForm from './login-form.svelte';
import RegisterForm from './register-form.svelte';
import ResetForm from './reset-form.svelte';
import SetupForm from './setup-form.svelte';

beforeEach(() => vi.restoreAllMocks());

describe('LoginForm', () => {
  it('shows the German message for invalid credentials and has no a11y violations', async () => {
    vi.spyOn(api.auth, 'login').mockRejectedValue(
      new ApiError(401, { code: 'invalid_credentials', status: 401 })
    );
    const user = userEvent.setup();
    const { container } = render(LoginForm);
    await user.type(screen.getByLabelText('E-Mail'), 'a@example.org');
    await user.type(screen.getByLabelText('Passwort'), 'wrong');
    await user.click(screen.getByRole('button', { name: 'Anmelden' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('E-Mail oder Passwort falsch');
    expect(api.auth.login).toHaveBeenCalledWith({
      email: 'a@example.org',
      password: 'wrong',
      remember_me: false
    });
    await expectNoA11yViolations(container);
  });

  it('continues to ?next after signing in', async () => {
    vi.spyOn(api.auth, 'login').mockResolvedValue({ id: 'u' } as never);
    const user = userEvent.setup();
    render(LoginForm, { next: '/s/oma' });
    await user.type(screen.getByLabelText('E-Mail'), 'a@example.org');
    await user.type(screen.getByLabelText('Passwort'), 'pw');
    await user.click(screen.getByRole('button', { name: 'Anmelden' }));
    await waitFor(() => expect(goto).toHaveBeenCalledWith('/s/oma'));
  });

  it('sets password manager hints and offers "Angemeldet bleiben"', () => {
    render(LoginForm);
    expect(screen.getByLabelText('E-Mail')).toHaveAttribute('autocomplete', 'username');
    expect(screen.getByLabelText('Passwort')).toHaveAttribute('autocomplete', 'current-password');
    expect(screen.getByRole('checkbox', { name: 'Angemeldet bleiben' })).toBeInTheDocument();
  });
});

describe('other auth forms', () => {
  it('setup, register and reset have no a11y violations', async () => {
    for (const mount of [
      () => render(SetupForm),
      () => render(RegisterForm, { inviteToken: 'abc' }),
      () => render(ResetForm, { token: 'abc' })
    ]) {
      const { container, unmount } = mount();
      await expectNoA11yViolations(container);
      unmount();
    }
  });

  it('register maps a rejected invite and passes the token', async () => {
    vi.spyOn(api.auth, 'register').mockRejectedValue(
      new ApiError(422, { code: 'invalid_invite', status: 422 })
    );
    const user = userEvent.setup();
    render(RegisterForm, { inviteToken: 'tok' });
    await user.type(screen.getByLabelText('Name'), 'Mia');
    await user.type(screen.getByLabelText('E-Mail'), 'mia@example.org');
    await user.type(screen.getByLabelText('Passwort'), 'a long enough password');
    await user.click(screen.getByRole('button', { name: 'Konto anlegen' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('ungültig oder abgelaufen');
    expect(api.auth.register).toHaveBeenCalledWith(
      expect.objectContaining({ invite_token: 'tok', display_name: 'Mia' })
    );
  });
});

describe('validation', () => {
  it('blocks a bad login, marks the fields and follows the input', async () => {
    const login = vi.spyOn(api.auth, 'login');
    const user = userEvent.setup();
    const { container } = render(LoginForm);
    const email = screen.getByLabelText('E-Mail');
    await user.type(email, 'müller@example.org');
    expect(screen.queryByText(/gültige E-Mail/)).not.toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Anmelden' }));
    expect(screen.getByText(/gültige E-Mail/)).toBeInTheDocument();
    expect(screen.getByText('Bitte gib dein Passwort ein.')).toBeInTheDocument();
    await waitFor(() => expect(email).toHaveFocus());
    expect(login).not.toHaveBeenCalled();
    await expectNoA11yViolations(container);

    await user.clear(email);
    await user.type(email, 'mueller@example.org');
    expect(screen.queryByText(/gültige E-Mail/)).not.toBeInTheDocument();
  });

  it('checks name and password length before creating an account', async () => {
    const setup = vi.spyOn(api.auth, 'setup');
    const user = userEvent.setup();
    render(SetupForm);
    await user.type(screen.getByLabelText('E-Mail'), 'a@example.org');
    await user.type(screen.getByLabelText('Passwort'), 'short');
    await user.click(screen.getByRole('button', { name: 'Admin-Konto anlegen' }));
    expect(screen.getByText('Bitte gib deinen Namen an.')).toBeInTheDocument();
    expect(screen.getByLabelText('Passwort')).toHaveAttribute('aria-invalid', 'true');
    expect(setup).not.toHaveBeenCalled();
  });

  it('rejects a reset password over 72 bytes', async () => {
    const reset = vi.spyOn(api.auth, 'reset');
    const user = userEvent.setup();
    render(ResetForm, { token: 'abc' });
    await user.type(screen.getByLabelText('Neues Passwort'), 'ü'.repeat(37));
    await user.click(screen.getByRole('button', { name: 'Passwort ändern' }));
    expect(screen.getByText(/Höchstens 72 Byte/)).toBeInTheDocument();
    expect(reset).not.toHaveBeenCalled();
  });
});
