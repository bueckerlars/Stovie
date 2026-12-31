import { defineFeature } from '../registry';
import MappingSettings from './mapping-settings.svelte';

export default defineFeature({
  id: 'discovery',
  requires: 'discovery.by_ingredients',
  routes: ['/kochen'],
  nav: [{ label: 'Kochen?', icon: 'chef-hat', href: '/kochen', order: 15 }],
  slots: {
    'settings.sections': [{ label: 'Zutaten-Zuordnung', order: 45, component: MappingSettings }]
  }
});
