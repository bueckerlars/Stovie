<script lang="ts">
  import { goto } from '$app/navigation';
  import { api, errorMessage, type ImportJobDetail, type RecipeInput } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Input } from '$lib/components/ui/input';
  import { Stack } from '$lib/components/ui/stack';
  import { Heading, Text } from '$lib/components/ui/typography';
  import { FormField } from '$lib/components/patterns';
  import { formatMinutes } from '$lib/utils/display';
  import { newRecipeHref } from './labels';

  /** What a generated recipe was asked for, and asking again. `draft` reads the form as edited. */
  type Props = {
    job: ImportJobDetail;
    request: NonNullable<ImportJobDetail['request']>;
    draft?: () => RecipeInput;
    /** Before the page switches to the job that takes this one's place. */
    onreplace?: (id: string, refined: boolean) => void;
  };

  let { job, request, draft, onreplace }: Props = $props();

  let wish = $state('');
  let busy = $state(false);
  let error = $state('');

  const wanted = $derived(
    [
      request.cuisine && `Küche: ${request.cuisine}`,
      request.diet,
      request.max_minutes && `bis ${formatMinutes(request.max_minutes)}`,
      request.servings && (request.servings === 1 ? '1 Portion' : `${request.servings} Portionen`),
      request.extra_items > 0 ? `bis zu ${request.extra_items} Zukäufe` : 'nur Vorhandenes'
    ].filter(Boolean)
  );

  async function ask(refined: boolean, call: () => Promise<{ id: string }>) {
    busy = true;
    error = '';
    try {
      const { id } = await call();
      onreplace?.(id, refined);
      // eslint-disable-next-line svelte/no-navigation-without-resolve -- same page, other job
      await goto(newRecipeHref(id), { replaceState: true });
    } catch (e) {
      error = errorMessage(e);
    } finally {
      busy = false;
    }
  }

  const another = () =>
    ask(false, () =>
      api.importing.generate({
        ...request,
        avoid_titles: [...request.avoid_titles, job.title ?? ''].filter(Boolean).slice(-5),
        replaces: job.id
      })
    );

  function refine(current: () => RecipeInput) {
    if (!wish.trim()) {
      error = 'Schreib zuerst, was anders sein soll.';
      return;
    }
    void ask(true, () => api.importing.refine(job.id, current(), wish.trim()));
  }
</script>

<Heading variant="h3">Deine Vorgaben</Heading>
<Text variant="sm">{request.ingredients.join(', ')}</Text>
<Text variant="sm" tone="muted">{wanted.join(' · ')}</Text>
{#if job.status === 'review' && draft}
  <FormField
    label="Was soll anders sein?"
    id="refine-wish"
    help="Die KI ändert das Rezept so, wie es gerade im Formular steht."
  >
    {#snippet children(attrs)}
      <!-- The panel sits inside the recipe form: Enter must not save the recipe. -->
      <Input
        {...attrs}
        bind:value={wish}
        maxlength={200}
        placeholder="z. B. schärfer, ohne Ofen"
        onkeydown={(e: KeyboardEvent) => {
          if (e.key !== 'Enter') return;
          e.preventDefault();
          if (!busy) refine(draft);
        }}
      />
    {/snippet}
  </FormField>
  {#if error}<Alert>{error}</Alert>{/if}
  <Stack direction="row" gap={3} wrap>
    <Button variant="secondary" size="sm" disabled={busy} onclick={() => refine(draft)}>
      Verfeinern
    </Button>
    <Button variant="ghost" size="sm" disabled={busy} onclick={another}>Anderer Vorschlag</Button>
  </Stack>
  <Text variant="sm" tone="muted">
    Beides ersetzt diesen Entwurf, sobald der neue fertig ist. Bilder an Schritten gehen dabei
    verloren.
  </Text>
{/if}
