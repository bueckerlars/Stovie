<script lang="ts">
  import type { HTMLFormAttributes } from 'svelte/elements';

  type Props = Omit<HTMLFormAttributes, 'onsubmit'> & { onsubmit: () => void };

  let { onsubmit, children, ...rest }: Props = $props();
</script>

<form
  novalidate
  onsubmit={(event) => {
    event.preventDefault();
    onsubmit();
  }}
  {...rest}
>
  {@render children?.()}
</form>
