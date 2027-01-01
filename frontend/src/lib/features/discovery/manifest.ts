import { defineFeature } from '../registry';
import MappingSettings from './mapping-settings.svelte';

export default defineFeature({
  id: 'discovery',
  requires: 'discovery.by_ingredients',
  routes: ['/cook'],
  nav: [{ label: 'Kochen?', icon: 'chef-hat', href: '/cook', order: 15 }],
  settings: [
    {
      slug: 'ingredients',
      label: 'Zutaten-Zuordnung',
      icon: 'carrot',
      tone: 'primary',
      group: 'recipes',
      order: 20,
      component: MappingSettings
    }
  ]
});
