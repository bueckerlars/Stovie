<script lang="ts">
  import { onMount } from 'svelte';
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { api, type User } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Checkbox } from '$lib/components/ui/checkbox';
  import { Form } from '$lib/components/ui/form';
  import { Icon } from '$lib/components/ui/icon';
  import { Input } from '$lib/components/ui/input';
  import { Label } from '$lib/components/ui/label';
  import { Stack } from '$lib/components/ui/stack';
  import { FormField, PasswordField } from '$lib/components/patterns';
  import { getPasskey, passkeyAutofillSupported, passkeysSupported } from '$lib/utils/passkey';
  import { formAction } from '../form-action.svelte';
  import { session } from '../session.svelte';
  import { loginSchema, validation } from './validation.svelte';

  /** Already sanitised by the route (`safeNext`). */
  let { next = null }: { next?: string | null } = $props();

  let email = $state('');
  let password = $state('');
  let remember = $state(false);

  const withPasskeys = session.passkeys && passkeysSupported();

  async function enter(user: User) {
    session.user = user;
    // eslint-disable-next-line svelte/no-navigation-without-resolve -- same-origin path, checked by safeNext
    await goto(next ?? resolve('/'));
  }

  const fields = validation(loginSchema, () => ({ email, password }));

  const login = formAction(async () =>
    enter(await api.auth.login({ email, password, remember_me: remember }))
  );

  /** Chosen from the suggestions of the email field; otherwise the button asks the browser. */
  let chosen: unknown = null;
  // The browser allows one request at a time: each new one stops the last, and so does leaving the page.
  let request = new AbortController();
  const passkey = formAction(async () => {
    const { signal } = request;
    const credential = chosen ?? (await getPasskey(await api.auth.passkeyOptions(), signal));
    if (credential) await enter(await api.auth.passkeyLogin({ credential, remember_me: remember }));
  });

  /** Which of the two was tried last: only its error is shown. */
  let triedPasskey = $state(false);
  const error = $derived(triedPasskey ? passkey.error : login.error);

  function nextRequest() {
    request.abort();
    request = new AbortController();
    return request.signal;
  }

  async function usePasskey(credential: unknown = null) {
    const signal = nextRequest();
    chosen = credential;
    triedPasskey = true;
    await passkey.submit();
    if (!session.user && !signal.aborted) void offerPasskeys();
  }

  /** Lets the email field suggest passkeys. Waits until one is chosen. */
  async function offerPasskeys() {
    const signal = nextRequest();
    try {
      if (!(await passkeyAutofillSupported())) return;
      const credential = await getPasskey(await api.auth.passkeyOptions(), signal, true);
      if (credential && !signal.aborted) await usePasskey(credential);
    } catch {
      // Aborted or offline: the button and the password still work.
    }
  }

  onMount(() => {
    if (!withPasskeys) return;
    void offerPasskeys();
    // The server forgets a request after 5 minutes.
    const renew = setInterval(
      () => {
        if (!passkey.pending) void offerPasskeys();
      },
      4 * 60 * 1000
    );
    return () => {
      clearInterval(renew);
      request.abort();
    };
  });
</script>

<Form
  onsubmit={() => {
    triedPasskey = false;
    if (fields.check()) void login.submit();
  }}
>
  <Stack gap={4}>
    {#if error}<Alert>{error}</Alert>{/if}
    <FormField label="E-Mail" id="email" error={fields.errors.email}>
      {#snippet children(props)}
        <Input
          {...props}
          name="email"
          type="email"
          bind:value={email}
          autocomplete={withPasskeys ? 'username webauthn' : 'username'}
          required
        />
      {/snippet}
    </FormField>
    <PasswordField
      id="password"
      bind:value={password}
      autocomplete="current-password"
      error={fields.errors.password}
    />
    <Stack direction="row" align="center" gap={3} class="min-h-11">
      <Checkbox id="remember" bind:checked={remember} />
      <Label for="remember" class="font-normal">Angemeldet bleiben</Label>
    </Stack>
    <Button type="submit" disabled={login.pending} class="h-13 text-body">Anmelden</Button>
    {#if withPasskeys}
      <Button
        variant="outline"
        disabled={passkey.pending}
        class="h-13 text-body"
        onclick={() => usePasskey()}
      >
        <Icon name="key-round" size="sm" />Mit Passkey anmelden
      </Button>
    {/if}
  </Stack>
</Form>
