<script module lang="ts">
  import { defineMeta } from '@storybook/addon-svelte-csf';
  import CopyField from './copy-field.svelte';

  const { Story } = defineMeta({
    title: 'patterns/CopyField',
    component: CopyField,
    tags: ['autodocs']
  });
</script>

<Story name="Invite link">
  {#snippet template()}
    <div class="max-w-xl">
      <CopyField
        label="Einladungslink"
        value="https://stovie.home.lan/register?invite=k3Fq"
        shareTitle="Einladung zu Stovie"
      />
    </div>
  {/snippet}
</Story>
