import { defineFeature } from '../registry';
import BringSettings from './bring-settings.svelte';
import ShoppingButton from './shopping-button.svelte';

export default defineFeature({
  id: 'shopping',
  requires: 'shopping',
  routes: [],
  slots: {
    'recipe.detail.actions': [{ label: 'Auf Einkaufsliste', order: 10, component: ShoppingButton }]
  },
  settings: [
    {
      slug: 'bring',
      label: 'Bring!',
      icon: 'shopping-basket',
      tone: 'destructive',
      group: 'connections',
      order: 10,
      component: BringSettings
    }
  ]
});
