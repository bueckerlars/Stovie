<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import { Input } from '../ui/input';
  import FormField from './form-field.svelte';

  const { Story } = defineMeta({
    title: 'patterns/FormField',
    component: FormField,
    tags: ['autodocs']
  });
</script>

<Story name="Help and error">
  {#snippet template()}
    <div class="flex max-w-sm flex-col gap-6">
      <FormField label="Quelle" id="quelle" help="Link oder z. B. „Omas Kochbuch, S. 42“">
        {#snippet children(field)}<Input {...field} />{/snippet}
      </FormField>
      <FormField label="E-Mail" id="mail" error="E-Mail oder Passwort falsch">
        {#snippet children(field)}<Input {...field} value="x" />{/snippet}
      </FormField>
    </div>
  {/snippet}
</Story>
