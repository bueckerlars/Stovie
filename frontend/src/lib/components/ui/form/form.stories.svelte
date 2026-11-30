<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Form from './form.svelte';
  import { Button } from '../button';
  import { Input } from '../input';

  const { Story } = defineMeta({ title: 'ui/Form', component: Form, tags: ['autodocs'] });
</script>

<Story name="Default">
  {#snippet template()}
    <Form onsubmit={() => alert('Gesendet')} class="flex max-w-sm flex-col gap-3">
      <Input aria-label="Name" placeholder="Name" />
      <Button type="submit">Speichern</Button>
    </Form>
  {/snippet}
</Story>
