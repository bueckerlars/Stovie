<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Input from './input.svelte';

  const { Story } = defineMeta({ title: 'ui/Input', component: Input, tags: ['autodocs'] });
</script>

<Story name="Default" args={{ placeholder: 'Rezepte durchsuchen', 'aria-label': 'Suche' }} />
<Story name="Invalid" args={{ value: 'abc', 'aria-invalid': true, 'aria-label': 'E-Mail' }} />
<Story name="Disabled" args={{ disabled: true, value: 'Gesperrt', 'aria-label': 'Gesperrt' }} />
