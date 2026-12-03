<script lang="ts">
  import type { RecipeListItem } from '$lib/api';
  import { Card } from '$lib/components/ui/card';
  import { Chip } from '$lib/components/ui/chip';
  import { Icon } from '$lib/components/ui/icon';
  import { Image } from '$lib/components/ui/image';
  import { Link } from '$lib/components/ui/link';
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
  const isPrivate = $derived(recipe.is_owner && recipe.visibility === 'private');
</script>

<!-- Own private recipes carry a small lock: over the picture in the grid, before the title in the list. -->
{#snippet lock(cls: string)}
  <span class={cn('inline-flex items-center justify-center', cls)} title="Privat">
    <Icon name="lock" size="sm" /><span class="sr-only">Privat</span>
  </span>
{/snippet}

<Card
  data-recipe-card
  class={cn(
    'relative hover:shadow-md',
    list ? 'flex items-center gap-4 p-2 pr-3' : 'flex flex-col'
  )}
>
  <Image
    src={recipe.cover_image_url}
    alt=""
    data-recipe-image
    fallback={recipe.title}
    class={cn(
      list
        ? 'size-20 shrink-0 rounded-md text-h2 sm:size-24'
        : 'aspect-[16/10] shrink-0 rounded-none'
    )}
  />
  {#if isPrivate && !list}
    {@render lock('absolute top-2 left-2 size-8 rounded-full bg-card/85 text-muted-foreground')}
  {/if}
  <div class={cn('flex min-w-0 flex-1 flex-col', list ? 'gap-1' : 'gap-2 p-4')}>
    <div class="flex items-start gap-1.5">
      {#if isPrivate && list}{@render lock('mt-1 shrink-0 text-muted-foreground')}{/if}
      <Link
        variant="plain"
        href={`/recipes/${recipe.id}`}
        class="min-w-0 font-serif text-h3 leading-snug font-semibold text-foreground after:absolute after:inset-0 after:content-[''] hover:underline"
      >
        <!-- Own box, so that the grid/list morph can move the title as it is. -->
        <span
          data-card-title
          class={cn('w-fit', list ? 'line-clamp-2 sm:line-clamp-1' : 'line-clamp-2')}
        >
          {recipe.title}
        </span>
      </Link>
    </div>
    <div data-card-meta class={cn('flex flex-1 flex-col', list ? 'gap-1.5' : 'gap-3')}>
      {#if recipe.description}
        <Text
          as="div"
          variant="sm"
          tone="muted"
          class={list ? 'line-clamp-1 sm:line-clamp-2' : 'line-clamp-2'}
        >
          {recipe.description}
        </Text>
      {/if}
      <!-- Pushed to the bottom, so that facts and tags line up across a grid row. -->
      <div
        class={cn(
          'flex gap-2',
          list ? 'flex-wrap items-center gap-x-4' : 'mt-auto flex-col items-start'
        )}
      >
        <Text
          as="div"
          variant="sm"
          tone="muted"
          class="flex flex-wrap items-center gap-x-3 gap-y-1"
        >
          {#if minutes > 0}
            <span class="inline-flex items-center gap-1.5">
              <Icon name="clock" size="sm" /><span>{formatMinutes(minutes)}</span>
            </span>
          {/if}
          {#if recipe.servings}
            <span>{recipe.servings} {recipe.servings === 1 ? 'Portion' : 'Portionen'}</span>
          {/if}
          {#if !recipe.is_owner && recipe.created_by_name}
            <span>von {recipe.created_by_name}</span>
          {/if}
        </Text>
        {#if recipe.tags.length > 0}
          <div class={cn('flex-wrap gap-1.5', list ? 'hidden sm:flex' : 'flex')}>
            {#each recipe.tags.slice(0, list ? 4 : 2) as tag (tag)}
              <Chip class="h-6 px-2.5 text-label font-medium">{tag}</Chip>
            {/each}
          </div>
        {/if}
      </div>
    </div>
  </div>
  <FavoriteButton
    favorite={recipe.is_favorite}
    onchange={(value) => onfavorite(recipe, value)}
    class={cn('z-10 rounded-full', list ? 'shrink-0' : 'absolute top-2 right-2')}
  />
</Card>
