<script lang="ts">
  import { api, errorMessage, type ImportResult } from '$lib/api';
  import { Alert } from '$lib/components/ui/alert';
  import { Button } from '$lib/components/ui/button';
  import { Card, CardSection } from '$lib/components/ui/card';
  import { Form } from '$lib/components/ui/form';
  import { Icon } from '$lib/components/ui/icon';
  import { Input } from '$lib/components/ui/input';
  import { Link } from '$lib/components/ui/link';
  import { Stack } from '$lib/components/ui/stack';
  import { Heading, Text } from '$lib/components/ui/typography';
  import { FormField } from '$lib/components/patterns';
  import type { CreateSourceProps } from '../contracts';

  let { onprefill }: CreateSourceProps = $props();

  let url = $state('');
  let loading = $state(false);
  let error = $state('');
  let result = $state<ImportResult | null>(null);

  async function load() {
    const target = url.trim();
    if (!target) {
      error = 'Füge zuerst einen Link ein.';
      return;
    }
    loading = true;
    error = '';
    result = null;
    try {
      const imported = await api.importing.fromUrl(target);
      result = imported;
      onprefill(imported.draft, imported.image_url);
    } catch (e) {
      error = errorMessage(e);
    } finally {
      loading = false;
    }
  }

  const summary = $derived(
    result
      ? `Rezept erkannt. Titel, ${result.draft.ingredients.length} Zutaten, ${result.draft.steps.length} Schritte${result.image_url ? ' und das Bild' : ''} wurden übernommen. Bitte prüfen und speichern.`
      : ''
  );
</script>

<Card>
  <CardSection>
    <Stack gap={4}>
      <Stack direction="row" gap={2} align="baseline" wrap>
        <Heading variant="h2">Von einer Webseite übernehmen</Heading>
        <Text as="span" variant="sm" tone="muted">optional</Text>
      </Stack>
      <Form onsubmit={load}>
        <Stack direction="row" gap={3} align="end" wrap>
          <div class="min-w-64 flex-1">
            <FormField label="Rezept-URL" id="import-url">
              {#snippet children(attrs)}
                <Input
                  {...attrs}
                  bind:value={url}
                  type="url"
                  inputmode="url"
                  placeholder="https://"
                />
              {/snippet}
            </FormField>
          </div>
          <Button type="submit" variant="outline" disabled={loading}>
            <Icon name="link" size="sm" />{loading ? 'Wird abgerufen …' : 'Übernehmen'}
          </Button>
        </Stack>
      </Form>
      {#if error}<Alert>{error}</Alert>{/if}
      {#if result}
        <Alert tone="herb">{summary}</Alert>
        {#if result.duplicate_of}
          <Alert tone="butter">
            Dieses Rezept ist schon in der Sammlung.
            <Link href={`/recipes/${result.duplicate_of}`}>Zum bestehenden Rezept</Link>
          </Alert>
        {/if}
      {/if}
      <Text variant="sm" tone="muted">
        Funktioniert bei Seiten, die ihr Rezept strukturiert auszeichnen (die meisten großen
        Rezeptseiten). Sonst einfach unten von Hand ausfüllen.
      </Text>
    </Stack>
  </CardSection>
</Card>
