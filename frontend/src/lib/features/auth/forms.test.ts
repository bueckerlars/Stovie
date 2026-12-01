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
