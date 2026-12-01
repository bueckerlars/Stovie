<script lang="ts">
  import { tick } from 'svelte';
  import { api, errorMessage, type Share } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Form } from '$lib/components/ui/form';
  import { Input } from '$lib/components/ui/input';
  import { RadioGroup, RadioOption } from '$lib/components/ui/radio-group';
  import { Select } from '$lib/components/ui/select';
  import { Stack } from '$lib/components/ui/stack';
  import { Text } from '$lib/components/ui/typography';
  import { FormField } from '$lib/components/patterns';
  import {
    EXPIRY_OPTIONS,
    defaultValues,
    serverProblems,
    toInput,
    validate,
    type Expiry,
    type LinkMode
  } from './share-model';

  type Props = { recipeId: string; oncreated: (share: Share) => void };

  let { recipeId, oncreated }: Props = $props();

  let values = $state(defaultValues());
  let problems = $state<Record<string, string>>({});
  let error = $state('');
  let saving = $state(false);

  const origin = typeof location === 'undefined' ? '' : location.origin;

  async function submit() {
    error = '';
    problems = validate(values);
    if (Object.keys(problems).length === 0) {
      saving = true;
      try {
        oncreated(await api.shares.create(recipeId, toInput(values)));
        values = defaultValues();
        return;
      } catch (e) {
        problems = serverProblems(e);
        error = errorMessage(e);
      } finally {
        saving = false;
      }
    }
    await tick();
    document.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
  }
</script>

<Form onsubmit={submit}>
  <Stack gap={4}>
    {#if Object.keys(problems).length}
      <Alert>
        Der Link wurde noch nicht erstellt:
        <ul class="mt-1 list-disc pl-5 font-normal">
          {#each Object.values(problems) as message (message)}<li>{message}</li>{/each}
        </ul>
      </Alert>
    {:else if error}
      <Alert>{error}</Alert>
    {/if}

    <Stack gap={2}>
      <Text variant="label" id="share-kind-label">Art</Text>
      <RadioGroup bind:value={values.kind} aria-labelledby="share-kind-label">
        <RadioOption value="internal" label="Intern" description="Öffnen nur mit Login hier" />
        <RadioOption value="public" label="Öffentlich" description="Jeder mit dem Link" />
      </RadioGroup>
      {#if values.kind === 'public'}
        <Alert tone="butter">
          Jeder mit dem Link kann das Rezept sehen.
          {#if values.linkMode === 'custom'}Eigene Namen sind leichter zu erraten.{/if}
        </Alert>
      {/if}
    </Stack>

    <Stack gap={2}>
      <Text variant="label" id="share-link-label">Link</Text>
      <RadioGroup
        value={values.linkMode}
        onValueChange={(v) => (values.linkMode = v as LinkMode)}
        aria-labelledby="share-link-label"
      >
        <RadioOption value="random" label="Zufällig" />
        <RadioOption value="custom" label="Eigener Name" />
      </RadioGroup>
      {#if values.linkMode === 'custom'}
        <FormField
          label="Name im Link"
          id="share-slug"
          error={problems['share-slug']}
          help={`${origin}/s/${values.slug.trim() || '…'}`}
        >
          {#snippet children(props)}
            <Input
              {...props}
              bind:value={values.slug}
              autocomplete="off"
              autocapitalize="none"
              spellcheck={false}
            />
          {/snippet}
        </FormField>
      {/if}
    </Stack>

    <FormField label="Bezeichnung (optional)" id="share-label" help="Nur für dich, z. B. „Oma“.">
      {#snippet children(props)}
        <Input {...props} bind:value={values.label} maxlength={80} />
      {/snippet}
    </FormField>

    <FormField label="Läuft ab" id="share-expiry" error={problems['share-expiry']}>
      {#snippet children(props)}
        <Select {...props} bind:value={values.expiry}>
          {#each EXPIRY_OPTIONS as option (option.value)}
            <option value={option.value satisfies Expiry}>{option.label}</option>
          {/each}
        </Select>
      {/snippet}
    </FormField>

    <Button type="submit" disabled={saving}>{saving ? 'Erstellt …' : 'Link erstellen'}</Button>
  </Stack>
</Form>
