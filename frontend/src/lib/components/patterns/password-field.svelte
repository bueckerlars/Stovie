<script lang="ts">
  import { Input } from '../ui/input';
  import FormField from './form-field.svelte';

  type Props = {
    label?: string;
    id: string;
    value: string;
    help?: string;
    error?: string;
    /** `current-password` for sign-in, `new-password` when choosing one (password managers use it). */
    autocomplete: 'current-password' | 'new-password';
  };

  let {
    label = 'Passwort',
    id,
    value = $bindable(''),
    help,
    error,
    autocomplete
  }: Props = $props();
</script>

<FormField {label} {id} {help} {error}>
  {#snippet children(props)}
    <Input {...props} type="password" name={id} bind:value {autocomplete} required />
  {/snippet}
</FormField>
