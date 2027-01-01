<script lang="ts">
  import { Input } from '$lib/components/ui/input';
  import { FormField, PasswordField } from '$lib/components/patterns';

  type Props = {
    displayName: string;
    email: string;
    password: string;
    errors: { displayName?: string; email?: string; password?: string };
  };

  let {
    displayName = $bindable(''),
    email = $bindable(''),
    password = $bindable(''),
    errors
  }: Props = $props();
</script>

<FormField label="Name" id="display_name" error={errors.displayName}>
  {#snippet children(props)}
    <Input {...props} name="name" bind:value={displayName} autocomplete="name" required />
  {/snippet}
</FormField>
<FormField label="E-Mail" id="email" error={errors.email}>
  {#snippet children(props)}
    <Input {...props} name="email" type="email" bind:value={email} autocomplete="email" required />
  {/snippet}
</FormField>
<PasswordField
  id="password"
  bind:value={password}
  autocomplete="new-password"
  error={errors.password}
  help="Mindestens 12 Zeichen."
/>
