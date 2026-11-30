<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import Avatar from './avatar.svelte';

  const { Story } = defineMeta({ title: 'ui/Avatar', component: Avatar, tags: ['autodocs'] });
</script>

<Story name="Initials">
  {#snippet template()}
    <div class="flex gap-3">
      <Avatar name="Lars" />
      <Avatar name="Jonas" />
      <Avatar name="Mia" size="sm" />
    </div>
  {/snippet}
</Story>
