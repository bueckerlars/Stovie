<script lang="ts">
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Form } from '$lib/components/ui/form';
  import { Input } from '$lib/components/ui/input';
  import { Select } from '$lib/components/ui/select';
  import { Stack } from '$lib/components/ui/stack';
  import { FormField, ResponsiveDialog } from '$lib/components/patterns';
  import { formAction } from '../form-action.svelte';

  type Props = {
    open: boolean;
    title: string;
    description: string;
    /** `undefined`: follows the default. */
    value: number | null | undefined;
    /** Offers "Standard". */
    withDefault?: boolean;
    save: (value: number | null | undefined) => Promise<void>;
  };

  let {
    open = $bindable(),
    title,
    description,
    value,
    withDefault = false,
    save
  }: Props = $props();

  const uid = $props.id();

  // Mounted anew for every opening, so the initial values are enough.
  // svelte-ignore state_referenced_locally
  let mode = $state(
    value === undefined
      ? 'default'
      : value === null
        ? 'unlimited'
        : value === 0
          ? 'blocked'
          : 'limited'
  );
  // svelte-ignore state_referenced_locally
  let count = $state(value ? String(value) : '50');

  let invalid = $state('');

  const action = formAction(async () => {
    // The form has `novalidate`, and an empty field would read as 0: blocked.
    const n = Number(count);
    invalid =
      mode === 'limited' && !(Number.isInteger(n) && n >= 1 && n <= 1_000_000)
        ? 'Gib eine ganze Zahl von 1 bis 1.000.000 ein.'
        : '';
    if (invalid) return;
    const chosen = { default: undefined, unlimited: null, blocked: 0, limited: n }[
      mode as 'default' | 'unlimited' | 'blocked' | 'limited'
    ];
    await save(chosen);
    open = false;
  });
</script>

<ResponsiveDialog bind:open {title} {description}>
  <Form onsubmit={action.submit} id={`ai-limit-${uid}`} class="px-6">
    <Stack gap={4}>
      {#if action.error}<Alert>{action.error}</Alert>{/if}
      <FormField label="Limit" id={`ai-mode-${uid}`}>
        {#snippet children(props)}
          <Select {...props} bind:value={mode}>
            {#if withDefault}<option value="default">Standard</option>{/if}
            <option value="unlimited">Unbegrenzt</option>
            <option value="limited">Begrenzt</option>
            <option value="blocked">Gesperrt</option>
          </Select>
        {/snippet}
      </FormField>
      {#if mode === 'limited'}
        <FormField label="Anfragen pro Monat" id={`ai-count-${uid}`} error={invalid}>
          {#snippet children(props)}
            <Input
              {...props}
              type="number"
              inputmode="numeric"
              min="1"
              max="1000000"
              step="1"
              required
              bind:value={count}
            />
          {/snippet}
        </FormField>
      {/if}
    </Stack>
  </Form>
  {#snippet footer()}
    <Button variant="secondary" onclick={() => (open = false)}>Abbrechen</Button>
    <Button type="submit" form={`ai-limit-${uid}`} disabled={action.pending}>Speichern</Button>
  {/snippet}
</ResponsiveDialog>
