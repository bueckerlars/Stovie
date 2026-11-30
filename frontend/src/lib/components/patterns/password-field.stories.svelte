<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import PasswordField from './password-field.svelte';

  const { Story } = defineMeta({
    title: 'patterns/PasswordField',
    component: PasswordField,
    tags: ['autodocs']
  });
</script>

<Story name="New password">
  {#snippet template()}
    <div class="max-w-sm">
      <PasswordField id="pw" autocomplete="new-password" value="" help="Mindestens 12 Zeichen." />
    </div>
  {/snippet}
</Story>
