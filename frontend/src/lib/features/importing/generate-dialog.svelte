<script lang="ts">
  import { onMount } from 'svelte';
  import { api, errorMessage, type GenerateRequest } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { ChipInput } from '$lib/components/ui/chip-input';
  import { Form } from '$lib/components/ui/form';
  import { Grid } from '$lib/components/ui/grid';
  import { Icon } from '$lib/components/ui/icon';
  import { Input } from '$lib/components/ui/input';
  import { RadioGroup, RadioOption } from '$lib/components/ui/radio-group';
  import { Select } from '$lib/components/ui/select';
  import { Stack } from '$lib/components/ui/stack';
  import { FormField, ResponsiveDialog } from '$lib/components/patterns';
  import { formatMinutes } from '$lib/utils/display';
  import { takePantry } from '../contracts';
  import { generateDialog } from './import-state.svelte';
  import { openJob } from './start-import';

  const MAX_INGREDIENTS = 40;

  let ingredients = $state<string[]>([]);
  let cuisine = $state('');
  let maxMinutes = $state('');
  let servings = $state('');
  let diet = $state<GenerateRequest['diet']>('');
  let extraItems = $state('0');
  let loading = $state(false);
  let error = $state('');

  onMount(() => {
    const handed = takePantry();
    if (handed) {
      ingredients = handed;
      generateDialog.open = true;
    }
    // The state is module wide: never carry an open dialog over to the next page.
    return () => (generateDialog.open = false);
  });

  // A reopened dialog starts without the last error.
  $effect(() => {
    if (generateDialog.open) error = '';
  });

  async function generate() {
    if (ingredients.length === 0) {
      error = 'Gib zuerst mindestens eine Zutat ein.';
      return;
    }
    loading = true;
    error = '';
    try {
      const job = await api.importing.generate({
        ingredients: ingredients.slice(0, MAX_INGREDIENTS).map((name) => name.slice(0, 60)),
        cuisine: cuisine.trim(),
        max_minutes: maxMinutes ? Number(maxMinutes) : null,
        servings: servings ? Number(servings) : null,
        diet,
        extra_items: Number(extraItems),
        avoid_titles: []
      });
      await openJob(job.id);
      generateDialog.open = false;
    } catch (e) {
      error = errorMessage(e);
    } finally {
      loading = false;
    }
  }
</script>

<ResponsiveDialog
  bind:open={generateDialog.open}
  title="Rezept mit KI erfinden"
  description="Deine Angaben und die Namen deiner Tags werden an den eingerichteten KI-Anbieter geschickt."
>
  <Form onsubmit={generate}>
    <Stack gap={4} class="px-1 py-1">
      <FormField
        label="Vorhandene Zutaten"
        id="generate-ingredients"
        help={ingredients.length > MAX_INGREDIENTS
          ? `Es zählen nur die ersten ${MAX_INGREDIENTS} Zutaten.`
          : 'Salz, Öl und andere Basiszutaten sind immer dabei.'}
      >
        {#snippet children(attrs)}
          <ChipInput
            id={attrs.id}
            aria-describedby={attrs['aria-describedby']}
            itemLabel="Zutat"
            placeholder="z. B. Möhren, Sahne, Reis"
            suggest={api.ingredients.suggest}
            bind:value={ingredients}
          />
        {/snippet}
      </FormField>
      <RadioGroup bind:value={extraItems} aria-label="Einkaufen">
        <RadioOption value="0" label="Nur Vorhandenes" />
        <RadioOption value="2" label="Bis zu 2 Zukäufe" />
      </RadioGroup>
      <Grid class="grid-cols-2 gap-4">
        <FormField label="Küche" id="generate-cuisine">
          {#snippet children(attrs)}
            <Input {...attrs} bind:value={cuisine} maxlength={40} placeholder="z. B. indisch" />
          {/snippet}
        </FormField>
        <FormField label="Ernährung" id="generate-diet">
          {#snippet children(attrs)}
            <Select {...attrs} bind:value={diet}>
              <option value="">Egal</option>
              <option value="vegetarisch">Vegetarisch</option>
              <option value="vegan">Vegan</option>
            </Select>
          {/snippet}
        </FormField>
        <FormField label="Gesamtzeit" id="generate-time">
          {#snippet children(attrs)}
            <Select {...attrs} bind:value={maxMinutes}>
              <option value="">Egal</option>
              {#each [15, 20, 30, 45, 60, 90, 120] as minutes (minutes)}
                <option value={String(minutes)}>bis {formatMinutes(minutes)}</option>
              {/each}
            </Select>
          {/snippet}
        </FormField>
        <FormField label="Portionen" id="generate-servings">
          {#snippet children(attrs)}
            <Select {...attrs} bind:value={servings}>
              <option value="">Egal</option>
              {#each [1, 2, 3, 4, 5, 6, 8, 10, 12] as n (n)}
                <option value={String(n)}>{n}</option>
              {/each}
            </Select>
          {/snippet}
        </FormField>
      </Grid>
      {#if error}<Alert>{error}</Alert>{/if}
      <Stack direction="row" gap={3} justify="end">
        <Button type="submit" disabled={loading}>
          <Icon name="chef-hat" size="sm" />{loading ? 'Wird gesendet …' : 'Erfinden'}
        </Button>
      </Stack>
    </Stack>
  </Form>
</ResponsiveDialog>
