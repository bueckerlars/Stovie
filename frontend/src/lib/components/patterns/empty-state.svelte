<script lang="ts">
  import type { Snippet } from 'svelte';
  import { Icon, type IconName } from '../ui/icon';
  import { Heading, Text } from '../ui/typography';

  type Props = { icon?: IconName; title: string; description?: string; action?: Snippet };

  let { icon = 'chef-hat', title, description, action }: Props = $props();
</script>

<div
  class="flex flex-col items-center gap-4 rounded-xl bg-primary-soft px-6 py-16 text-center text-primary-soft-foreground"
>
  <Icon name={icon} size="lg" />
  <div class="flex max-w-md flex-col gap-1">
    <Heading variant="h2" class="text-primary-soft-foreground">{title}</Heading>
    {#if description}<Text class="text-primary-soft-foreground">{description}</Text>{/if}
  </div>
  {#if action}{@render action()}{/if}
</div>
