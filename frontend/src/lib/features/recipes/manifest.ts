import { defineFeature } from '../registry';
import ExportAllSection from './export-all-section.svelte';

export default defineFeature({
  id: 'recipes',
  routes: [
    '/',
    '/favorites',
    '/recipes/new',
    '/recipes/[id]',
    '/recipes/[id]/edit',
    '/recipes/[id]/cook'
  ],
  nav: [
    { label: 'Sammlung', icon: 'book-open', href: '/', order: 10 },
    { label: 'Favoriten', icon: 'heart', href: '/favorites', order: 20 },
    {
      label: 'Neues Rezept',
      shortLabel: 'Neu',
      icon: 'plus',
      href: '/recipes/new',
      order: 30,
      // Desktop has the split button in the collection header; phones keep it in thumb reach.
      section: 'phone'
    }
  ],
  settings: [
    {
      slug: 'export',
      label: 'Export',
      icon: 'download',
      tone: 'plum',
      group: 'recipes',
      order: 30,
      component: ExportAllSection
    }
  ]
});
