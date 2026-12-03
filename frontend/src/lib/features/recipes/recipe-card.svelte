<script lang="ts">
  import type { RecipeListItem } from '$lib/api';
  import { Card } from '$lib/components/ui/card';
  import { Badge } from '$lib/components/ui/badge';
  import { Chip } from '$lib/components/ui/chip';
  import { Icon } from '$lib/components/ui/icon';
  import { Image } from '$lib/components/ui/image';
  import { Link } from '$lib/components/ui/link';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { cn } from '$lib/utils';
  import { formatMinutes, totalMinutes } from '$lib/utils/display';
  import FavoriteButton from './favorite-button.svelte';

  type Props = {
    recipe: RecipeListItem;
    view?: 'grid' | 'list';
    onfavorite: (recipe: RecipeListItem, favorite: boolean) => void;
  };

  let { recipe, view = 'grid', onfavorite }: Props = $props();

  const minutes = $derived(totalMinutes(recipe));
  const list = $derived(view === 'list');
</script>

<Card
  data-recipe-card
  class={cn('relative hover:shadow-md', list && 'flex items-center gap-3 p-2 pr-3')}
>
  <Image
    src={recipe.cover_image_url}
    alt=""
    data-recipe-image
    fallback={recipe.title}
    class={cn(list ? 'size-16 shrink-0 rounded-md text-h2' : 'aspect-[16/10] rounded-none')}
  />
  <Stack gap={2} class={cn(list ? 'min-w-0 flex-1' : 'p-4')}>
    <Link
      variant="plain"
      href={`/recipes/${recipe.id}`}
      class="font-serif text-h3 font-semibold text-foreground after:absolute after:inset-0 after:content-[''] hover:underline"
    >
      <!-- Own box, so that the grid/list morph can move the title as it is. -->
      <span data-card-title class="block w-fit">{recipe.title}</span>
    </Link>
    <div data-card-meta class="flex w-fit flex-col items-start gap-2">
      {#if !recipe.is_owner && recipe.created_by_name}
        <Text as="span" variant="sm" tone="muted">von {recipe.created_by_name}</Text>
      {:else if recipe.is_owner && recipe.visibility === 'private'}
        <Badge class="w-fit"><Icon name="lock" size="sm" />Privat</Badge>
      {/if}
      {#if minutes > 0}
        <Text as="span" variant="sm" tone="muted" class="flex items-center gap-1.5">
          <Icon name="clock" size="sm" />
          {formatMinutes(minutes)}
        </Text>
      {/if}
      {#if !list && recipe.tags.length > 0}
        <Stack direction="row" gap={2} wrap>
          {#each recipe.tags.slice(0, 2) as tag (tag)}<Chip>{tag}</Chip>{/each}
        </Stack>
      {/if}
    </div>
  </Stack>
  <FavoriteButton
    favorite={recipe.is_favorite}
    onchange={(value) => onfavorite(recipe, value)}
    class={cn('z-10 rounded-full', list ? 'shrink-0' : 'absolute top-2 right-2')}
  />
</Card>
