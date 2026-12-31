import { defineFeature } from '../registry';
import BringSettings from './bring-settings.svelte';
import ShoppingButton from './shopping-button.svelte';

export default defineFeature({
  id: 'shopping',
  requires: 'shopping',
  routes: [],
  slots: {
    'recipe.detail.actions': [{ label: 'Auf Einkaufsliste', order: 10, component: ShoppingButton }],
    'settings.sections': [{ label: 'Bring!', order: 35, component: BringSettings }]
  }
});
