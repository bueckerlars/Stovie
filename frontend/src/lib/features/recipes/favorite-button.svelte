<script lang="ts">
  import { Button } from '$lib/components/ui/button';
  import { Icon } from '$lib/components/ui/icon';

  type Props = { favorite: boolean; onchange: (favorite: boolean) => void; class?: string };

  let { favorite, onchange, class: className }: Props = $props();

  /** A heartbeat when liked, only a dip when taken back. */
  function celebrate(button: HTMLElement, liked: boolean) {
    const heart = button.querySelector('svg');
    const still = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    if (!heart?.animate || still) return;
    const scales = liked ? [1, 0.6, 1.4, 0.9, 1] : [1, 0.75, 1];
    heart.animate(
      scales.map((s) => ({ transform: `scale(${s})` })),
      { duration: liked ? 420 : 220, easing: 'ease-out' }
    );
  }
</script>

<Button
  variant="outline"
  size="icon"
  class={className}
  aria-pressed={favorite}
  aria-label={favorite ? 'Favorit entfernen' : 'Als Favorit markieren'}
  onclick={(event: MouseEvent) => {
    celebrate(event.currentTarget as HTMLElement, !favorite);
    onchange(!favorite);
  }}
>
  <Icon name="heart" class={favorite ? 'fill-current text-primary' : ''} />
</Button>
