import { defineFeature } from '../registry';
import ImportMenuItem from './import-menu-item.svelte';
import ImportUrlDialog from './import-url-dialog.svelte';

export default defineFeature({
  id: 'importing',
  requires: 'recipes.import_url',
  routes: [],
  slots: {
    'collection.create': [{ label: 'Von Link importieren', order: 10, component: ImportMenuItem }],
    'collection.overlays': [{ label: 'Import-Dialog', order: 10, component: ImportUrlDialog }]
  }
});
