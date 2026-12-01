import { defineFeature } from '../registry';
import ShareMenuItem from './share-menu-item.svelte';
import ShareOverlay from './share-overlay.svelte';

export default defineFeature({
  id: 'sharing',
  requires: 'recipes.share',
  routes: ['/s/[slug]'],
  slots: {
    'recipe.detail.share': [{ label: 'Link teilen', order: 10, component: ShareMenuItem }],
    'recipe.detail.overlays': [{ label: 'Teilen-Dialog', order: 10, component: ShareOverlay }]
  }
});
