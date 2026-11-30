<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Stepper from './stepper.svelte';

  const { Story } = defineMeta({ title: 'ui/Stepper', component: Stepper, tags: ['autodocs'] });
</script>

<Story
  name="Portionen"
  args={{
    label: 'Portionen',
    value: 4,
    format: (v: number) => `${v} Portionen`,
    onchange: () => {}
  }}
/>
