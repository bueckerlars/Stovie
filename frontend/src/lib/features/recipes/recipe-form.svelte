<script module lang="ts">
  /** Why the editor opened right after a new recipe was saved. Shown there once. */
  let notice = '';
</script>

<script lang="ts">
  import { goto } from '$app/navigation';
  import { resolve } from '$app/paths';
  import { onMount, tick } from 'svelte';
  import { ApiError, api, errorMessage, type ImportJobDetail, type Visibility } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Card, CardSection } from '$lib/components/ui/card';
  import { ChipInput } from '$lib/components/ui/chip-input';
  import { Container } from '$lib/components/ui/container';
  import { Form } from '$lib/components/ui/form';
  import { Icon } from '$lib/components/ui/icon';
  import { Input } from '$lib/components/ui/input';
  import { Link } from '$lib/components/ui/link';
  import { RadioGroup, RadioOption } from '$lib/components/ui/radio-group';
  import { SegmentedControl } from '$lib/components/ui/segmented-control';
  import { Stack } from '$lib/components/ui/stack';
  import { Textarea } from '$lib/components/ui/textarea';
  import { Heading, Text } from '$lib/components/ui/typography';
  import { ConfirmDialog, ErrorState, FormField, PageHeader } from '$lib/components/patterns';
  import { moveItem } from '$lib/utils/move';
  import Slot from '../slot.svelte';
  import {
    emptyValues,
    filledSteps,
    toInput,
    valuesFromRecipe,
    type FormValues,
    type ImageItem
  } from './form-model';
  import { downscale } from '$lib/utils/image-resize';
  import ImageManager from './image-manager.svelte';
  import IngredientEditor from './ingredient-editor.svelte';
  import StepEditor from './step-editor.svelte';
  import { carryDraft, takeCarried } from './draft-carry';
  import { fieldProblems } from './save-errors';

  /** `importJob`: a job in review whose draft fills the form; saving confirms it. */
  type Props = { mode: 'create' | 'edit'; id?: string; importJob?: ImportJobDetail };

  let { mode, id, importJob }: Props = $props();

  type PendingImage = ImageItem & { blob: Blob };

  let values = $state<FormValues>(emptyValues());
  let editLoaded = $state(false);
  const loaded = $derived(mode === 'create' || editLoaded);
  let loadError = $state('');
  /** Problems by element id of the offending control. */
  let problems = $state<Record<string, string>>({});
  // svelte-ignore state_referenced_locally
  let error = $state(mode === 'edit' ? takeNotice() : '');
  let saving = $state(false);
  let changeSummary = $state('');
  let visibility = $state<Visibility>('private');
  let savedVisibility: Visibility = 'private';
  let tagSuggestions = $state<string[]>([]);
  let stored = $state<ImageItem[]>([]);
  let pending = $state<PendingImage[]>([]);
  let imageBusy = $state(false);
  /** The page image of a link import is adopted on saving, unless declined. */
  let keepImage = $state(true);
  /** Phones show the form or the original of an import. */
  let view = $state<'form' | 'original'>('form');

  const images = $derived<ImageItem[]>(mode === 'edit' ? stored : pending);

  async function load() {
    if (mode !== 'edit' || !id) return;
    try {
      const recipe = await api.recipes.get(id);
      if (!recipe.is_owner) {
        await goto(resolve('/recipes/[id]', { id }), { replaceState: true });
        return;
      }
      visibility = savedVisibility = recipe.visibility;
      values = valuesFromRecipe(recipe);
      stored = recipe.images.map((i) => ({ id: i.id, url: i.url }));
      editLoaded = true;
    } catch (e) {
      loadError = errorMessage(e);
    }
  }

  onMount(() => {
    void load();
    api.recipes
      .tags()
      .then((page) => (tagSuggestions = page.items.map((t) => t.name)))
      .catch(() => {});
  });

  // svelte-ignore state_referenced_locally
  const handedOver = mode === 'create' && importJob?.draft ? importJob : null;
  if (handedOver?.draft) values = valuesFromRecipe(handedOver.draft);
  const kept = handedOver ? takeCarried(handedOver.id) : null;
  if (kept) {
    visibility = kept.visibility;
    // Back at the old draft: everything as it was. A refined one keeps the photos of the dish.
    if (kept.from === handedOver?.id) values = kept.values;
    if (kept.from === handedOver?.id || kept.refined) pending = kept.pending;
  }
  const generated = handedOver?.source_type === 'generate';
  const importHost = (() => {
    try {
      return new URL(handedOver?.draft?.source_url ?? '').host;
    } catch {
      return '';
    }
  })();

  function onreplace(to: string, refined: boolean) {
    if (handedOver) carryDraft({ from: handedOver.id, to, refined, values, pending, visibility });
  }

  async function addImages(files: File[]) {
    imageBusy = true;
    error = '';
    try {
      for (const file of files) {
        const blob = await downscale(file);
        if (mode === 'edit' && id) {
          const image = await api.recipes.addImage(id, blob, file.name);
          stored = [...stored, { id: image.id, url: image.url }];
        } else {
          pending = [
            ...pending,
            { id: `new-${crypto.randomUUID()}`, url: URL.createObjectURL(blob), blob }
          ];
        }
      }
    } catch (e) {
      error = errorMessage(e);
    } finally {
      imageBusy = false;
    }
  }

  async function removeImage(imageId: string) {
    if (mode === 'edit' && id) {
      try {
        await api.recipes.removeImage(id, imageId);
        stored = stored.filter((i) => i.id !== imageId);
      } catch (e) {
        error = errorMessage(e);
      }
    } else {
      const gone = pending.find((i) => i.id === imageId);
      if (gone) URL.revokeObjectURL(gone.url);
      pending = pending.filter((i) => i.id !== imageId);
    }
  }

  async function moveImage(from: number, to: number) {
    if (mode === 'edit' && id) {
      const before = stored;
      stored = moveItem(stored, from, to);
      try {
        await api.recipes.reorderImages(
          id,
          stored.map((i) => i.id)
        );
      } catch (e) {
        stored = before;
        error = errorMessage(e);
      }
    } else {
      pending = moveItem(pending, from, to);
    }
  }

  /** Uploads newly picked step images and returns the image id per saved step. */
  async function uploadStepImages(recipeId: string): Promise<(string | null)[]> {
    const ids: (string | null)[] = [];
    for (const step of filledSteps(values.steps)) {
      const image = step.image;
      if (image?.blob && !image.id) {
        image.id = (await api.recipes.addStepImage(recipeId, image.blob)).id;
      }
      ids.push(image?.id ?? null);
    }
    return ids;
  }

  async function submit() {
    error = '';
    problems = values.title.trim() ? {} : { 'recipe-title': errorMessage(titleRequired) };
    const orphan = values.steps.findIndex((s) => s.image && !s.text.trim());
    if (orphan >= 0)
      problems['recipe-steps'] = `Schritt ${orphan + 1} hat ein Bild, aber keinen Text.`;
    if (Object.keys(problems).length) return showProblems();
    saving = true;
    try {
      const input = toInput(values);
      if (mode === 'edit' && id) {
        const step_images = await uploadStepImages(id);
        await api.recipes.update(id, {
          ...input,
          step_images,
          change_summary: changeSummary.trim() || null
        });
        if (visibility !== savedVisibility) await api.recipes.setVisibility(id, visibility);
        await goto(resolve('/recipes/[id]', { id }));
        return;
      }
      const created = handedOver
        ? await api.importing.confirm(handedOver.id, input, keepImage)
        : await api.recipes.create({ ...input, visibility });
      // The import endpoint has no visibility field.
      let visibilityError = '';
      let imageError = '';
      if (handedOver && visibility !== 'private') {
        try {
          await api.recipes.setVisibility(created.id, visibility);
        } catch (e) {
          // The import is saved: a second confirm would only fail.
          visibilityError = ` Es ist noch privat. ${errorMessage(e)}`;
        }
      }
      for (const image of pending) {
        try {
          await api.recipes.addImage(created.id, image.blob);
        } catch (e) {
          imageError = ` Nicht alle Bilder wurden gespeichert. ${errorMessage(e)}`;
        }
      }
      if (filledSteps(values.steps).some((s) => s.image)) {
        try {
          // Needs the recipe to exist first, so this is its second version.
          const step_images = await uploadStepImages(created.id);
          await api.recipes.update(created.id, { steps: input.steps, step_images });
        } catch (e) {
          imageError = ` Nicht alle Bilder wurden gespeichert. ${errorMessage(e)}`;
        }
      }
      // A failed follow-up must not lose the recipe: continue in the editor where it can be retried.
      if (visibilityError || imageError) {
        notice = `Das Rezept ist gespeichert.${visibilityError}${imageError}`;
        await goto(resolve('/recipes/[id]/edit', { id: created.id }));
      } else {
        await goto(resolve('/recipes/[id]', { id: created.id }));
      }
    } catch (e) {
      problems = fieldProblems(e);
      error = errorMessage(e);
      await showProblems();
    } finally {
      saving = false;
    }
  }

  function takeNotice() {
    const text = notice;
    notice = '';
    return text;
  }

  const titleRequired = new ApiError(422, { code: 'title_required' });

  /** Marks the controls, then moves focus to the first invalid one (document order). */
  async function showProblems() {
    view = 'form'; // on phones the fields may be hidden behind the original
    await tick();
    const first = document.querySelector<HTMLElement>('[aria-invalid="true"]');
    first?.scrollIntoView({ block: 'center' });
    first?.focus({ preventScroll: true });
  }

  const cancelHref = $derived(mode === 'edit' && id ? `/recipes/${id}` : '/');
  let discardOpen = $state(false);
  // A new recipe is lost on leaving, so "Abbrechen" and Escape ask first once something is entered.
  const askBeforeLeaving = $derived(mode === 'create');

  /** Reads the fields too: text not yet added as an ingredient or tag counts. */
  function hasInput() {
    return (
      !!handedOver ||
      pending.length > 0 ||
      values.rows.length > 0 ||
      values.tags.length > 0 ||
      values.steps.length > 1 ||
      values.steps.some((s) => s.image) ||
      [...document.querySelectorAll<HTMLInputElement>('form input, form textarea')].some(
        (el) => !['radio', 'checkbox', 'file'].includes(el.type) && el.value.trim()
      )
    );
  }

  function leave() {
    if (hasInput()) discardOpen = true;
    else void goto(resolve('/'));
  }

  function onkeydown(event: KeyboardEvent) {
    if (event.key !== 'Escape' || !askBeforeLeaving || event.defaultPrevented) return;
    // An open popup takes Escape for itself.
    if (document.querySelector('[role="dialog"], [role="menu"], [role="listbox"]')) return;
    event.preventDefault();
    leave();
  }

  const title = $derived(mode === 'edit' ? 'Rezept bearbeiten' : 'Neues Rezept');
</script>

<svelte:window {onkeydown} />
<svelte:head><title>{title} · Stovie</title></svelte:head>

{#snippet cancel()}
  {#if askBeforeLeaving}
    <Button variant="ghost" onclick={leave}>Abbrechen</Button>
  {:else}
    <Button variant="ghost" href={cancelHref}>Abbrechen</Button>
  {/if}
{/snippet}

<ConfirmDialog
  bind:open={discardOpen}
  title="Neues Rezept verwerfen?"
  description="Deine Eingaben gehen verloren."
  confirmLabel="Verwerfen"
  cancelLabel="Weiter bearbeiten"
  destructive
  onconfirm={() => goto(resolve('/'))}
/>

<Container padded>
  {#if loadError}
    <ErrorState message={loadError} onretry={load} />
  {:else if !loaded}
    <Text tone="muted" role="status">Rezept wird geladen …</Text>
  {:else}
    <Form onsubmit={submit}>
      <Stack gap={6}>
        <PageHeader {title}>
          {#snippet actions()}
            {@render cancel()}
            <Button type="submit" disabled={saving}>{saving ? 'Speichert …' : 'Speichern'}</Button>
          {/snippet}
        </PageHeader>

        {#if handedOver?.draft}
          <Alert tone="herb">
            {#if generated}
              Die KI hat dieses Rezept erfunden, niemand hat es bisher gekocht. Bitte prüfe Mengen,
              Zeiten und Garpunkte, bevor du es speicherst.
            {:else}
              Rezept erkannt{importHost ? ` auf ${importHost}` : ''}. Titel, {handedOver.draft
                .ingredients.length} Zutaten, {handedOver.draft.steps.length} Schritte{handedOver.image_url
                ? ' und das Bild'
                : ''} wurden übernommen. Bitte prüfen und speichern.
              {#if ['import_text', 'import_image', 'import_pdf'].includes(handedOver.draft.origin ?? '')}Die
                KI kann sich dabei irren; fehlende Portionen und Zeiten hat sie geschätzt.{/if}
            {/if}
          </Alert>
          {#if handedOver.duplicate_of}
            <Alert tone="butter">
              Dieses Rezept ist schon in der Sammlung.
              <Link href={`/recipes/${handedOver.duplicate_of}`}>Zum bestehenden Rezept</Link>
            </Alert>
          {/if}
        {/if}

        {#if Object.keys(problems).length}
          <Alert>
            Das Rezept wurde noch nicht gespeichert:
            <ul class="mt-1 list-disc pl-5 font-normal">
              {#each Object.values(problems) as message (message)}<li>{message}</li>{/each}
            </ul>
          </Alert>
        {:else if error}
          <Alert>{error}</Alert>
        {/if}

        {#if handedOver}
          <SegmentedControl
            bind:value={view}
            label="Ansicht"
            class="self-start lg:hidden"
            options={[
              { value: 'form', label: 'Rezept' },
              { value: 'original', label: generated ? 'Vorgaben' : 'Original' }
            ]}
          />
        {/if}
        <div
          class={handedOver
            ? 'grid gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] lg:items-start'
            : 'contents'}
        >
          {#if handedOver}
            <div class={`lg:sticky lg:top-4 ${view === 'original' ? '' : 'max-lg:hidden'}`}>
              <Slot
                id="recipe.form.aside"
                props={{ job: handedOver, draft: () => toInput(values), onreplace }}
              />
            </div>
          {/if}
          <div class={`flex flex-col gap-6 ${view === 'form' ? '' : 'max-lg:hidden'}`}>
            <Card>
              <CardSection>
                <Stack gap={4}>
                  <Heading variant="h2">Titel und Beschreibung</Heading>
                  <FormField label="Titel" id="recipe-title" error={problems['recipe-title']}>
                    {#snippet children(attrs)}
                      <Input {...attrs} bind:value={values.title} required maxlength={200} />
                    {/snippet}
                  </FormField>
                  <FormField
                    label="Beschreibung"
                    id="recipe-description"
                    error={problems['recipe-description']}
                  >
                    {#snippet children(attrs)}
                      <Textarea {...attrs} bind:value={values.description} maxlength={5000} />
                    {/snippet}
                  </FormField>
                </Stack>
              </CardSection>
            </Card>

            <Card>
              <CardSection>
                <Stack gap={4}>
                  <Heading variant="h2">Bilder</Heading>
                  {#if handedOver?.image_url && keepImage}
                    <Alert tone="herb">
                      Das Bild von der Seite wird mit übernommen.
                      <Button variant="ghost" size="sm" onclick={() => (keepImage = false)}>
                        Nicht übernehmen
                      </Button>
                    </Alert>
                  {/if}
                  <ImageManager
                    {images}
                    busy={imageBusy}
                    onadd={addImages}
                    onremove={removeImage}
                    onmove={moveImage}
                  />
                </Stack>
              </CardSection>
            </Card>

            <Card>
              <CardSection>
                <Stack gap={4}>
                  <Heading variant="h2">Eckdaten</Heading>
                  <div class="grid grid-cols-1 gap-4 sm:grid-cols-3">
                    <FormField
                      label="Portionen"
                      id="recipe-servings"
                      error={problems['recipe-servings']}
                    >
                      {#snippet children(attrs)}
                        <Input
                          {...attrs}
                          bind:value={values.servings}
                          type="number"
                          inputmode="numeric"
                          min={1}
                          max={1000}
                        />
                      {/snippet}
                    </FormField>
                    <FormField
                      label="Vorbereitung (min)"
                      id="recipe-prep"
                      error={problems['recipe-prep']}
                    >
                      {#snippet children(attrs)}
                        <Input
                          {...attrs}
                          bind:value={values.prep}
                          type="number"
                          inputmode="numeric"
                          min={0}
                        />
                      {/snippet}
                    </FormField>
                    <FormField
                      label="Kochen (min)"
                      id="recipe-cook"
                      error={problems['recipe-cook']}
                    >
                      {#snippet children(attrs)}
                        <Input
                          {...attrs}
                          bind:value={values.cook}
                          type="number"
                          inputmode="numeric"
                          min={0}
                        />
                      {/snippet}
                    </FormField>
                  </div>
                  <FormField label="Tags" id="recipe-tags">
                    {#snippet children(attrs)}
                      <ChipInput
                        id={attrs.id}
                        bind:value={values.tags}
                        placeholder="Tag hinzufügen"
                        suggestions={tagSuggestions}
                      />
                    {/snippet}
                  </FormField>
                  <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <FormField
                      label="Quelle (Link)"
                      id="recipe-source-url"
                      error={problems['recipe-source-url']}
                      help="Webadresse des Originals"
                    >
                      {#snippet children(attrs)}
                        <Input
                          {...attrs}
                          bind:value={values.sourceUrl}
                          type="url"
                          inputmode="url"
                          maxlength={2048}
                        />
                      {/snippet}
                    </FormField>
                    <FormField
                      label="Quelle (Text)"
                      id="recipe-source-text"
                      error={problems['recipe-source-text']}
                      help="z. B. „Omas Kochbuch, S. 42“"
                    >
                      {#snippet children(attrs)}
                        <Input {...attrs} bind:value={values.sourceText} maxlength={500} />
                      {/snippet}
                    </FormField>
                  </div>
                </Stack>
              </CardSection>
            </Card>

            <Card>
              <CardSection>
                <Stack gap={4}>
                  <Heading variant="h2">Zutaten</Heading>
                  <IngredientEditor bind:rows={values.rows} error={problems['ingredient-quick']} />
                </Stack>
              </CardSection>
            </Card>

            <Card>
              <CardSection>
                <Stack gap={4}>
                  <Heading variant="h2">Zubereitung</Heading>
                  <StepEditor bind:steps={values.steps} rows={values.rows} title={values.title} />
                </Stack>
              </CardSection>
            </Card>

            <Card>
              <CardSection>
                <Stack gap={3}>
                  <Heading variant="h2" id="recipe-visibility-label">Sichtbarkeit</Heading>
                  <RadioGroup bind:value={visibility} aria-labelledby="recipe-visibility-label">
                    <RadioOption value="private" label="Privat" />
                    <RadioOption value="public" label="Öffentlich" />
                  </RadioGroup>
                  <Text variant="sm" tone="muted">
                    Öffentliche Rezepte sehen alle Nutzer dieser Instanz, bearbeiten kannst nur du.
                  </Text>
                </Stack>
              </CardSection>
            </Card>

            <Card>
              <CardSection>
                <Stack gap={4}>
                  <Heading variant="h2">Notiz</Heading>
                  <FormField label="Eigene Notiz" id="recipe-note" error={problems['recipe-note']}>
                    {#snippet children(attrs)}
                      <Textarea {...attrs} bind:value={values.note} maxlength={5000} />
                    {/snippet}
                  </FormField>
                  {#if mode === 'edit'}
                    <FormField
                      label="Was hast du geändert?"
                      id="recipe-change"
                      help="Optional. Erscheint in der Liste der früheren Fassungen."
                    >
                      {#snippet children(attrs)}
                        <Input {...attrs} bind:value={changeSummary} maxlength={300} />
                      {/snippet}
                    </FormField>
                  {/if}
                </Stack>
              </CardSection>
            </Card>
          </div>
        </div>

        <Stack direction="row" gap={3} justify="end">
          {@render cancel()}
          <Button type="submit" disabled={saving}>
            <Icon name="check" size="sm" />{saving ? 'Speichert …' : 'Speichern'}
          </Button>
        </Stack>
      </Stack>
    </Form>
  {/if}
</Container>
