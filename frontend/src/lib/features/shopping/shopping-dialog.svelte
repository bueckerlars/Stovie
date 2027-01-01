<script lang="ts">
  import { tick } from 'svelte';
  import { SvelteSet } from 'svelte/reactivity';
  import { api, errorMessage, type BringConnection, type ShoppingItem } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Checkbox } from '$lib/components/ui/checkbox';
  import { Icon } from '$lib/components/ui/icon';
  import { Label } from '$lib/components/ui/label';
  import { Link } from '$lib/components/ui/link';
  import { Stack } from '$lib/components/ui/stack';
  import { Textarea } from '$lib/components/ui/textarea';
  import { Text } from '$lib/components/ui/typography';
  import { ResponsiveDialog } from '$lib/components/patterns';
  import { lineText, type DisplayLine } from '$lib/utils/display';

  type Props = { open: boolean; lines: DisplayLine[] };

  let { open = $bindable(false), lines }: Props = $props();

  let items = $state<ShoppingItem[] | null>(null);
  let connection = $state<BringConnection | null>(null);
  const selected = new SvelteSet<number>();
  let error = $state('');
  let sending = $state(false);
  /** Name of the list the items went to; sending twice would add the amounts twice. */
  let sentTo = $state('');
  let copied = $state(false);
  /** Shown to copy by hand where the clipboard is not available (plain http). */
  let plainText = $state('');
  let textarea = $state<HTMLTextAreaElement | null>(null);

  const countText = $derived(selected.size === 1 ? '1 Artikel' : `${selected.size} Artikel`);

  $effect(() => {
    if (open) void load(lines);
  });

  async function load(shown: DisplayLine[]) {
    items = connection = null;
    selected.clear();
    error = sentTo = plainText = '';
    copied = false;
    try {
      const [found, state] = await Promise.all([
        api.shopping.preview(
          shown.map(({ quantity, unit, name, note }) => ({ quantity, unit, name, note }))
        ),
        api.shopping.connection()
      ]);
      found.forEach((item, i) => !item.staple && selected.add(i));
      items = found;
      connection = state;
    } catch (e) {
      error = errorMessage(e);
    }
  }

  async function send() {
    if (!items) return;
    sending = true;
    error = '';
    try {
      const chosen = items.filter((_, i) => selected.has(i));
      const list = await api.shopping.send(
        chosen.map(({ article, specification }) => ({ article, specification }))
      );
      sentTo = list.name;
    } catch (e) {
      error = errorMessage(e);
    } finally {
      sending = false;
    }
  }

  async function copy() {
    // The recipe's own wording; everything if the preview could not be loaded.
    const wanted = items
      ? items.flatMap((item, i) => (selected.has(i) ? item.lines : [])).sort((a, b) => a - b)
      : lines.map((_, i) => i);
    const text = wanted.map((i) => lineText(lines[i])).join('\n');
    try {
      await navigator.clipboard.writeText(text);
      copied = true;
      setTimeout(() => (copied = false), 2000);
    } catch {
      plainText = text;
      await tick();
      textarea?.select();
    }
  }
</script>

<ResponsiveDialog
  bind:open
  title="Auf Einkaufsliste"
  description="Mengen für die eingestellten Portionen. Was in eine übliche Packung passt, steht ohne Menge da. Was du sicher im Haus hast, ist abgewählt."
>
  <Stack gap={4} class="max-h-[60dvh] overflow-y-auto px-1 py-1">
    {#if error}
      <Alert>
        {error}
        {#if connection}<Link href="/settings/bring">Bring!-Einstellungen</Link>{/if}
      </Alert>
    {/if}
    {#if sentTo}
      <Alert tone="herb">{countText} an „{sentTo}“ gesendet.</Alert>
    {:else if connection && !connection.connected}
      <Text variant="sm">
        Bring! ist noch nicht verbunden. <Link href="/settings/bring">Jetzt einrichten</Link>
      </Text>
    {/if}
    {#if items}
      <ul class="divide-y divide-border" aria-label="Artikel">
        {#each items as item, i (i)}
          <li class="flex items-center gap-3 py-2.5">
            <Checkbox
              id={`shopping_${i}`}
              disabled={sending || !!sentTo}
              bind:checked={
                () => selected.has(i), (on) => void (on ? selected.add(i) : selected.delete(i))
              }
            />
            <Label for={`shopping_${i}`} class="min-w-0 flex-1">
              {item.article}
              {#if item.specification}
                <Text as="span" variant="sm" tone="muted" class="block">{item.specification}</Text>
              {/if}
            </Label>
          </li>
        {/each}
      </ul>
    {:else if !error}
      <Text tone="muted" role="status">Zutaten werden geladen …</Text>
    {/if}
    {#if plainText}
      <Textarea
        bind:ref={textarea}
        readonly
        aria-label="Zutaten als Text"
        rows={6}
        value={plainText}
      />
    {/if}
  </Stack>
  {#snippet footer()}
    <Button variant="outline" disabled={!!items && selected.size === 0} onclick={copy}>
      <Icon name={copied ? 'check' : 'copy'} size="sm" />{copied ? 'Kopiert' : 'Als Text kopieren'}
    </Button>
    {#if sentTo}
      <Button onclick={() => (open = false)}>Fertig</Button>
    {:else if connection?.list}
      <Button disabled={sending || selected.size === 0} onclick={send}>
        {sending ? 'Wird gesendet …' : `An „${connection.list.name}“ senden`}
      </Button>
    {/if}
  {/snippet}
</ResponsiveDialog>
