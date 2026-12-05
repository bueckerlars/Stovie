<script lang="ts">
  import { Button } from '../ui/button';
  import { Icon } from '../ui/icon';
  import { Input } from '../ui/input';

  type Props = {
    /** Accessible name of the read-only input. */
    label: string;
    value: string;
    /** Title for the Web Share sheet. Without it there is no "Teilen" button. */
    shareTitle?: string;
  };

  let { label, value, shareTitle }: Props = $props();

  let copied = $state(false);
  let input = $state<HTMLInputElement | null>(null);
  const canShare = $derived(
    Boolean(shareTitle) && typeof navigator !== 'undefined' && 'share' in navigator
  );

  async function copy() {
    try {
      await navigator.clipboard.writeText(value);
    } catch {
      // No clipboard permission (plain http): select the text so Ctrl+C works.
      input?.select();
      return;
    }
    copied = true;
    setTimeout(() => (copied = false), 2000);
  }

  // The user may cancel the share sheet, that is not an error.
  const share = () => navigator.share({ title: shareTitle, url: value }).catch(() => undefined);
</script>

<div class="flex flex-wrap gap-2">
  <Input
    bind:ref={input}
    readonly
    aria-label={label}
    {value}
    class="h-10 min-w-0 flex-1 basis-48 font-mono text-body md:text-mono"
    onfocus={(event) => event.currentTarget.select()}
  />
  <Button variant="outline" size="sm" class="h-10" onclick={copy}>
    <Icon name={copied ? 'check' : 'copy'} size="sm" />{copied ? 'Kopiert' : 'Kopieren'}
  </Button>
  {#if canShare}
    <Button variant="outline" size="sm" class="h-10" onclick={share}>
      <Icon name="share-2" size="sm" />Teilen
    </Button>
  {/if}
</div>
