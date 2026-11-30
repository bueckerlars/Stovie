<script lang="ts">
  import { Button } from '../ui/button';
  import { Icon } from '../ui/icon';
  import { Heading, Text } from '../ui/typography';

  type Props = {
    title?: string;
    message: string;
    onretry?: () => void;
    retryLabel?: string;
  };

  let {
    title = 'Das hat nicht geklappt',
    message,
    onretry,
    retryLabel = 'Nochmal versuchen'
  }: Props = $props();
</script>

<div
  role="alert"
  class="flex flex-col items-center gap-4 rounded-xl border border-border bg-card px-6 py-16 text-center"
>
  <Icon name="triangle-alert" size="lg" class="text-destructive" />
  <div class="flex max-w-md flex-col gap-1">
    <Heading variant="h2">{title}</Heading>
    <Text tone="muted">{message}</Text>
  </div>
  {#if onretry}<Button variant="outline" onclick={onretry}>{retryLabel}</Button>{/if}
</div>
