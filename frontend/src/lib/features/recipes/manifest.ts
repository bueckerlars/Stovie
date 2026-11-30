import { defineFeature } from '../registry';
import ExportAllSection from './export-all-section.svelte';

export default defineFeature({
  id: 'recipes',
  routes: [
    '/',
    '/favoriten',
    '/recipes/new',
    '/recipes/[id]',
    '/recipes/[id]/edit',
    '/recipes/[id]/cook'
  ],
  nav: [
    { label: 'Sammlung', icon: 'book-open', href: '/', order: 10 },
    { label: 'Favoriten', icon: 'heart', href: '/favoriten', order: 20 },
    { label: 'Neues Rezept', shortLabel: 'Neu', icon: 'plus', href: '/recipes/new', order: 30 }
  ],
  slots: {
    'settings.sections': [{ label: 'Export', order: 50, component: ExportAllSection }]
  }
});
