import { defineFeature } from '../registry';
import ShareAction from './share-action.svelte';

export default defineFeature({
  id: 'sharing',
  requires: 'recipes.share',
  routes: ['/s/[slug]'],
  slots: {
    'recipe.detail.actions': [{ label: 'Teilen', order: 10, component: ShareAction }]
  }
});
