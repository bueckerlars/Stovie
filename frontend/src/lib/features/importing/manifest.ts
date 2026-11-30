import { defineFeature } from '../registry';
import ImportUrlCard from './import-url-card.svelte';

export default defineFeature({
  id: 'importing',
  requires: 'recipes.import_url',
  routes: ['/recipes/new'],
  slots: {
    'recipe.create.sources': [{ label: 'Link', order: 10, component: ImportUrlCard }]
  }
});
